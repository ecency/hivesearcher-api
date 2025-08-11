#!/bin/sh
echo "$(date) wrapper starting" >> /var/log/account-cache.log
. /root/esearch-api/env.sh  # also source env here so running it directly works
exec /root/esearch-api/venv/bin/python /root/esearch-api/run.py account_cache >> /var/log/account-cache.log 2>&1
