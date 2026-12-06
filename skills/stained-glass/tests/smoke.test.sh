#!/usr/bin/env bash
# Smoke test for the stained-glass engine (about 3 s).
set -euo pipefail
~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py"
