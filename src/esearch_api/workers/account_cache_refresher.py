import os
import time
import json
from datetime import datetime, timedelta
from json.decoder import JSONDecodeError

import requests
from requests.exceptions import RequestException

from esearch_api.db import session_maker
from esearch_api.model import AccountCache

# -------- Config via env --------
RPC_NODES = [x.strip() for x in os.getenv("HIVE_RPC", "https://api.hive.blog,https://api.openhive.network").split(",") if x.strip()]
BATCH_SIZE = int(os.getenv("AC_BATCH_SIZE", "100"))
SLEEP_SECONDS = int(os.getenv("AC_SLEEP_SECONDS", "3600"))
ACTIVE_DAYS = int(os.getenv("AC_ACTIVE_DAYS", "30"))
PREFIX_LIMIT = int(os.getenv("AC_PREFIX_LIMIT", "200"))
MIN_REP = int(os.getenv("AC_MIN_REP", "0"))
HARD_LIMIT = int(os.getenv("AC_HARD_LIMIT", "5000"))

PREFIXES = [str(d) for d in range(10)] + [chr(c) for c in range(ord('a'), ord('z') + 1)]

# -------- RPC helpers --------
class RpcClient(object):
    def __init__(self, nodes):
        self.nodes = nodes
        self.idx = 0

    @property
    def url(self):
        return self.nodes[self.idx % len(self.nodes)]

    def rotate(self):
        self.idx += 1

    def call(self, method, params, timeout=25):
        payload = {"jsonrpc": "2.0", "id": 1, "method": "condenser_api." + method, "params": params}
        tries = 0
        last_err = None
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
                time.sleep(0.5)
        raise RuntimeError("All RPC nodes failed: {0}".format(last_err))

rpc = RpcClient(RPC_NODES)

def lookup_accounts(prefix, limit):
    return rpc.call("lookup_accounts", [prefix, limit]) or []

def get_accounts(names):
    if not names:
        return []
    return rpc.call("get_accounts", [names]) or []

# -------- Parsing helpers --------
def _parse_dt(s):
    if not s or not isinstance(s, str):
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    except Exception:
        return None

def extract_profile(acc):
    for key in ("posting_json_metadata", "json_metadata"):
        try:
            raw = acc.get(key) or ""
            obj = json.loads(raw) if isinstance(raw, str) else (raw or {})
            if isinstance(obj, dict):
                p = obj.get("profile") or {}
                if isinstance(p, dict):
                    return {
                        "name": (p.get("name") or "").replace("\x00", ""),
                        "about": (p.get("about") or "").replace("\x00", "")
                    }
        except (JSONDecodeError, ValueError, TypeError):
            pass
    return {"name": "", "about": ""}

def account_activity_dt(acc):
    return _parse_dt(acc.get("last_post")) or _parse_dt(acc.get("last_vote_time"))

def rep_ok(acc):
    if MIN_REP <= 0:
        return True
    try:
        raw = int(acc.get("reputation", 0))
        return raw >= MIN_REP
    except Exception:
        return False

# -------- Discovery & refresh --------
def discover_candidate_names():
    names = []
    seen = set()
    for p in PREFIXES:
        batch = lookup_accounts(p, PREFIX_LIMIT)
        for n in batch:
            if n and n not in seen:
                seen.add(n)
                names.append(n)
        if len(names) >= HARD_LIMIT:
            break
    return names[:HARD_LIMIT]

def chunks(seq, size):
    buf = []
    for x in seq:
        buf.append(x)
        if len(buf) >= size:
            yield buf
            buf = []
    if buf:
        yield buf

def refresh_once():
    candidates = discover_candidate_names()

    accs = []
    for group in chunks(candidates, BATCH_SIZE):
        accs.extend(get_accounts(group))

    cutoff = datetime.utcnow() - timedelta(days=ACTIVE_DAYS)
    keep = []
    for acc in accs:
        if not rep_ok(acc):
            continue
        prof = extract_profile(acc)
        when = account_activity_dt(acc)
        if when and when > cutoff and (prof["name"] or prof["about"]):
            keep.append({
                "name": acc.get("name"),
                "updated": when,
                "full_name": prof["name"],
                "about": prof["about"],
                "reputation": int(acc.get("reputation", 0))
            })

    if not keep:
        return

    session = session_maker()
    try:
        for row in keep:
            existing = session.query(AccountCache).get(row["name"])
            if existing is None:
                existing = AccountCache()
                existing.name = row["name"]
            existing.updated = row["updated"]
            existing.full_name = row["full_name"]
            existing.about = row["about"]
            existing.reputation = row["reputation"]
            session.merge(existing)
        session.commit()
    finally:
        session.close()

def main():
    while True:
        try:
            refresh_once()
        except Exception as e:
            print("[account_cache_refresher] error: {0}".format(e))
        time.sleep(SLEEP_SECONDS)
