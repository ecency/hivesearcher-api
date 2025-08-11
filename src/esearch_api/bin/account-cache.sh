#!/bin/sh
exec ~/esearch-api/venv/bin/python ~/esearch-api/run.py account_cache >> /var/log/account-cache.log 2>&1
