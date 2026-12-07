#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2034,SC2154,SC1007  # ev evals its single-quoted checks; bad comes from lib/assert.sh
# T2399 maintenance-run --report writes the 5 REPORT.md lines on exit 0, 3 and 4, none on another exit.
# Sandbox only (AGENTS.md §5.6): --dry-run, fake HOME, shutdown/sudo/apt/docker/notify stubbed; the selftest proves it. T2399_MR=<file> tests another copy.
set -uo pipefail
BIN="$HOME/agents/bin"; MR="${T2399_MR:-$BIN/maintenance-run}"
unset HARNESS_ENV_LOADED HARNESS_HOST ${!MAINT_*}
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
. "$BIN/tests/lib/assert.sh"
mkdir -p "$WORK/stub"; CALLS="$WORK/calls.log"; : >"$CALLS"
for n in shutdown sudo notify-owner systemctl docker apt-get dpkg needrestart uv pgrep du sleep chat claims; do
  printf '#!/bin/sh\necho "%s $*" >>"%s"\nexit 0\n' "$n" "$CALLS" >"$WORK/stub/$n"; chmod +x "$WORK/stub/$n"
done
export PATH="$WORK/stub:/usr/local/bin:/usr/bin:/bin"
FH="$WORK/home"; mkdir -p "$FH/agents/bin" "$FH/agents/maintenance/state"
cp "$BIN/fleetlib.sh" "$BIN/env.sh" "$FH/agents/bin/"
printf '#!/bin/sh\necho "pc $*" >>"%s"\necho "OK fixture"\nexit 0\n' "$CALLS" >"$FH/agents/bin/pc"
printf '#!/bin/sh\nexit 0\n' >"$FH/agents/bin/boot-check.sh"; chmod +x "$FH/agents/bin/pc" "$FH/agents/bin/boot-check.sh"
is 'selftest: shutdown is the stub' "$(command -v shutdown)" "$WORK/stub/shutdown"
is 'selftest: sudo is the stub' "$(command -v sudo)" "$WORK/stub/sudo"
is 'selftest: pc under the fake HOME is the stub' "$(PATH="$FH/agents/bin:$PATH" command -v pc)" "$FH/agents/bin/pc"

R="$WORK/REPORT.md"
mr() { # <auto-reboot switch> <flags…>
  local v="$1"; shift; rm -f "$R"
  printf 'HARNESS_HOST=fixture\nMAINT_AUTO_REBOOT=%s\n' "$v" >"$WORK/config.env"
  env HOME="$FH" AGENT_WORK="$FH/agent-work" HARNESS_CONFIG="$WORK/config.env" bash "$MR" --report "$R" --dry-run "$@" >/dev/null 2>&1
}
mr 0 --assume-reboot; is 'refused by the switch: exit 3' "$?" 3
is 'exit 3: 5 report lines' "$(grep -c . "$R" 2>/dev/null)" 5
grep -q '^Reboot required, refused: auto-reboot-disabled-by-owner$' "$R" 2>/dev/null && ok 'exit 3 names the refusal' || nok 'exit 3 names the refusal' "$(cat "$R" 2>&1)"
grep -q 'maintenance-run exit 3: pending upgrades: ' "$R" 2>/dev/null && ok 'exit 3 first line: exit and packages' || nok 'exit 3 first line' "$(head -1 "$R" 2>&1)"
mr 1 --assume-reboot --dry-run-ignore-window; is 'all gates pass: exit 4' "$?" 4
grep -q '^Reboot scheduled in 5 min' "$R" 2>/dev/null && ok 'exit 4 report says the reboot is scheduled' || nok 'exit 4 report' "$(cat "$R" 2>&1)"
if [ -e /var/run/reboot-required ]; then echo "skip exit 0 case: this machine has /var/run/reboot-required"
else
  mr 0; is 'no reboot needed: exit 0' "$?" 0
  is 'exit 0: 5 report lines, reboot no, owner nothing' "$(sed -n '4,5p' "$R" 2>/dev/null | paste -sd'|')" 'Reboot: no.|Needs the owner: nothing.'
fi
rm -f "$R"; env HOME="$FH" bash "$MR" --report "$R" --bogus >/dev/null 2>&1; rc=$?
ev 'a usage error (exit 2) writes no report' '[ "$rc" = 2 ] && [ ! -e "$R" ]'
grep -q '^shutdown' "$CALLS" && nok 'no shutdown ever ran' "$(cat "$CALLS")" || ok 'no shutdown ever ran'
exit $bad
