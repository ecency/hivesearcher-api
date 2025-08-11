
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
SLEEP_SECONDS = int(os.getenv("TAG_SLEEP_SECONDS", "60"))  # dial back up (e.g., 3600) after initial sync
BATCH_BLOCKS = int(os.getenv("TAG_BATCH_BLOCKS", "500"))   # process up to this many blocks per tick
BOOTSTRAP_BLOCKS = int(os.getenv("TAG_BOOTSTRAP_BLOCKS", "10512000"))  # ~365 days at 3s/block
RPC_TIMEOUT = int(os.getenv("TAG_RPC_TIMEOUT", "6"))
BLOCK_RANGE_MAX = int(os.getenv("TAG_BLOCK_RANGE_MAX", "1000"))  # typical node cap

# Ensure state dir exists
try:
    d = os.path.dirname(STATE_FILE)
    if d and not os.path.isdir(d):
        os.makedirs(d)
except Exception:
    pass

# ---------------- Tag normalization ----------------
TAG_RE = re.compile(r'^[a-z0-9\-]{1,24}$')      # classic Hive tag rules
COMMUNITY_RE = re.compile(r'^hive-\d+$')        # numeric community IDs only

def is_numeric_community(tag):
    return isinstance(tag, str) and COMMUNITY_RE.match(tag) is not None

def normalize_tag(t):
    if not isinstance(t, str):
        return None
    t = t.strip().lower()
    if not TAG_RE.match(t):
        return None
    # Keep hive-* tags unless they are numeric community IDs
    if is_numeric_community(t):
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
        # method like "block_api.get_block_range"
        if isinstance(params, dict):
            payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": [params]}
        else:
            payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        return self._post(payload, timeout)

    def get_block_range(self, start, count):
        """Try block_api.get_block_range with common param shapes.
           Returns a list of block dicts or None if unsupported."""
        start = int(start); count = int(count)
        if count <= 0:
            return []
        if count > BLOCK_RANGE_MAX:
            count = BLOCK_RANGE_MAX
        candidates = [
            {"starting_block_num": start, "count": count},  # common
            {"start": start, "count": count},               # alt
            [start, count],                                 # positional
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

# ---------------- State (per-day buckets) ----------------
def load_state():
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"last_block": None, "buckets": {}}  # buckets: { "YYYY-MM-DD": {tag: count, ...}, ... }

def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.rename(tmp, STATE_FILE)

def ymd_from_timestamp(ts):
    # ts like "2025-08-11T12:34:56"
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

# ---------------- Core ----------------
def process_block_into_buckets(block, buckets):
    ts = block.get("timestamp")
    day = ymd_from_timestamp(ts)
    if not day:
        return 0

    added = 0
    for tx in block.get("transactions", []):
        for op in tx.get("operations", []):
            # op is like ["comment", { .. }]
            if not isinstance(op, list) or len(op) != 2:
                continue
            if op[0] != "comment":
                continue
            data = op[1] or {}
            # root posts only
            if data.get("parent_author"):
                continue

            # collect raw tags
            raw = data.get("json_metadata") or ""
            tags = extract_tags_from_json_meta(raw)

            # Some clients use category/parent_permlink as a primary tag
            cat = data.get("parent_permlink") or data.get("category")
            if isinstance(cat, str) and cat and not is_numeric_community(cat.strip().lower()):
                tags.append(cat)

            if not tags:
                continue

            # normalize & de-dupe per post; keep non-numeric hive-*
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
    cutoff = now_dt.date() - timedelta(days=TAG_WINDOW_DAYS)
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
    # apply threshold and sort desc
    totals = {k: v for (k, v) in totals.items() if v >= TAG_MIN_REPEAT}
    items = sorted(totals.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    return items

def refresh_once():
    state = load_state()
    buckets = state.get("buckets") or {}
    last = state.get("last_block")

    print("[tag_cache] starting refresh_once")
    head = get_head_block_num()
    print("[tag_cache] head={0}".format(head))

    # Bootstrap: if no last, start BOOTSTRAP_BLOCKS behind head (but not below 1)
    if last is None:
        start = max(1, head - BOOTSTRAP_BLOCKS)
    else:
        start = int(last) + 1

    if start > head:
        # nothing new; still rebuild TagCache in case window changed
        now_dt = datetime.utcnow()
        prune_old_buckets(buckets, now_dt)
        items = aggregate_counts(buckets)
        upsert_tag_cache(items)
        save_state({"last_block": head, "buckets": buckets})
        print("[tag_cache] up-to-date; tags_kept={0}".format(len(items)))
        return

    end = min(head, start + BATCH_BLOCKS - 1)
    print("[tag_cache] last={0} start={1} end={2} batch={3}".format(last, start, end, BATCH_BLOCKS))

    count = end - start + 1
    processed = 0

    # Fast path: block_api.get_block_range
    blocks = rpc.get_block_range(start, count)
    if isinstance(blocks, list) and blocks:
        for blk in blocks:
            if blk:
                processed += process_block_into_buckets(blk, buckets)
    else:
        # Fallback to single-block calls
        for bn in range(start, end + 1):
            blk = get_block(bn)
            if blk:
                processed += process_block_into_buckets(blk, buckets)
            if (bn - start) % 50 == 0:
                print("[tag_cache] processed up to block {0}".format(bn))

    # prune window & aggregate
    now_dt = datetime.utcnow()
    prune_old_buckets(buckets, now_dt)
    items = aggregate_counts(buckets)

    # write TagCache
    upsert_tag_cache(items)

    # persist state
    state["last_block"] = end
    state["buckets"] = buckets
    save_state(state)

    print("[tag_cache] blocks {0}-{1}/{2}, ops_added={3}, tags_kept={4}".format(
        start, end, head, processed, len(items)))

def upsert_tag_cache(items):
    # items = [(tag, count), ...]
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
    while True:
        try:
            refresh_once()
        except Exception as e:
            print("[tag_cache] error: {0}".format(e))
        time.sleep(SLEEP_SECONDS)
