#!/usr/bin/env bash
# T381: agent-verify writes green/red check.json into a temp AGENT_WORK only.
set -uo pipefail
BIN="$HOME/agents/bin"
FIX="$BIN/tests/fixtures/brief-check"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export AGENT_WORK="$WORK" MEMORY_HOME="$WORK/memory"
. "$HOME/agents/bin/tests/lib/assert.sh"

# 1. verify green: rc 0, backticks stripped, json ok=true under the temp AGENT_WORK.
"$BIN/agent-verify" "$FIX/T901-green.md" >/dev/null; rc=$?
j="$WORK/evidence/T901/check.json"
[ "$rc" = 0 ] && python3 -c "import json,sys;d=json.load(open('$j'));sys.exit(not(d['ok'] and d['rc']==0 and d['check']=='echo hello && true' and d['stdout_tail']=='hello'))" \
  && ok 'green check.json' || nok 'green' "rc=$rc"

# 2. verify red: rc 1, json ok=false rc=3 with stderr.
"$BIN/agent-verify" "$FIX/T902-red.md" >/dev/null; rc=$?
j="$WORK/evidence/T902/check.json"
[ "$rc" = 1 ] && python3 -c "import json,sys;d=json.load(open('$j'));sys.exit(not(d['ok'] is False and d['rc']==3 and d['stderr_tail']=='boom'))" \
  && ok 'red check.json' || nok 'red' "rc=$rc"

# 3. no CHECK line: rc 2, nothing written; timeout gives rc 124.
"$BIN/agent-verify" "$FIX/T903-bare.md" 2>/dev/null; rc=$?
[ "$rc" = 2 ] && [ ! -e "$WORK/evidence/T903" ] && ok 'no CHECK → rc 2, no evidence' || nok 'no CHECK' "rc=$rc"
printf 'CHECK: sleep 5\n' > "$WORK/T904-slow.md"
"$BIN/agent-verify" --timeout 1 "$WORK/T904-slow.md" >/dev/null; rc=$?
[ "$rc" = 1 ] && grep -q '"rc": 124' "$WORK/evidence/T904/check.json" && ok 'timeout → rc 124 recorded' || nok 'timeout' "rc=$rc"
# T412: a timeout kills the whole process group, so a backgrounded grandchild does not survive.
printf 'CHECK: sleep 300 & echo $! > %s/T905.pid; wait\n' "$WORK" > "$WORK/T905-bg.md"
"$BIN/agent-verify" --timeout 2 "$WORK/T905-bg.md" >/dev/null; rc=$?
pid=$(cat "$WORK/T905.pid" 2>/dev/null); sleep 0.2
alive=0; [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && { alive=1; kill "$pid"; }
[ "$rc" = 1 ] && [ "$alive" = 0 ] && grep -q '"rc": 124' "$WORK/evidence/T905/check.json" \
  && ok 'timeout kills the process group (0 survivors)' || nok 'timeout group' "rc=$rc survivors=$alive"

[ "$bad" = 0 ] && echo "all brief-check cases pass" || echo "FAILURES"
exit "$bad"
