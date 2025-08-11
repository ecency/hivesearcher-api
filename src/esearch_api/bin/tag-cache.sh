# /root/esearch-api/src/esearch_api/bin/tag-cache.sh
#!/bin/sh
echo "$(date) tag wrapper starting" >> /var/log/tag-cache.log
. /root/esearch-api/env.sh
export PYTHONUNBUFFERED=1
exec /root/esearch-api/venv/bin/python -u /root/esearch-api/run.py tag_cache >> /var/log/tag-cache.log 2>&1
