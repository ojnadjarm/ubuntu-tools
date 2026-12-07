#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2154  # ev evals its single-quoted checks; bad comes from lib/assert.sh
# T2440 moodle-keep backs up nothing (owner 2026-12-07: the envs are throwaway test sites): no file under the backups
# folder, no pg_dump, no restore proof, no "dumps:" report line; the keep itself (compose up, http, prune) still runs.
# Sandbox only (AGENTS.md §5.6): temp MOODLE_ENVS_DIR, HOME and AGENT_WORK; docker, curl and logrotate are stubs.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; KEEP="$HERE/../moodle-keep"
. "$HERE/lib/assert.sh"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
ENVS="$TMP/envs"; ST="$TMP/stubs"; FH="$TMP/home"; FB="$FH/agent-work/backups"
mkdir -p "$ENVS/v1/www" "$ST" "$FH/agents/log" "$FB"
printf 'name: v1\nservices:\n  app:\n    volumes:\n      - ./www:/var/www/html\n' >"$ENVS/v1/docker-compose.yml"
printf "<?php\n\$CFG->wwwroot = 'http://fixture.invalid';\n\$CFG->dbuser = 'u';\n\$CFG->dbname = 'd';\n" >"$ENVS/v1/www/config.php"
cat >"$ST/docker" <<EOS
#!/usr/bin/env bash
echo "docker \$*" >>"$TMP/calls"
case "\$1" in ps) echo cid1 ;; exec) case "\$*" in *pg_dump*) echo "-- fixture dump" ;; *"count(*)"*) echo 150 ;; esac ;; esac
exit 0
EOS
printf '#!/bin/sh\necho 200\n' >"$ST/curl"
printf '#!/bin/sh\nexit 0\n' >"$ST/logrotate"
chmod +x "$ST"/*
is 'selftest: docker is the stub' "$(PATH="$ST:$PATH" command -v docker)" "$ST/docker"
is 'selftest: backups folder is in the sandbox' "${FB#"$TMP"/}" home/agent-work/backups

R="$TMP/REPORT.md"; : >"$TMP/calls"
out=$(HOME="$FH" HARNESS_CONFIG=/nonexistent AGENT_WORK="$FH/agent-work" FLEET_BACKUPS_DIR= MOODLE_ENVS_DIR="$ENVS" \
  PATH="$ST:$PATH" bash "$KEEP" --report "$R" 2>&1); rc=$?
is 'run: exit 0' "$rc" 0
is 'run: no file under the backups folder' "$(find "$FB" -mindepth 1 | wc -l)" 0
ev 'run: no pg_dump, createdb, psql or dropdb' '! grep -qE "pg_dump|createdb|psql|dropdb" "$TMP/calls"'
ev 'run: compose up and prune still run' 'grep -q "^docker compose up" "$TMP/calls" && grep -q "^docker image prune" "$TMP/calls"'
ev 'run: no dump or restore line' '! grep -qiE "dump|restore" <<<"$out"'
ev 'report: no dumps line' '[ -s "$R" ] && ! grep -qi "dump" "$R"'

dry=$(HOME="$FH" HARNESS_CONFIG=/nonexistent AGENT_WORK="$FH/agent-work" FLEET_BACKUPS_DIR= MOODLE_ENVS_DIR="$ENVS" \
  PATH="$ST:$PATH" bash "$KEEP" --dry-run 2>&1)
ev 'dry-run: no pg_dump, restore or retention stage' '! grep -qiE "pg_dump|restore|retention" <<<"$dry"'
exit $bad
