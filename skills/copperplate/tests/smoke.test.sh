#!/usr/bin/env bash
# Smoke test for the copperplate engine (about 2 s).
set -euo pipefail
~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py"
