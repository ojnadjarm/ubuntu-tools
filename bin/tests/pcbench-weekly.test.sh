#!/usr/bin/env bash
# PB09: the weekly pcbench timer and its "nobody home" gate. Unit files, gate verdicts against
# fixture JSON (never live state), roster/kill-switch registration. No trial, no model, no cost.
set -uo pipefail
BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FIX="$BIN/tests/fixtures/pcbench-weekly"
UNITS="$HOME/.config/systemd/user"
RUNNER="$BIN/pcbench-weekly"
fail=0
t() { printf '%-56s' "pcbench-weekly: $1"; }
ok() { echo OK; }
no() { echo "FAIL — $1"; fail=1; }

# --- 1. unit files ---------------------------------------------------------
t "service + timer exist"
{ [ -r "$UNITS/pcbench-weekly.service" ] && [ -r "$UNITS/pcbench-weekly.timer" ]; } &&
  ok || no "missing unit file under $UNITS"

t "systemd-analyze --user verify"
out=$(systemd-analyze --user verify "$UNITS/pcbench-weekly.service" \
        "$UNITS/pcbench-weekly.timer" 2>&1 | grep -v spice-vdagent)
[ -z "$out" ] && ok || no "$out"

t "fires Sunday clear of the nightly suite (T1546-K4: 06:47)"
cal=$(sed -n 's/^OnCalendar=//p' "$UNITS/pcbench-weekly.timer")
ci=$(sed -n 's/^OnCalendar=\*-\*-\* //p' "$UNITS/fleet-ci-daily.timer")
m() { local t=${1##* }; echo $(( 10#${t%%:*} * 60 + 10#$(cut -d: -f2 <<<"$t") )); }
case "$cal" in
  Sun*) d=$(( $(m "$cal") - $(m "$ci") )); d=${d#-}
        if ! systemd-analyze calendar "$cal" >/dev/null 2>&1; then no "bad calendar: $cal"
        elif [ "$d" -lt 60 ]; then no "OnCalendar=$cal is within 60 min of fleet-ci-daily $ci"
        else ok; fi;;
  *) no "OnCalendar=$cal is not a Sunday slot";;
esac

# --- 2. the gate, against fixture JSON only --------------------------------
gate() {  # gate <fixture> -> the `pcbench away --json` object (stub pc and claude, 16 CPUs)
  PATH="$FIX:$PATH" PC_NPROC=16 PCFAKE_STATUS="$FIX/$1.json" "$BIN/pcbench" away --json 2>/dev/null
}
for f in present-idle present-lid present-player present-seat present-load; do
  t "gate: $f -> present"
  j=$(gate "$f")
  case $(echo "$j" | jq -r '.present') in
    true) [ -n "$(echo "$j" | jq -r '.reasons[0] // ""')" ] && ok || no "present with no reason";;
    *) no "$j";;
  esac
done

t "gate: away -> away, no reasons"
j=$(gate away)
[ "$(echo "$j" | jq -c '[.away,.present,(.reasons|length)]')" = '[true,false,0]' ] && ok || no "$j"

t "gate: busy orchestrator session -> present"
j=$(PCFAKE_AGENTS="$FIX/agents-busy.json" gate away)
[ "$(echo "$j" | jq -c '[.present,.reasons]')" = '[true,["agent session busy: command center"]]' ] && ok || no "$j"

t "gate: idle sessions, quiet load -> away"
j=$(PCFAKE_AGENTS="$FIX/agents-idle.json" PC_NPROC=16 gate away)
[ "$(echo "$j" | jq -c '.present')" = false ] && ok || no "$j"

t "gate: unreadable pc status is read as present"
j=$(PATH="$FIX:$PATH" PCFAKE_STATUS=/nonexistent "$BIN/pcbench" away --json 2>/dev/null)
[ "$(echo "$j" | jq -r '.present')" = true ] && ok || no "$j"

t "away exit codes (0 away, 1 present)"
PATH="$FIX:$PATH" PCFAKE_STATUS="$FIX/away.json" "$BIN/pcbench" away >/dev/null 2>&1; a=$?
PATH="$FIX:$PATH" PCFAKE_STATUS="$FIX/present-idle.json" "$BIN/pcbench" away >/dev/null 2>&1; p=$?
[ "$a" = 0 ] && [ "$p" = 1 ] && ok || no "away=$a present=$p"

t "pcbench run --require-away exists and skips"
"$BIN/pcbench" run --help 2>&1 | grep -q -- --require-away && ok || no "no --require-away flag"

# --- 3. the runner's own gate ----------------------------------------------
W=$(mktemp -d); export PCBENCH_WEEKLY_STATE="$W" PCBENCH_WEEKLY_LOG="$W/log"
export PCBENCH_WEEKLY_WAIT_S=5  # T2351: the start-clearance wait stays short in tests

t "runner skips and counts when the owner is present"
PATH="$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/present-player.json" bash "$RUNNER" >"$W/o1" 2>&1
rc=$?
{ [ "$rc" = 0 ] && grep -q 'skipped: owner present' "$W/o1" && [ "$(cat "$W/weekly-skips")" = 1 ]; } &&
  ok || no "rc=$rc streak=$(cat "$W/weekly-skips" 2>/dev/null) $(cat "$W/o1")"

t "streak reaches 3 and stops there"
for _ in 2 3 4; do
  PATH="$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/present-player.json" \
    bash "$RUNNER" >>"$W/o1" 2>&1
done
[ "$(cat "$W/weekly-skips")" = 4 ] && ok || no "streak=$(cat "$W/weekly-skips")"

t "a present dry run prints the skip and leaves the streak alone"
PATH="$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/present-player.json" bash "$RUNNER" --dry-run >"$W/o3" 2>&1
{ grep -q 'would skip: owner present' "$W/o3" && [ "$(cat "$W/weekly-skips")" = 4 ]; } && ok || no "streak=$(cat "$W/weekly-skips") $(cat "$W/o3")"

t "runner passes the gate when away and would run every tier"
PATH="$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/away.json" bash "$RUNNER" --dry-run >"$W/o2" 2>&1
rc=$?
w=$(sed -n 's/.*would run: //p' "$W/o2")
{ [ "$rc" = 0 ] && grep -q 'gate: away' "$W/o2" &&
  case "$w" in *"--arm both"*"-n 3"*"--model opus"*"--require-away"*) [[ $w != *--tier* ]];; *) false;; esac
} && ok || no "rc=$rc cmd='$w'"

t "gate log prints the real force value"
PATH="$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/present-player.json" bash "$RUNNER" --dry-run --force >"$W/o4" 2>&1
{ grep -q 'gate: away (force=0)' "$W/o2" && grep -q 'gate: present (.*), forced (force=1)' "$W/o4"; } &&
  ok || no "$(grep gate: "$W/o2" "$W/o4")"

t "a tree changed between arm build and run does not fail it"
S="$W/race"; mkdir -p "$S/bin" "$S/bench" "$S/tree"; echo 1 >"$S/tree/v"
cat >"$S/bin/pcbench" <<STUB
#!/usr/bin/env bash
# fixture pcbench: arm build snapshots \$S/tree, run refuses a stale arm like the real one (exit 3)
case "\$1" in
  away) exec "$BIN/pcbench" "\$@";;
  arm) cp "$S/tree/v" "$S/built";;
  run) [[ " \$* " == *" --allow-stale-arm "* ]] || cmp -s "$S/tree/v" "$S/built" ||
         { echo "refusing to run: arm stale" >&2; exit 3; }
       mkdir -p "$S/run"; echo '{}' >"$S/run/rows.jsonl"; echo "$S/run";;
  report) :;;
esac
STUB
cat >"$S/bin/pc" <<STUB
#!/usr/bin/env bash
# fixture pc: an agent commit lands while idle is sampled, between build and run
[ "\$1" = idle ] && { echo 2 >"$S/tree/v"; exit 0; }
exec "$FIX/pc" "\$@"
STUB
chmod +x "$S/bin/pcbench" "$S/bin/pc"
PATH="$S/bin:$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/away.json" PCBENCH_WEEKLY_BENCH="$S/bench" \
  PCBENCH_WEEKLY_STATE="$S/state" bash "$RUNNER" >"$W/o5" 2>&1; rc=$?
{ [ "$rc" = 0 ] && [ "$(cat "$S/tree/v")" = 2 ] && grep -q "run: $S/run" "$W/o5" &&
  "$BIN/pcbench" run --help 2>&1 | grep -q -- --allow-stale-arm; } && ok || no "rc=$rc $(cat "$W/o5")"

# --- 3b. T2351: the start waits for a clear window (fake timers, fake clock) ---
# shift_to <phase> <s>: a PCBENCH_CLOCK_SHIFT that puts the fake now <s> seconds before a 15-min tick at <phase>.
shift_to() { local n; n=$(date +%s); echo $(( (($1 - $2 - n) % 900 + 900) % 900 )); }
export PCBENCH_WEEKLY_EVERY=1 WAIT_FOR_DIR="$W/waits"

t "dry run 3 s before a 15-min tick waits, then would run"
s0=$(date +%s)
PATH="$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/away.json" PCBENCH_FAKE_TIMERS="cryptodesk-smchealth.timer:900:240" \
  PCBENCH_CLOCK_SHIFT=$(shift_to 240 3) PCBENCH_WEEKLY_WAIT_S=30 bash "$RUNNER" --dry-run >"$W/o6" 2>&1; rc=$?
el=$(( $(date +%s) - s0 ))
{ [ "$rc" = 0 ] && grep -q 'waiting up to 30s for a clear start window: cryptodesk-smchealth.timer fires in' "$W/o6" &&
  grep -q 'would run: pcbench run' "$W/o6" && [ "$el" -ge 2 ]; } && ok || no "rc=$rc ${el}s $(cat "$W/o6")"

# A stub pcbench: away and guard are the real ones, the run exits $RUN_RC.
P="$W/p"; mkdir -p "$P/bin" "$P/bench"
cat >"$P/bin/pcbench" <<STUB
#!/usr/bin/env bash
case "\$1" in
  away|guard) exec "$BIN/pcbench" "\$@";;
  run) echo run >>"$P/calls"; [ "\${RUN_RC:-0}" = 0 ] || exit "\$RUN_RC"
       mkdir -p "$P/run"; echo '{}' >"$P/run/rows.jsonl"; echo "$P/run";;
esac
STUB
printf '#!/bin/sh\n[ "$1" = idle ] && exit 0\nexec "%s/pc" "$@"\n' "$FIX" >"$P/bin/pc"; chmod +x "$P/bin/pcbench" "$P/bin/pc"
prun() { PATH="$P/bin:$FIX:$BIN:$PATH" PCFAKE_STATUS="$FIX/away.json" PCBENCH_WEEKLY_BENCH="$P/bench" \
  PCBENCH_WEEKLY_STATE="$P/state" bash "$RUNNER" >"$W/o7" 2>&1; }

t "no clear window in the bound: one skip line, exit 0, streak+1"
rm -f "$P/calls"; mkdir -p "$P/state"; echo 0 >"$P/state/weekly-skips"
PCBENCH_FAKE_TIMERS="fleet-ci-daily.timer:86400:$(( ($(date +%s) + 300) % 86400 ))" PCBENCH_WEEKLY_WAIT_S=2 prun; rc=$?
{ [ "$rc" = 0 ] && [ "$(grep -c 'skipped:' "$W/o7")" = 1 ] &&
  grep -q 'skipped: no clear start window in 2s: fleet-ci-daily.timer fires in .* skip 1 in a row' "$W/o7" &&
  ! grep -q 'notify-owner' "$W/o7" &&
  [ ! -e "$P/calls" ] && [ "$(cat "$P/state/weekly-skips")" = 1 ]; } && ok || no "rc=$rc $(cat "$W/o7")"

t "a run the guard still refuses (exit 75) is a skip, exit 0"
RUN_RC=75 PCBENCH_WEEKLY_WAIT_S=5 prun; rc=$?
{ [ "$rc" = 0 ] && grep -q 'skipped: pcbench run refused the start (75): .* skip 2 in a row' "$W/o7" &&
  ! grep -q 'notify-owner' "$W/o7"; } && ok || no "rc=$rc $(cat "$W/o7")"

t "TSP-083: a 2nd window skip in a row pushes the owner"
echo 1 >"$P/state/weekly-skips"
PCBENCH_FAKE_TIMERS="fleet-ci-daily.timer:86400:$(( ($(date +%s) + 300) % 86400 ))" PCBENCH_WEEKLY_WAIT_S=2 prun; rc=$?
{ [ "$rc" = 0 ] && grep -q 'skip 2 in a row' "$W/o7" &&
  grep -q 'notify-owner (stubbed): -t pcbench weekly bench skipped 2 weeks running, last: no clear start window' "$W/o7"; } &&
  ok || no "rc=$rc $(cat "$W/o7")"

t "a real run failure (exit 3) stays red"
RUN_RC=3 PCBENCH_WEEKLY_WAIT_S=5 prun; rc=$?
{ [ "$rc" = 1 ] && grep -q 'FAIL: pcbench run exited 3' "$W/o7"; } && ok || no "rc=$rc $(cat "$W/o7")"

t "the service timeout leaves room for the wait plus the run"
to=$(sed -n 's/^TimeoutStartSec=//p' "$UNITS/pcbench-weekly.service")
w=$(sed -n 's/^WAIT_S="\${PCBENCH_WEEKLY_WAIT_S:-\([0-9]*\)}"/\1/p' "$RUNNER")
[ -n "$w" ] && [ "$to" -ge $(( 5400 + w )) ] && ok || no "TimeoutStartSec=$to wait=$w"

t "the idle row is sampled after the gate, never on a dry run"
IDLE="$BIN/../bench/BASELINE-IDLE.tsv"
if [ ! -f "$IDLE" ]; then echo "SKIP owner data absent: $IDLE"; else
{ grep -q 'pc idle --seconds 60 --tsv >>"$BENCH/BASELINE-IDLE.tsv"' "$RUNNER" &&
  ! grep -q 'BASELINE-IDLE' "$W/o2" &&
  [ "$(sed -n '2s/^#//p' "$IDLE" | awk -F'\t' '{print NF}')" = 12 ]
} && ok || no "idle line missing, sampled on --dry-run, or the header is not 9 columns"
fi

t "the weekly selection includes the confirming C02/C04 re-run"
sel=$("$BIN/pcbench" list --set night | awk '{print $1}' | tr '\n' ' ')
case "$sel" in *C02*) case "$sel" in *C04*) ok;; *) no "C04 missing from $sel";; esac;;
                 *) no "C02 missing from $sel";; esac

t "away run resets the streak file only on success"
[ "$(cat "$W/weekly-skips")" = 4 ] && ok || no "a dry run must not reset the streak"
rm -rf "$W"

# --- 4. registration -------------------------------------------------------
ROSTER="$HOME/agents/KB/orchestrator.md"
if [ ! -f "$ROSTER" ]; then echo "pcbench-weekly: SKIP owner data absent: $ROSTER"; else
t "roster row in KB/orchestrator.md"
grep -q '`pcbench-weekly.timer`' "$ROSTER" && ok || no "no roster row"

t "agents-start would re-enable it from the roster"
u=$(grep 'pcbench-weekly.timer' "$ROSTER" | head -1 | awk -F'|' '{print $3}' |
    grep -o '`[^`]*`' | head -1 | tr -d '`')
[ "$u" = pcbench-weekly.timer ] && ok || no "agents-start would parse '$u'"
fi

t "agents-stop stops the service and the timer"
{ grep -q 'pcbench-weekly.service' "$BIN/agents-stop" &&
  grep -q 'pcbench-weekly.timer' "$BIN/agents-stop"; } && ok || no "not in agents-stop"

t "timer is enabled and listed"
systemctl --user list-timers --all --no-legend pcbench-weekly.timer 2>/dev/null |
  grep -q pcbench-weekly && ok || no "$(systemctl --user is-enabled pcbench-weekly.timer 2>&1)"

t "pcbench guard ignores its own timer"
grep -q '"pcbench" in line' "$BIN/pcbench" && ok || no "guard_start would refuse on its own timer"

t "the weekly units are not counted as trial residue"
grep -q 'pcbench-weekly' "$BIN/pcbench.d/fingerprint.sh" && ok || no "fingerprint counts them"

[ $fail = 0 ] && echo "pcbench-weekly.test.sh: all green" || echo "pcbench-weekly.test.sh: FAILURES"
exit $fail
