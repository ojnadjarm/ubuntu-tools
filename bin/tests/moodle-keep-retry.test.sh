#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2034,SC2154,SC1007  # ev evals its single-quoted checks; bad comes from lib/assert.sh
# T2399 moodle-keep retries a stack that is down or not answering once (compose up again after MOODLE_KEEP_RETRY_WAIT s)
# and with --report writes the REPORT.md lines on exit 0, none on a failure. T2399_KEEP=<file> tests another copy.
# Sandbox only (AGENTS.md §5.6): temp MOODLE_ENVS_DIR, HOME and AGENT_WORK; docker, curl, sleep and logrotate are stubs; the selftest proves it.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; KEEP="${T2399_KEEP:-$HERE/../moodle-keep}"
. "$HERE/lib/assert.sh"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
ENVS="$TMP/envs"; ST="$TMP/stubs"; FH="$TMP/home"
mkdir -p "$ENVS/v1/www" "$ST" "$FH/agents/log"
printf 'name: v1\nservices:\n  app:\n    volumes:\n      - ./www:/var/www/html\n' >"$ENVS/v1/docker-compose.yml"
printf "<?php\n\$CFG->wwwroot = 'http://fixture.invalid';\n\$CFG->dbuser = 'u';\n\$CFG->dbname = 'd';\n" >"$ENVS/v1/www/config.php"
# docker: "compose up" fails while $TMP/compose-fails exists; curl answers 000 for the first $TMP/curl-down calls.
cat >"$ST/docker" <<EOS
#!/usr/bin/env bash
echo "docker \$*" >>"$TMP/calls"
case "\$1" in
  ps) echo cid1 ;;
  compose) [ -e "$TMP/compose-fails" ] && exit 1; exit 0 ;;
  exec) case "\$*" in *pg_dump*) echo "-- fixture dump" ;; *"count(*)"*) echo 150 ;; esac ;;
  *) echo "stub" ;;
esac
EOS
cat >"$ST/curl" <<EOS
#!/usr/bin/env bash
n=\$(cat "$TMP/curl-down" 2>/dev/null || echo 0)
if [ "\$n" -gt 0 ]; then echo \$((n - 1)) >"$TMP/curl-down"; echo 000; else echo 200; fi
EOS
printf '#!/bin/sh\necho "sleep $*" >>"%s"\n' "$TMP/calls" >"$ST/sleep"
printf '#!/bin/sh\nexit 0\n' >"$ST/logrotate"
chmod +x "$ST"/*
is 'selftest: docker is the stub' "$(PATH="$ST:$PATH" command -v docker)" "$ST/docker"
is 'selftest: sleep is the stub' "$(PATH="$ST:$PATH" command -v sleep)" "$ST/sleep"

R="$TMP/REPORT.md"
keep() { rm -f "$R"; : >"$TMP/calls"
  HOME="$FH" HARNESS_CONFIG=/nonexistent AGENT_WORK="$FH/agent-work" FLEET_BACKUPS_DIR= MOODLE_ENVS_DIR="$ENVS" MOODLE_KEEP_RETRY_WAIT=7 PATH="$ST:$PATH" \
    bash "$KEEP" --report "$R" 2>&1; }

out=$(keep); is 'healthy env: exit 0' "$?" 0
ev 'healthy env: no retry' '! grep -q "^sleep 7$" "$TMP/calls"'
is 'exit 0 report: done, disk (T2440: no dumps line)' "$(cut -d' ' -f1,2 "$R" 2>/dev/null | paste -sd'|')" '== done|disk '"$(df -h / | awk 'NR==2{print $5}')"
grep -q '^== done rc=0 (' "$R" 2>/dev/null && ok 'exit 0 report: the done line' || nok 'exit 0 report: the done line' "$(cat "$R" 2>&1)"

echo 32 >"$TMP/curl-down"   # 30 polls fail, then the retry's poll answers
out=$(keep); is 'http down then up after a retry: exit 0' "$?" 0
grep -q '^  retry in 7s (compose up ok, http 000)$' <<<"$out" && ok 'the retry is named' || nok 'the retry is named' "$out"
is 'compose up ran twice' "$(grep -c '^docker compose up' "$TMP/calls")" 2
ev 'waited the retry time once' '[ "$(grep -c "^sleep 7$" "$TMP/calls")" = 1 ]'

touch "$TMP/compose-fails"
out=$(keep); rc=$?
is 'compose up fails twice: exit 1' "$rc" 1
grep -q '^FAIL v1: compose up$' <<<"$out" && ok 'the compose stage is named' || nok 'the compose stage is named' "$out"
is 'compose up tried twice' "$(grep -c '^docker compose up' "$TMP/calls")" 2
ev 'a failed run writes no report' '[ ! -e "$R" ]'
rm -f "$TMP/compose-fails"
ev 'no dump, in the sandbox or the real folder (T2440)' '[ ! -e "$FH/agent-work/backups/moodle" ] && [ ! -e "$HOME/agent-work/backups/moodle/v1" ]'
exit $bad
