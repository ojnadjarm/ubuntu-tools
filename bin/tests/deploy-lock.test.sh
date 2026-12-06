#!/usr/bin/env bash
# deploy-lock: a second deploy while the lock is held exits 4; sites publish takes deploy-lock site-<name> (T2389).
# Fixture only: HARNESS_HOME, SITES_ROOT, SITES_STATE are temp; the locked publish stops before any copy.
set -uo pipefail
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; . "$B/tests/lib/assert.sh"; bad=0
T=$(mktemp -d); trap 'kill "${H:-0}" 2>/dev/null; rm -rf "$T"' EXIT
export HARNESS_HOME="$T/agents"; mkdir -p "$HARNESS_HOME/state"
"$B/deploy-lock" fx -- bash -c "touch $T/held; sleep 5" >/dev/null 2>&1 & H=$!
for _ in $(seq 50); do [ -e "$T/held" ] && break; sleep 0.1; done
DEPLOY_LOCK_WAIT=0 "$B/deploy-lock" fx -- true >/dev/null 2>&1; is 'second deploy-lock while locked exits 4' "$?" 4
is 'the command sees DEPLOY_LOCK_ENV' "$("$B/deploy-lock" fy -- bash -c 'echo "$DEPLOY_LOCK_ENV"' | sed -n 2p)" fy
exec 8>"$HARNESS_HOME/state/deploy-site-ailearning.lock"; flock -n 8
SITES_ROOT="$T/root" SITES_STATE="$T/sstate" SITES_URL=http://127.0.0.1:9 DEPLOY_LOCK_WAIT=0 \
  "$B/sites" publish ailearning --no-build >/dev/null 2>&1; is 'sites publish while site-ailearning is locked exits 4' "$?" 4
ev 'locked publish copied nothing' '[ ! -e "$T/root/ailearning" ]'
exit $bad
