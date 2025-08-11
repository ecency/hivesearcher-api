# Python 3.5-compatible tag cache refresher with auto-backfill
import os
import re
import json
import time
from datetime import datetime, timedelta
from json.decoder import JSONDecodeError

import requests
from requests.exceptions import RequestException

from esearch_api.db import session_maker
from esearch_api.model import TagCache

# ---------------- Config ----------------
RPC_NODES = [x.strip() for x in os.getenv("HIVE_RPC", "https://api.hive.blog,https://api.openhive.network").split(",") if x.strip()]
STATE_FILE = os.getenv("TAG_STATE_FILE", "/var/lib/esearch/tag_cache_state.json")
TAG_WINDOW_DAYS = int(os.getenv("TAG_WINDOW_DAYS", "365"))
TAG_MIN_REPEAT = int(os.getenv("TAG_MIN_REPEAT", "5"))
SLEEP_SECONDS = int(os.getenv("TAG_SLEEP_SECONDS", "10"))
BATCH_BLOCKS = int(os.getenv("TAG_BATCH_BLOCKS", "500"))
BOOTSTRAP_BLOCKS = int(os.getenv("TAG_BOOTSTRAP_BLOCKS", "100000"))  # first-run only
RPC_TIMEOUT = int(os.getenv("TAG_RPC_TIMEOUT", "6"))
BLOCK_RANGE_MAX = int(os.getenv("TAG_BLOCK_RANGE_MAX", "1000"))
FORWARD_PRIORITY_GAP = int(os.getenv("TAG_FORWARD_PRIORITY_GAP", "500"))  # if head-last > this, prefer forward
VERBOSE = int(os.getenv("TAG_VERBOSE", "1"))

def log(msg):
    if VERBOSE:
        print(msg)

# ensure state dir
try:
    d = os.path.dirname(STATE_FILE)
    if d and not os.path.isdir(d):
        os.makedirs(d)
except Exception:
    pass

# ---------------- Tag normalization ----------------
TAG_RE = re.compile(r'^[a-z0-9\-]{1,24}$')
COMMUNITY_RE = re.compile(r'^hive-\d+$')

def is_numeric_community(tag):
    return isinstance(tag, str) and COMMUNITY_RE.match(tag) is not None

def normalize_tag(t):
    if not isinstance(t, str):
        return None
    t = t.strip().lower()
    if not TAG_RE.match(t):
        return None
    if is_numeric_community(t):  # keep hive-* except numeric community ids
        return None
    return t

# ---------------- RPC ----------------
class RpcClient(object):
    def __init__(self, nodes):
        self.nodes = nodes
        self.idx = 0

    @property
    def url(self):
        return self.nodes[self.idx % len(self.nodes)]

    def rotate(self):
        self.idx += 1

    def _post(self, payload, timeout):
        tries, last_err = 0, None
        while tries < len(self.nodes):
            try:
                r = requests.post(self.url, json=payload, timeout=timeout)
                r.raise_for_status()
                j = r.json()
                if "error" in j:
                    raise RuntimeError("RPC error from {0}: {1}".format(self.url, j.get("error")))
                return j.get("result")
            except (RequestException, ValueError, RuntimeError) as e:
                last_err = e
                self.rotate()
                tries += 1
                time.sleep(0.3)
        raise RuntimeError("All RPC nodes failed: {0}".format(last_err))

    def call(self, method, params, timeout=RPC_TIMEOUT):
        payload = {"jsonrpc": "2.0", "id": 1, "method": "condenser_api." + method, "params": params}
        return self._post(payload, timeout)

    def call_raw(self, method, params, timeout=RPC_TIMEOUT):
        if isinstance(params, dict):
            payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": [params]}
        else:
            payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return self._post(payload, timeout)

    def get_block_range(self, start, count):
        start = int(start); count = int(count)
        if count <= 0:
            return []
        if count > BLOCK_RANGE_MAX:
            count = BLOCK_RANGE_MAX
        candidates = [
            {"starting_block_num": start, "count": count},
            {"start": start, "count": count},
            [start, count],
        ]
        for params in candidates:
            try:
                res = self.call_raw("block_api.get_block_range", params)
                blocks = res.get("blocks") if isinstance(res, dict) else res
                if isinstance(blocks, list):
                    return blocks
            except Exception:
                pass
        return None

rpc = RpcClient(RPC_NODES)

def get_head_block_num():
    gprops = rpc.call("get_dynamic_global_properties", [])
    return int(gprops.get("head_block_number"))

def get_block(num):
    return rpc.call("get_block", [int(num)]) or {}

# ---------------- State (per-day buckets + range ends) ----------------
def load_state():
    try:
        with open(STATE_FILE, "r") as f:
            st = json.load(f)
            # back-compat: older state might miss oldest_block
            if "oldest_block" not in st:
                st["oldest_block"] = None
            return st
    except Exception:
        return {"last_block": None, "oldest_block": None, "buckets": {}}

def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.rename(tmp, STATE_FILE)

def ymd_from_timestamp(ts):
    return ts.split("T", 1)[0] if isinstance(ts, str) else None

def extract_tags_from_json_meta(raw):
    tags = []
    try:
        obj = json.loads(raw) if isinstance(raw, str) else (raw or {})
        if isinstance(obj, dict):
            arr = obj.get("tags") or []
            if isinstance(arr, list):
                for t in arr:
                    if isinstance(t, str):
                        tags.append(t.strip())
    except (JSONDecodeError, ValueError, TypeError):
        pass
    return tags

def oldest_bucket_day(buckets):
    # returns date or None
    oldest = None
    for day in buckets.keys():
        try:
            d = datetime.strptime(day, "%Y-%m-%d").date()
            if oldest is None or d < oldest:
                oldest = d
        except Exception:
            continue
    return oldest

def window_target_date(now_dt):
    # matches prune cutoff logic below
    return now_dt.date() - timedelta(days=TAG_WINDOW_DAYS)

def op_name_and_value(op):
    # condenser: ["comment", {...}]
    if isinstance(op, list) and len(op) == 2:
        return op[0], (op[1] or {})
    # block_api / appbase: {"type": "comment_operation", "value": {...}}
    if isinstance(op, dict):
        t = op.get("type", "")
        if isinstance(t, str) and t.endswith("_operation"):
            t = t[:-11]  # strip "_operation"
        return t, (op.get("value") or {})
    return None, None

def process_block_into_buckets(block, buckets):
    if isinstance(block, dict) and "block" in block:
        block = block["block"]
    ts = block.get("timestamp")
    day = ymd_from_timestamp(ts)
    if not day:
        return 0

    added = 0
    for tx in block.get("transactions", []):
        for raw_op in tx.get("operations", []):
            name, data = op_name_and_value(raw_op)
            if name != "comment":
                continue
            # root posts only
            if data.get("parent_author"):
                continue

            # collect raw tags
            raw = data.get("json_metadata") or ""
            tags = extract_tags_from_json_meta(raw)

            # also treat category/parent_permlink as a tag (skip numeric hive-IDs)
            cat = data.get("parent_permlink") or data.get("category")
            if isinstance(cat, str) and cat and not is_numeric_community(cat.strip().lower()):
                tags.append(cat)

            if not tags:
                continue

            day_bucket = buckets.setdefault(day, {})
            seen = set()
            for t in tags:
                nt = normalize_tag(t)
                if nt and nt not in seen:
                    seen.add(nt)
                    day_bucket[nt] = int(day_bucket.get(nt, 0)) + 1
                    added += 1
    return added

def prune_old_buckets(buckets, now_dt):
    cutoff = window_target_date(now_dt)
    to_del = []
    for day in list(buckets.keys()):
        try:
            d = datetime.strptime(day, "%Y-%m-%d").date()
            if d < cutoff:
                to_del.append(day)
        except Exception:
            to_del.append(day)
    for k in to_del:
        buckets.pop(k, None)

def aggregate_counts(buckets):
    totals = {}
    for day, day_counts in buckets.items():
        if not isinstance(day_counts, dict):
            continue
        for tag, cnt in day_counts.items():
            try:
                c = int(cnt)
            except Exception:
                c = 0
            totals[tag] = totals.get(tag, 0) + c
    totals = {k: v for (k, v) in totals.items() if v >= TAG_MIN_REPEAT}
    items = sorted(totals.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    return items

def process_range(start, end, buckets):
    if end < start:
        return 0
    count = end - start + 1
    added = 0
    blocks = rpc.get_block_range(start, count)

    def _inner(b):
        # unwrap appbase shape
        return b.get("block") if isinstance(b, dict) and "block" in b else b

    used_fallback = False
    if isinstance(blocks, list) and blocks:
        # If none of the range blocks contain transactions, we’ll fall back.
        any_tx = False
        for b in blocks:
            blk = _inner(b) or {}
            if blk.get("transactions"):
                any_tx = True
                added += process_block_into_buckets(blk, buckets)
        if not any_tx:
            used_fallback = True

    if not blocks or used_fallback:
        # Fallback to condenser get_block which should include transactions
        for bn in range(start, end + 1):
            blk = get_block(bn) or {}
            # Some nodes return {"block": {...}} here too; unwrap
            blk = _inner(blk) or blk
            if blk:
                added += process_block_into_buckets(blk, buckets)

    return added

def refresh_once():
    state = load_state()
    buckets = state.get("buckets") or {}
    last = state.get("last_block")
    oldest = state.get("oldest_block")

    now_dt = datetime.utcnow()
    head = get_head_block_num()

    # init range on first run
    if last is None and oldest is None:
        start = max(1, head - BOOTSTRAP_BLOCKS)
        last = start - 1       # nothing processed yet
        oldest = start         # our current oldest boundary
        state["last_block"] = last
        state["oldest_block"] = oldest
        save_state(state)
        log("[tag_cache] initialized range at start={0}, head={1}".format(start, head))

    # prune then check coverage
    prune_old_buckets(buckets, now_dt)
    target_day = window_target_date(now_dt)
    oldest_day = oldest_bucket_day(buckets)
    coverage_ok = (oldest_day is not None and oldest_day <= target_day)

    forward_gap = head - int(last)
    direction = None

    if forward_gap > FORWARD_PRIORITY_GAP:
        # prioritize catching up forward
        f_start = int(last) + 1
        f_end = min(head, f_start + BATCH_BLOCKS - 1)
        direction = "forward"
        log("[tag_cache] forward {0}-{1} (head={2}, gap={3})".format(f_start, f_end, head, forward_gap))
        ops_added = process_range(f_start, f_end, buckets)
        last = f_end
        state["last_block"] = last
    elif int(last) < head:
        # small forward gap; still step forward a bit
        f_start = int(last) + 1
        f_end = min(head, f_start + BATCH_BLOCKS - 1)
        direction = "forward"
        log("[tag_cache] forward {0}-{1} (head={2}, gap={3})".format(f_start, f_end, head, head - int(last)))
        ops_added = process_range(f_start, f_end, buckets)
        last = f_end
        state["last_block"] = last
    elif not coverage_ok and int(oldest) > 1:
        # caught up; extend coverage backward
        b_end = int(oldest) - 1
        # don’t backfill past block 1
        b_start = max(1, b_end - BATCH_BLOCKS + 1)
        direction = "backfill"
        log("[tag_cache] backfill {0}-{1} (target_day={2}, oldest_day={3})".format(
            b_start, b_end, target_day, oldest_day))
        ops_added = process_range(b_start, b_end, buckets)
        oldest = b_start
        state["oldest_block"] = oldest
    else:
        # nothing to do (fully up-to-date and covered)
        direction = "idle"
        ops_added = 0
        log("[tag_cache] up-to-date; direction=idle (head={0}, last={1}, oldest_day={2}, target_day={3})".format(
            head, last, oldest_day, target_day))

    # re-prune (in case backfill stepped beyond window) and aggregate
    prune_old_buckets(buckets, now_dt)
    items = aggregate_counts(buckets)

    # write TagCache
    upsert_tag_cache(items)

    # persist state (with both ends)
    state["buckets"] = buckets
    state["last_block"] = last
    state["oldest_block"] = oldest
    save_state(state)

    log("[tag_cache] {0} done; tags_kept={1}, ops_added={2}, head={3}, last={4}, oldest={5}".format(
        direction, len(items), ops_added, head, last, oldest))

def upsert_tag_cache(items):
    session = session_maker()
    try:
        session.query(TagCache).delete()
        for tag, cnt in items:
            row = TagCache()
            row.tag = tag
            row.repeat = int(cnt)
            session.add(row)
        session.commit()
    finally:
        session.close()

def main():
    log("[tag_cache] using STATE_FILE={0}".format(STATE_FILE))
    while True:
        try:
            refresh_once()
        except Exception as e:
            print("[tag_cache] error: {0}".format(e))
        time.sleep(SLEEP_SECONDS)
