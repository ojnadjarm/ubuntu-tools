#!/usr/bin/env bash
# 5 PASS lines in about 2 s; panels written to $1 (default /tmp/lc-smoke).
set -euo pipefail
exec ~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py" "${1:-/tmp/lc-smoke}"
