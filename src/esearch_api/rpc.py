# rpc.py
import os, requests

HIVE_RPC = os.getenv("HIVE_RPC", "https://api.hive.blog")

def rpc_call(method, params):
    r = requests.post(HIVE_RPC, json={"jsonrpc":"2.0","id":1,"method":"condenser_api."+method,"params":params}, timeout=25)
    r.raise_for_status()
    j = r.json()
    if "error" in j: raise RuntimeError(j["error"])
    return j["result"]

def lookup_accounts(prefix, limit=1000):
    return rpc_call("lookup_accounts", [prefix, limit]) or []

def get_accounts(names):
    if not names: return []
    return rpc_call("get_accounts", [names])
