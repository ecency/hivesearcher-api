import json
from json.decoder import JSONDecodeError

def extract_profile(acc):
    for key in ("posting_json_metadata", "json_metadata"):
        try:
            raw = acc.get(key) or ""
            obj = json.loads(raw) if isinstance(raw, str) else (raw or {})
            if isinstance(obj, dict):
                p = obj.get("profile") or {}
                if isinstance(p, dict) and (p.get("name") or p.get("about")):
                    return p
        except (JSONDecodeError, ValueError, TypeError):
            pass
    return {}
