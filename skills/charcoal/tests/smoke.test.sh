#!/usr/bin/env bash
# Smoke test for the charcoal engine and the Schwarzschild ray tracer (about 3 s).
set -euo pipefail
OMP_NUM_THREADS=2 ~/.local/opt/inkwash/bin/python "$(dirname "$0")/smoke.py"
