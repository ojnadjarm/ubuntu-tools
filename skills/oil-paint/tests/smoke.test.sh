#!/usr/bin/env bash
# Smoke test for the oil-paint engine (about 2 s; compiles the C compositor on first run).
set -euo pipefail
~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py"
