#!/usr/bin/env bash
# `pc status --facts`: the serve row and the Moodle lines, read live or from a fixture; pc_unit_loops (T463).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PCS="$HERE/../pc-status"
. "$HOME/agents/bin/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
# One stubbed fixture machine (silent system tools, a private probe cache); only case 1 reads the live machine.
mkdir -p "$WORK/sbin" "$WORK/run/pc-status"
for c in docker tailscale sensors systemctl loginctl tmux ip resolvectl journalctl curl ping sudo nmcli iwgetid \
  upower powerprofilesctl playerctl gdbus busctl claude smartctl; do printf '#!/bin/sh\nexit 0\n' >"$WORK/sbin/$c"; done
chmod +x "$WORK/sbin"/*
facts() { env PATH="$WORK/sbin:$PATH" XDG_RUNTIME_DIR="$WORK/run" "$PCS" --facts "$@"; }

# --- 1. the live machine: a private cache and a refusing sudo (T1136), so no root `ufw status` and the live cache untouched
mkdir -p "$WORK/live/nosudo"; printf '#!/bin/sh\nexit 1\n' >"$WORK/live/nosudo/sudo"; chmod +x "$WORK/live/nosudo/sudo"
blk=$(PATH="$WORK/live/nosudo:$PATH" XDG_RUNTIME_DIR="$WORK/live" "$PCS" --facts)
if [ -n "$(tailscale serve status --json 2>/dev/null | jq -r '.Web // {} | keys[]' 2>/dev/null)" ]; then
  grep -qE '^\| [0-9, ]+ \| tailscale serve \(tailscaled\) https [0-9]+→[0-9]+' <<<"$blk" && ok "serve row generated live" || nok "serve row" "missing"
else ok "serve row skipped (no tailscale serve here)"; fi
if docker ps --format '{{.Names}} {{.Ports}}' 2>/dev/null | grep -qE '^moodle[0-9]+-app-1 .*->80/tcp'; then
  grep -qE '^- Moodle .*:[0-9]+\)? · code `' <<<"$blk" && ok "a running Moodle shows its port" || nok "a running Moodle shows its port" "$(grep '^- Moodle ' <<<"$blk")"
else ok "Moodle port skipped (no running site)"; fi

# --- 2. T271: only stacks with a /var/www/html mount (moodle-keep's rule) are Moodle envs
# T398: a stopped env shows the code dir its compose file mounts, not a guessed <env>/www.
envs="$WORK/envs"; mkdir -p "$envs/9.9" "$envs/9.8" "$envs/9.7" "$envs/svc"
printf 'services:\n  app:\n    volumes:\n      - ./www:/var/www/html\n' >"$envs/9.9/docker-compose.yml"
printf 'services:\n  api:\n    volumes:\n      - ./data:/srv/data\n' >"$envs/svc/docker-compose.yml"
cp "$envs/9.9/docker-compose.yml" "$envs/9.8/"
printf 'services:\n  app:\n    volumes:\n      - /srv/x/moodle:/var/www/html\n' >"$envs/9.7/docker-compose.yml"
blk=$(MOODLE_ENVS_DIR="$envs" facts)
grep -q '^- Moodle 9\.9: ' <<<"$blk" && ok "mounted stack listed as Moodle env" || nok "Moodle env listed" "9.9 missing"
grep -q '^- Moodle svc: ' <<<"$blk" && nok "non-Moodle stack skipped" "svc listed" || ok "non-Moodle stack skipped"
line=$(grep '^- Moodle envs: ' <<<"$blk")
[ "$line" = '- Moodle envs: `~/moodle-envs/9.7`, `~/moodle-envs/9.8`, `~/moodle-envs/9.9`' ] && ok "Paths line lists only Moodle envs, ', ' separated" || nok "Paths Moodle envs line" "$line"
line=$(grep '^- Moodle 9\.7: ' <<<"$blk")
case "$line" in *'code `/srv/x/moodle`'*) ok "a stopped env shows its mounted code dir";; *) nok "a stopped env shows its mounted code dir" "$line";; esac

# --- 3. T463: pc_unit_loops lists a looping timer unit, not a recovered or never-failed one
fk="$WORK/fake"; mkdir -p "$fk"
cat >"$fk/systemctl" <<'SH'
#!/usr/bin/env bash
case "$*" in
  *list-timers*) echo '[{"activates":"loop.service"}]';;
  *show*) cat "$FAKE_SHOW";;
esac
SH
cat >"$fk/journalctl" <<'SH'
#!/usr/bin/env bash
case "$*" in *"-o json"*) cat "$FAKE_FAILS";; *) echo 'Moodle upgrade pending';; esac
SH
chmod +x "$fk/systemctl" "$fk/journalctl"
T0=1792396000
for i in $(seq 0 11); do printf '{"USER_UNIT":"loop.service","__REALTIME_TIMESTAMP":"%s000000"}\n' $((T0 + i * 60)); done >"$WORK/fails.json"
: >"$WORK/nofails.json"
loops() { # <fails file> <Result> <exit epoch>
  printf 'Result=%s\nExecMainExitTimestamp=@%s\n' "$2" "$3" >"$WORK/show"
  PATH="$fk:$PATH" PC_FIXTURE= FAKE_FAILS="$1" FAKE_SHOW="$WORK/show" bash -c 'source "$1"; pc_unit_loops' _ "$HERE/../pclib.sh"
}
[ "$(PATH="$fk:$PATH" command -v journalctl)" = "$fk/journalctl" ] && ok "selftest: unit-loop probe reads fake journalctl/systemctl" || nok selftest "real journalctl on PATH"
tl=$((T0 + 11 * 60))
out=$(loops "$WORK/fails.json" exit-code "$tl"); rc=$?
[ $rc = 1 ] && [ "$out" = 'loop.service 12 fails/h: Moodle upgrade pending' ] && ok "looping unit listed as FAIL" || nok "looping unit" "rc=$rc $out"
out=$(loops "$WORK/fails.json" success $((tl + 60))); rc=$?
[ $rc = 0 ] && [ -z "$out" ] && ok "recovered unit (success after last fail) not listed" || nok "recovered unit" "rc=$rc $out"
out=$(loops "$WORK/fails.json" success $((tl - 60))); rc=$?
[ $rc = 1 ] && ok "success older than the last fail still listed" || nok "stale success" "rc=$rc $out"
out=$(loops "$WORK/nofails.json" success "$tl"); rc=$?
[ $rc = 0 ] && [ -z "$out" ] && ok "never-failed unit not listed" || nok "never-failed unit" "rc=$rc $out"

# --- 4. no desktop session env (ssh, timer): facts still render ---------------
out=$(env -u XDG_CURRENT_DESKTOP PATH="$WORK/sbin:$PATH" XDG_RUNTIME_DIR="$WORK/run" "$PCS" --facts 2>&1); rc=$?
is "facts without XDG_CURRENT_DESKTOP keeps the body" "$rc|$(grep -c '^## Identity$' <<<"$out")|$(grep -c unbound <<<"$out")" "0|1|0"

exit $bad
