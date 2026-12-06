#!/usr/bin/env bash
# riso-print smoke: 7 PASS lines, about 2 s.
set -euo pipefail
exec ~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py"
