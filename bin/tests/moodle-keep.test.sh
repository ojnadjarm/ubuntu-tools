#!/usr/bin/env bash
# TSP-010: moodle-keep must read its envs root from MOODLE_ENVS_DIR, not a hardcoded $HOME path.
# It also finds config.php through the compose mount at /var/www/html and skips stacks without one.
# Runs against a temp MOODLE_ENVS_DIR with one fake env dir and stubbed docker/curl on PATH —
# never the real ~/moodle-envs or real docker (AGENTS.md §5.6).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEEP="$HERE/../moodle-keep"
TMP="$(mktemp -d)"
REAL_AW="$HOME/agent-work"
trap 'rm -rf "$TMP"' EXIT

ENVS="$TMP/envs"
STUBS="$TMP/stubs"
mkdir -p "$ENVS/v1/www" "$ENVS/v2" "$ENVS/svc" "$TMP/elsewhere/moodle" "$STUBS"

cat > "$ENVS/v1/docker-compose.yml" <<'EOF'
name: v1
services:
  app:
    volumes:
      - ./www:/var/www/html
EOF

cat > "$ENVS/v2/docker-compose.yml" <<EOF
name: v2
services:
  app:
    volumes:
      - $TMP/elsewhere/moodle:/var/www/html
EOF

cat > "$ENVS/svc/docker-compose.yml" <<'EOF'
name: svc
services:
  redis:
    image: redis:7-alpine
EOF

for cfg in "$ENVS/v1/www/config.php" "$TMP/elsewhere/moodle/config.php"; do
  cat > "$cfg" <<'EOF'
<?php
$CFG->wwwroot = 'http://fixture.invalid';
$CFG->dbuser = 'u';
$CFG->dbname = 'd';
EOF
done

cat > "$STUBS/docker" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  ps) echo cid1 ;;
  exec)
    args="$*"
    case "$args" in
      *pg_dump*) echo "-- fixture dump" ;;
      *"php "*cron.php*) if [ "${FAKE_CRON:-}" = pending ]; then echo "Moodle upgrade pending, cron execution suspended."; exit 1; fi ;;
      *"count(*)"*) echo 150 ;;
      *) exit 0 ;;
    esac
    ;;
  image|builder) echo "stub prune" ;;
  compose) exit 0 ;;
  *) exit 0 ;;
esac
EOF

cat > "$STUBS/curl" <<'EOF'
#!/usr/bin/env bash
echo 200
EOF

chmod +x "$STUBS"/docker "$STUBS"/curl

# Fake HOME and AGENT_WORK too: dumps go to $FLEET_BACKUPS_DIR ($AGENT_WORK/backups), logrotate is $HOME-relative,
# and a test must never write into the real backups tree (AGENTS.md §5.6).
FAKE_HOME="$TMP/home"
export AGENT_WORK="$FAKE_HOME/agent-work"; unset FLEET_BACKUPS_DIR
mkdir -p "$FAKE_HOME/agents/log"
echo '{"fixture":1}' > "$FAKE_HOME/agents/log/actions.jsonl"
printf '%s {\n    daily\n    rotate 30\n    missingok\n    notifempty\n    copytruncate\n}\n' \
  "$FAKE_HOME/agents/log/actions.jsonl" > "$FAKE_HOME/agents/log/logrotate.conf"

out="$(HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$STUBS:$PATH" bash "$KEEP" 2>&1)"
rc=$?

pass=1
echo "$out" | grep -q '^== v1$' || { echo "FAIL: fixture env 'v1' not found under MOODLE_ENVS_DIR"; pass=0; }
echo "$out" | grep -q "$HOME/moodle-envs" && { echo "FAIL: real ~/moodle-envs path leaked into output"; pass=0; }
for real in "$HOME/agents/backups" "$HOME/agent-work/backups"; do
  [ -e "$real/moodle/v1" ] && { echo "FAIL: fixture backup leaked into real $real"; pass=0; }
done
[ "$rc" = 0 ] || { echo "FAIL: rc=$rc"; pass=0; }
# T2440: no dumps any more (owner 2026-12-07: throwaway test sites).
[ -e "$FAKE_HOME/agent-work/backups/moodle" ] && { echo "FAIL: a dump was written"; pass=0; }
echo "$out" | grep -A1 '^== svc$' | grep -q 'skipped: not a Moodle env' || { echo "FAIL: svc not skipped"; pass=0; }
[ -e "$FAKE_HOME/agent-work/backups/moodle/svc" ] && { echo "FAIL: svc was dumped"; pass=0; }

# TSP-038: a cron run that says "upgrade pending" is named, with the owner's upgrade command.
echo KEEP_CRON=1 > "$ENVS/v1/agent.env"
out2="$(HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$STUBS:$PATH" FAKE_CRON=pending bash "$KEEP" 2>&1)"
echo "$out2" | grep -qx 'FAIL v1: upgrade pending — run: docker exec cid1 php /var/www/html/admin/cli/upgrade.php --non-interactive' ||
  { echo "FAIL: no 'upgrade pending' line"; echo "$out2" | grep -i cron; pass=0; }
out3="$(HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$STUBS:$PATH" bash "$KEEP" 2>&1)"
{ echo "$out3" | grep -q '^  cron ok$' && ! echo "$out3" | grep -q 'upgrade pending'; } || { echo "FAIL: healthy cron not 'cron ok'"; pass=0; }

# F01: logrotate lives in /usr/sbin, which agent@.service's PATH lacks; it must still run, and a failure is named.
AGENT_PATH="$STUBS:/usr/local/bin:/usr/bin:/bin"
out4="$(HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$AGENT_PATH" bash "$KEEP" 2>&1)"
{ echo "$out4" | grep -q '^  logrotate ok$' && [ -s "$FAKE_HOME/agents/log/.logrotate.state" ]; } ||
  { echo "FAIL: logrotate did not run under the agent@ PATH"; echo "$out4" | tail -4; pass=0; }
mkdir -p "$TMP/badlr"; printf '#!/bin/sh\necho "error: fixture" >&2; exit 1\n' > "$TMP/badlr/logrotate"; chmod +x "$TMP/badlr/logrotate"
out5="$(HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$TMP/badlr:$AGENT_PATH" bash "$KEEP" 2>&1)"; rc5=$?
{ echo "$out5" | grep -q '^FAIL logrotate' && [ "$rc5" = 1 ]; } || { echo "FAIL: logrotate error not reported (rc=$rc5)"; pass=0; }

# T2649: a compose project in DOCKER_RETIRED is never brought up again; its folder stays.
out6="$(HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$STUBS:$PATH" DOCKER_RETIRED="x v2" bash "$KEEP" 2>&1)"
echo "$out6" | grep -A1 '^== v2$' | grep -q 'skipped: retired' || { echo "FAIL: retired v2 not skipped"; pass=0; }
echo "$out6" | grep -A1 '^== v1$' | grep -q 'skipped' && { echo "FAIL: v1 skipped"; pass=0; }
printf 'DOCKER_RETIRED="v2"\n' > "$TMP/retired.env"
out7="$(env -u DOCKER_RETIRED HOME="$FAKE_HOME" MOODLE_ENVS_DIR="$ENVS" PATH="$STUBS:$PATH" HARNESS_CONFIG="$TMP/retired.env" bash "$KEEP" --dry-run 2>&1)"
echo "$out7" | grep -A1 '^== v2$' | grep -q 'skipped: retired' || { echo "FAIL: DOCKER_RETIRED not read from config.env"; pass=0; }

for real in "$HOME/agents/backups" "$REAL_AW/backups"; do
  [ -e "$real/moodle/v1" ] && { echo "FAIL: a fixture run leaked into real $real"; pass=0; }
done
if [ "$pass" = 1 ]; then
  echo "PASS moodle-keep honours MOODLE_ENVS_DIR (rc=$rc)"
  exit 0
else
  echo "$out"
  exit 1
fi
