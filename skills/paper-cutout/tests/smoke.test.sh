#!/usr/bin/env bash
# paper-cutout smoke: 4 PASS lines, about 20 s (first texture build).
set -euo pipefail
exec ~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py" "${1:-/tmp/papercut-smoke.png}"
