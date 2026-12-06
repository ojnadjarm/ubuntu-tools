#!/usr/bin/env bash
# T2397: the pc doctor rows ttyd, wifi-powersave, pointer, units and roster are FAIL on a broken fixture and OK
# on a good one. A copied doctor on stub systemctl/iw/gsettings; nothing reads or changes a real unit.
set -uo pipefail
BIN="$HOME/agents/bin"
. "$BIN/tests/lib/assert.sh"
like()   { [[ $2 =~ $3 ]] && ok "$1" || nok "$1" "'$2' !~ /$3/"; }
unlike() { [[ $2 =~ $3 ]] && nok "$1" "'$2' =~ /$3/" || ok "$1"; }
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
FB="$W/bin" DS="$W/stubs" FR="$W/run"
mkdir -p "$FB" "$DS" "$FR" "$W/home" "$W/state" "$W/proc" "$W/units" "$W/installed" "$W/KB"
cp /proc/stat "$W/proc/stat"; : >"$FR/bus"; : >"$FR/wayland-0"; : >"$FR/ydotool"
cp "$BIN/pc-doctor" "$FB/doctor"; cp "$BIN/pclib.sh" "$BIN/env.sh" "$FB/"
printf '#!/bin/sh\necho "{}"\n' >"$FB/pc"
printf '#!/bin/sh\necho "0 claims"\n' >"$FB/claims"
printf '#!/bin/sh\necho "1 pc row"\n' >"$FB/agents-log"
# Stubs answer from $S/<knob> files; any verb that changes state is refused and logged.
cat >"$DS/systemctl" <<'EOF'
#!/usr/bin/env bash
case " $* " in *' start '*|*' stop '*|*' restart '*|*' enable '*|*' disable '*|*' mask '*|*' daemon-reload '*|*' reset-failed '*)
  echo "$*" >>"$S/refused"; exit 99;; esac
case " $* " in
  *' show ttyd.service '*) cat "$S/ttyd";;
  *' list-units '*) for u in $(cat "$S/loaded"); do echo "$u loaded active waiting x"; done;;
  *' is-enabled '*) shift 2; for u in "$@"; do grep -qx "$u" "$S/enabled" && echo enabled || echo disabled; done;;
  *' is-active '*) echo active;;
esac
EOF
printf '#!/bin/sh\n[ "$1" = -n ] && shift\ncase "$1" in true|ls) exec "$@";; esac\necho "$*" >>"$S/refused"; exit 99\n' >"$DS/sudo"
cat >"$DS/iw" <<'EOF'
#!/bin/sh
case "$*" in dev) echo 'phy#0'; echo '	Interface wlfix0';; 'dev wlfix0 get power_save') echo "Power save: $(cat "$S/ps")";; esac
EOF
printf '#!/bin/sh\ncat "$S/accel"\n' >"$DS/gsettings"
for t in pactl journalctl busctl docker pgrep; do printf '#!/bin/sh\nexit 0\n' >"$DS/$t"; done
chmod +x "$FB"/* "$DS"/*

S="$W/state"
# good <state dir> — every knob in its healthy state.
good() {
  printf 'UnitFileState=disabled\nActiveState=inactive\n' >"$S/ttyd"
  echo off >"$S/ps"; echo "'flat'" >"$S/accel"
  printf '[Unit]\n' >"$W/units/a.service"; printf '[Timer]\n' >"$W/units/a.timer"
  cp "$W/units/"* "$W/installed/"
  cat >"$W/KB/orchestrator.md" <<'EOF'
## Persistent agents (daily tasks)
| Agent | Unit | Schedule |
|---|---|---|
| one | `agent@one` | daily |
| ci | `ci.timer` (bash) | daily |
| pulse | `pulse.timer` (disabled) (bash) | off |
| web | `web.service` | always on |
| hello | `agent@hello` (disabled) | — |
## Moodle environments
| Env | Path |
| 5.2 | `x.timer` |
EOF
  printf 'agent@one.timer\nci.timer\n' >"$S/enabled"; printf 'agent@one.timer\n' >"$S/loaded"
}
# rows <name> — run the fixture doctor once; prints `<status> <name>` for the five rows.
rows() {
  S="$S" HOME="$W/home" XDG_RUNTIME_DIR="$FR" WAYLAND_DISPLAY=wayland-0 YDOTOOL_SOCKET="$FR/ydotool" HARNESS_CONFIG=/dev/null \
    PC_LEDGER="$W/none.jsonl" PC_PROC="$W/proc" PC_ALERT_SPOOL="$W/spool" PC_ALERT_LOG="$W/alert.log" AGENT_WORK="$W/aw" \
    PC_UNITS_SRC="$W/units" PC_UNITS_DIR="$W/installed" PC_ROSTER="$W/KB/orchestrator.md" PC_NPROC=4 PC_DOCTOR_JOBS=1 \
    PATH="$DS:$PATH" "$FB/doctor" --quick --json 2>/dev/null >"$W/$1.json"
  jq -r '.[]|select(.name|test("^(ttyd|wifi-powersave|pointer|units|roster)$"))|"\(.status) \(.name)"' "$W/$1.json" | sort
}
row() { jq -r --arg n "$2" '.[]|select(.name==$n)|"\(.status) \(.detail)"' "$W/$1.json"; }

good
is 'all five rows OK on the good fixture' "$(rows good | tr '\n' ' ')" \
  'OK pointer OK roster OK ttyd OK units OK wifi-powersave '

printf 'UnitFileState=enabled\nActiveState=active\n' >"$S/ttyd"; rows ttyd-on >/dev/null
like 'ttyd: an enabled system ttyd.service is FAIL' "$(row ttyd-on ttyd)" '^FAIL .*enabled/active'
printf 'UnitFileState=disabled\nActiveState=active\n' >"$S/ttyd"; rows ttyd-run >/dev/null
like 'ttyd: a running one, even disabled, is FAIL' "$(row ttyd-run ttyd)" '^FAIL '
good

echo on >"$S/ps"; rows ps-on >/dev/null
like 'wifi-powersave: power save on is FAIL naming the interface' "$(row ps-on wifi-powersave)" '^FAIL .*wlfix0:on'
good

echo "'default'" >"$S/accel"; rows accel >/dev/null
like "pointer: accel-profile 'default' is FAIL" "$(row accel pointer)" "^FAIL .*'default'"
good

echo changed >>"$W/installed/a.service"; rm "$W/installed/a.timer"; rows units >/dev/null
like 'units: a differing and a missing installed copy are FAIL, both named' "$(row units units)" \
  '^FAIL .*NOT INSTALLED: a.timer — DIFFERS: a.service'
good

printf 'agent@one.timer\nci.timer\npulse.timer\nagent@extra.timer\n' >"$S/enabled"
printf 'agent@one.timer\nagent@extra.timer\n' >"$S/loaded"; rows roster-extra >/dev/null
r=$(row roster-extra roster)
like 'roster: an enabled agent@ timer missing from the roster is FAIL' "$r" 'agent@extra.timer:enabled-not-on-roster'
like 'roster: an enabled timer marked (disabled) is FAIL' "$r" 'pulse.timer:enabled-but-marked-disabled'
printf 'agent@one.timer\n' >"$S/enabled"; rows roster-off >/dev/null
like 'roster: a listed timer that is not enabled is FAIL' "$(row roster-off roster)" '^FAIL .*ci.timer:disabled'
unlike 'roster: a table outside "Persistent agents" is not read' "$(row roster-off roster)" 'x.timer'
good

is 'no stub was asked to change state' "$(cat "$S/refused" 2>/dev/null)" ''
exit $bad
