#!/bin/sh
echo "$(date) wrapper starting" >> /var/log/account-cache.log
. /root/esearch-api/env.sh   # ensures DB_URI (and HIVE_RPC/AC_* if set)
export PYTHONUNBUFFERED=1
exec /root/esearch-api/venv/bin/python -u /root/esearch-api/run.py account_cache >> /var/log/account-cache.log 2>&1
