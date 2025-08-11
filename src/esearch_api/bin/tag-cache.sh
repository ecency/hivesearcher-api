#!/usr/bin/env sh
set -eu

BASE_DIR="/root/esearch-api"
LOG_FILE="/var/log/tag-cache.log"
PY="${BASE_DIR}/venv/bin/python"

# Ensure log file/dir exists (avoid silent failures)
mkdir -p "$(dirname "$LOG_FILE")"
: > "$LOG_FILE" 2>/dev/null || true

echo "$(date) tag wrapper starting" >> "$LOG_FILE"

# Load env if present; export vars even if env.sh forgot `export`
if [ -f "${BASE_DIR}/env.sh" ]; then
  set -a
  . "${BASE_DIR}/env.sh"
  set +a
fi

export PYTHONUNBUFFERED=1
cd "$BASE_DIR"

# Replace shell with python; keep logging to a file
exec "$PY" -u "$BASE_DIR/run.py" tag_cache >> "$LOG_FILE" 2>&1
