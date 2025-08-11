import os
import time
import json
from datetime import datetime, timedelta
from json.decoder import JSONDecodeError
from typing import List, Dict, Any, Iterable

import requests
from requests.exceptions import RequestException

from esearch_api.db import session_maker
from esearch_api.model import AccountCache

# ---------------------------
# Config via env
# ---------------------------
RPC_NODES = [x.strip() for x in os.getenv("HIVE_RPC", "https://api.hive.blog,https://api.openhive.network").split(",") if x.strip()]
BATCH_SIZE = int(os.getenv("AC_BATCH_SIZE", "100"))                  # get_accounts batch size (<=100)
SLEEP_SECONDS = int(os.getenv("AC_SLEEP_SECONDS", "3600"))           # main loop sleep
ACTIVE_DAYS = int(os.getenv("AC_ACTIVE_DAYS", "365"))                 # only keep accounts active in last N days
PREFIX_LIMIT = int(os.getenv("AC_PREFIX_LIMIT", "200"))              # how many names per prefix from lookup_accounts
MIN_REP = int(os.getenv("AC_MIN_REP", "0"))                          # optional raw reputation floor (int64 style)
HARD_LIMIT = int(os.getenv("AC_HARD_LIMIT", "5000"))                 # safety cap per cycle

# a-z and digits: broad enough to discover most accounts without Hivemind
PREFIXES = [str(d) for d in range(10)] + [chr(c) for c in range(ord('a'), ord('z') + 1)]

# ---------------------------
# RPC helpers
# ---------------------------
class RpcClient:
    def __init__(self, nodes: List[str]):
        self.nodes = nodes
        self.idx = 0

    @property
    def url(self):
        return self.nodes[self.idx % len(self.nodes)]

    def rotate(self):
        self.idx += 1

    def call(self, method: str, params: list, timeout=25) -> Any:
        payload = {"jsonrpc": "2.0", "id": 1, "method": f"condenser_api.{method}", "params": params}
        tries = 0
        last_err = None
        while tries < len(self.nodes):
            try:
                r = requests.post(self.url, json=payload, timeout=timeout)
                r.raise_for_status()
                j = r.json()
                if "error" in j:
                    raise RuntimeError(f"RPC error from {self.url}: {j['error']}")
                return j["result"]
            except (RequestException, ValueError, RuntimeError) as e:
                last_err = e
                self.rotate()
                tries += 1
                time.sleep(0.5)
        raise RuntimeError(f"All RPC nodes failed: {last_err}")

rpc = RpcClient(RPC_NODES)

def lookup_accounts(prefix: str, limit: int) -> List[str]:
    # returns list of names for prefix; may include empty/full matches
    return rpc.call("lookup_accounts", [prefix, limit]) or []

def get_accounts(names: List[str]) -> List[Dict[str, Any]]:
    if not names:
        return []
    return rpc.call("get_accounts", [names]) or []

# ---------------------------
# Parsing helpers
# ---------------------------
def _parse_dt(s: str) -> datetime | None:
    if not s or not isinstance(s, str):
        return None
    try:
        # Hive RPC returns "YYYY-MM-DDTHH:MM:SS"
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    except Exception:
        return None

def extract_profile(acc: Dict[str, Any]) -> Dict[str, str]:
    for key in ("posting_json_metadata", "json_metadata"):
        try:
            raw = acc.get(key) or ""
            obj = json.loads(raw) if isinstance(raw, str) else (raw or {})
            if isinstance(obj, dict):
                p = obj.get("profile") or {}
                if isinstance(p, dict):
                    return {
                        "name": (p.get("name") or "").replace("\x00", ""),
                        "about": (p.get("about") or "").replace("\x00", ""),
                    }
        except (JSONDecodeError, ValueError, TypeError):
            continue
    return {"name": "", "about": ""}

def account_activity_dt(acc: Dict[str, Any]) -> datetime | None:
    return _parse_dt(acc.get("last_post")) or _parse_dt(acc.get("last_vote_time"))

def rep_ok(acc: Dict[str, Any]) -> bool:
    if MIN_REP <= 0:
        return True
    try:
        # RPC returns raw int64 reputation as string
        raw = int(acc.get("reputation", 0))
        return raw >= MIN_REP
    except Exception:
        return False

# ---------------------------
# Discovery & refresh
# ---------------------------
def discover_candidate_names() -> List[str]:
    """Collect candidate names by querying multiple prefixes and deduping."""
    names: list[str] = []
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

def chunks(it: Iterable[str], size: int) -> Iterable[List[str]]:
    buf = []
    for x in it:
        buf.append(x)
        if len(buf) >= size:
            yield buf
            buf = []
    if buf:
        yield buf

def refresh_once():
    candidates = discover_candidate_names()

    # hydrate accounts
    accs: list[Dict[str, Any]] = []
    for group in chunks(candidates, BATCH_SIZE):
        accs.extend(get_accounts(group))

    # filter & map to AccountCache rows
    cutoff = datetime.utcnow() - timedelta(days=ACTIVE_DAYS)
    keep: list[Dict[str, Any]] = []
    for acc in accs:
        if not rep_ok(acc):
            continue
        prof = extract_profile(acc)
        when = account_activity_dt(acc)
        if when and when > cutoff and (prof["name"] or prof["about"]):
            keep.append({
                "name": acc["name"],
                "updated": when,
                "full_name": prof["name"],
                "about": prof["about"],
                "reputation": acc.get("reputation"),
            })

    if not keep:
        return

    # upsert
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
            # don't crash the loop; log if you have logger
            print(f"[account_cache_refresher] error: {e}", flush=True)
        time.sleep(SLEEP_SECONDS)
