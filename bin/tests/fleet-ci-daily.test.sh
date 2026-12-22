#!/usr/bin/env bash
# Fixtures for ~/agents/bin/fleet-ci-daily under ci-autofix: green, red then green alone, red (one fix attempt, one push), --recheck,
# on a fake HOME with a two-file fixture suite and stub agent-run, notify-owner and pc (AGENTS.md §5.6), proven by a selftest.
set -uo pipefail
SRC="$HOME/agents/bin"; UNITS="$HOME/agents/units"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
bad=0
ok() { if [ "$2" = "$3" ]; then echo "PASS $1"; else echo "FAIL $1 (want $2, got $3)"; bad=$((bad+1)); fi; }
has() { case "$2" in *"$1"*) echo yes;; *) echo no;; esac; }

H="$WORK/home"; B="$H/agents/bin"; mkdir -p "$B/tests" "$H/agents/ci-fix" "$WORK/path"
cp "$SRC/fleet-ci-daily" "$SRC/ci-autofix" "$SRC/auditlib.py" "$B/"
cp "$SRC/tests/run.sh" "$B/tests/"
cp "$SRC/../ci-fix/BRIEF.template.md" "$H/agents/ci-fix/"
unset CI_AUTOFIX_RERUN
export RUN_TESTS_LOCK="$WORK/suite.lock"
for s in agent-run notify-owner pc; do
  printf '#!/bin/sh\n# STUB\nprintf "%%s\\n" "$*" >>"%s/%s.calls"\n' "$WORK" "$s" >"$B/$s"
  cp "$B/$s" "$WORK/path/$s"
done
printf 'case "$*" in "${PC_FAIL:-@none@}"*) exit 5;; esac\n' >>"$B/pc"
printf "exit 0\n" >>"$B/agent-run"
# Fixture suite: a.test.sh always green; b.test.sh red for its first FAILS runs.
# run.sh starts each file from a clean env: the fixtures carry $WORK and read FAILS and OD from files run() writes.
printf '#!/bin/sh\necho x >>"%s/a.runs"; echo a fine\n' "$WORK" >"$B/tests/a.test.sh"
cat >"$B/tests/b.test.sh" <<EOF
#!/bin/sh
n=\$(cat "$WORK/b.count" 2>/dev/null || echo 0); n=\$((n + 1)); echo \$n >"$WORK/b.count"
[ "\$n" -le "\$(cat "$WORK/fails")" ] && { echo "FAIL b run \$n"; exit 1; }
echo "b fine"
EOF
chmod +x "$B/"* "$B/tests/"* "$WORK/path/"*

LOG="$H/agents/log/fleet-ci/$(date +%F).txt"; FIRST="${LOG%.txt}.first.txt"; NOTE="$H/agents/state/ci-fix/$(date +%F).md"
calls() { grep -c . "$WORK/$1.calls" 2>/dev/null || echo 0; }
run() {
  rm -rf "$WORK"/*.calls "$WORK/b.count" "$WORK/a.runs" "$H/agents/state/ci-fix"
  echo "${FAILS:-0}" >"$WORK/fails"; echo "${OD:-6473}" >"$WORK/od"
  HOME="$H" PATH="$WORK/path:$PATH" bash "$B/ci-autofix" --repo "$H/agents" --log "$LOG" "fleet nightly" -- "$B/fleet-ci-daily"
}

# Selftest: every launcher and pusher is a stub, the runner reaches verbs only under $HOME/agents/bin, and run.sh sees only the fixture suite.
for s in agent-run notify-owner pc; do
  grep -q '^# STUB' "$B/$s" && grep -q '^# STUB' "$(PATH="$WORK/path:$PATH"; command -v "$s")"; ok "selftest: $s is a stub" 0 $?
done
grep -Eq '(^|[;&|(] *)(agent-run|notify-owner|pc|run\.sh) ' "$B/fleet-ci-daily"; ok "selftest: no verb called off \$B" 1 $?
ok "selftest: fixture suite is 2 files" 2 "$(ls "$B/tests"/*.test.sh | wc -l)"
[ "$bad" -eq 0 ] || { echo "selftest failed: nothing runs"; exit 1; }

FAILS=0 run; ok "green: rc 0" 0 $?
ok "green: summary in the dated log" yes "$(has 'PASS 2/2 files' "$(cat "$LOG")")"
ok "green: no fix attempt" 0 "$(calls agent-run)"
ok "green: no push" 0 "$(calls notify-owner)"
ok "green: no re-run" no "$(has 're-run |' "$(cat "$LOG")")"

FAILS=1 run; ok "noise: rc 0" 0 $?
ok "noise: b ran twice" 2 "$(cat "$WORK/b.count")"
ok "noise: listed as green alone" yes "$(has 'green alone: bin/tests/b.test.sh' "$(cat "$LOG")")"
ok "noise: no red line" no "$(has '✖ fleet ci red' "$(cat "$LOG")")"
ok "noise: summary after the re-run is the doctor's PASS" "PASS 2/2 files after running 1+0 again alone" "$(grep -E '^(PASS|FAIL) [0-9]+/[0-9]+ files' "$LOG" | tail -1)"
ok "noise: no fix attempt, no push" "0 0" "$(calls agent-run) $(calls notify-owner)"

FAILS=4 run; ok "red: rc 1" 1 $?
ok "red: one fix attempt" 1 "$(calls agent-run)"
ok "red: b ran 3 times (first pass, its serial re-run, the scoped re-run)" 3 "$(cat "$WORK/b.count")"
ok "after the fix: a did not run again" 1 "$(grep -c . "$WORK/a.runs")"
ok "after the fix: the log names the red files and the first pass" yes "$(has "again: bin/tests/b.test.sh (first pass: ~/agents/log/fleet-ci/$(date +%F).first.txt)" "$(cat "$LOG")")"
ok "after the fix: PASS/FAIL over the red files" "FAIL 0/1 files run again" "$(grep -E '^(PASS|FAIL) [0-9]+/[0-9]+ files' "$LOG" | tail -1)"
ok "red: one push" 1 "$(calls notify-owner)"
push="$(cat "$WORK/notify-owner.calls")"
ok "red: push is high" yes "$(has '-p high -t fleet nightly' "$push")"
ok "red: cause names the failing file" yes "$(has '✖ fleet ci red: bin/tests/b.test.sh' "$push")"
ok "red: first pass summary kept in <date>.first.txt" yes "$(has 'FAIL 1/2 files' "$(cat "$FIRST")")"
ok "red: red line is the log's last" "✖ fleet ci red: bin/tests/b.test.sh" "$(tail -1 "$LOG")"
ok "red: fixer brief names ~/agents" yes "$(has 'Find the cause in ~/agents' "$(cat "$H/agents/ci-fix/BRIEF.md")")"

FAILS=2 run; ok "fixed: rc 0" 0 $?
ok "fixed: one fix attempt, no push" "1 0" "$(calls agent-run) $(calls notify-owner)"
ok "fixed: green resolves the need" yes "$(has 'need resolve fleet nightly ci failed' "$(cat "$WORK/pc.calls" 2>/dev/null)")"

exec 9>"$H/agents/state/fleet-ci.lock"; flock -n 9
HOME="$H" bash "$B/fleet-ci-daily" 2>/dev/null; ok "second run while locked: rc 75" 75 $?
exec 9>&-
HOME="$H" bash "$B/fleet-ci-daily" --nope 2>/dev/null; ok "unknown argument: rc 2" 2 $?

ok "timer at 02:10" yes "$(has 'OnCalendar=*-*-* 02:10' "$(cat "$UNITS/fleet-ci-daily.timer")")"
ok "service wraps the runner in ci-autofix" yes "$(has 'ci-autofix --repo %h/agents --log %h/agents/log/fleet-ci/$$(date +%%F).txt "fleet nightly" -- %h/agents/bin/fleet-ci-daily' "$(cat "$UNITS/fleet-ci-daily.service")")"

D="$WORK/doctor"; mkdir -p "$D"; cp "$LOG" "$D/2026-10-18.txt"
row() { PC_FLEET_CI_DIR="$D" "$SRC/pc" doctor --quick --json 2>/dev/null | jq -r '.[] | select(.name == "fleet-ci") | .status + " " + .detail'; }
ok "doctor: last green run (after a fix) is OK" yes "$(has 'OK 2026-10-18.txt: PASS 1/1 files run again' "$(row)")"
printf 'FAIL 1/2 files in 3 s\n' >"$D/2026-10-19.txt"
ok "doctor: newest red run is a WARN" yes "$(has 'WARN 2026-10-19.txt: FAIL 1/2 files' "$(row)")"

# Skip-unchanged (T717): Mon–Sat a heavy green skill test nothing touched is skipped; Sunday and FLEET_CI_FULL=1 run it.
S="$H/agents/skills/heavy/tests"; mkdir -p "$S"; printf 'touch "%s/heavy.ran"\n' "$WORK" >"$S/h.test.sh"
day() {
  find "$H/agents/skills" -exec touch -h -d '1 hour ago' {} +; rm -f "$WORK/heavy.ran"
  mkdir -p "$H/agents/state"; printf 'skills/heavy/tests/h.test.sh\t30.0\t0\t25.0\t%s\n' "$(date +%FT%T)" >"$H/agents/state/test-timings.tsv"
  HOME="$H" "$@" bash "$B/fleet-ci-daily" >/dev/null 2>&1
  test -e "$WORK/heavy.ran" && echo ran || echo skipped
}
ok "skip-unchanged: Wednesday skips the untouched heavy skill test" skipped "$(day env FLEET_CI_DOW=3)"
ok "skip-unchanged: the log says so" yes "$(has 'SKIP unchanged skills/heavy/tests/h.test.sh (green' "$(cat "$LOG")")"
ok "skip-unchanged: summary counts the skip" yes "$(has 'skipped 1, saved ~25.0 CPU s' "$(cat "$LOG")")"
ok "skip-unchanged: Sunday runs everything" ran "$(day env FLEET_CI_DOW=7)"
ok "skip-unchanged: FLEET_CI_FULL=1 runs everything" ran "$(day env FLEET_CI_DOW=3 FLEET_CI_FULL=1)"

# Recheck (T853): the newest log's red files re-run alone; all green → reset-failed + need resolve via pc (stub); any red → nothing cleared.
grep -v 'is-active' "$B/fleet-ci-daily" | grep -q 'systemctl'; ok "selftest: recheck reaches systemd only through pc" 1 $?
L="${LOG%/*}"; recheck() { rm -f "$WORK/pc.calls" "$WORK/b.count"; echo "${FAILS:-0}" >"$WORK/fails"; HOME="$H" bash "$B/fleet-ci-daily" --recheck; }
rm -f "$L"/*.txt; printf 'FAIL 1/2 files\n✖ fleet ci red: bin/tests/a.test.sh\n' >"$L/2026-10-18.txt"
printf 'FAIL 0/2 files\n✖ fleet ci red: bin/tests/a.test.sh bin/tests/b.test.sh\n' >"$L/2026-10-19.txt"; : >"$L/2026-10-19.first.txt"
out="$(FAILS=0 recheck)"; ok "recheck green: rc 0" 0 $?
ok "recheck green: newest log gets the line" yes "$(has '2/2 green (bin/tests/a.test.sh bin/tests/b.test.sh)' "$(tail -1 "$L/2026-10-19.txt")")"
ok "recheck green: unit reset" yes "$(has 'units reset-failed fleet-ci-daily.service --user --apply' "$(cat "$WORK/pc.calls")")"
ok "recheck green: need resolved" yes "$(has 'need resolve fleet nightly --fixed recheck green: bin/tests/a.test.sh bin/tests/b.test.sh --apply' "$(cat "$WORK/pc.calls")")"
out="$(FAILS=0 PC_FAIL='need resolve' recheck)"; ok "recheck green, resolve fails: rc 3" 3 $?
ok "recheck green, resolve fails: the log says so" yes "$(has 'fleet-ci-daily: need resolve failed rc 5' "$(tail -1 "$L/2026-10-19.txt")")"
out="$(FAILS=0 PC_FAIL='units reset-failed' recheck)"; ok "recheck green, reset-failed fails: rc 3" 3 $?
ok "recheck green, reset-failed fails: the log says so" yes "$(has 'fleet-ci-daily: reset-failed failed rc 5' "$(tail -1 "$L/2026-10-19.txt")")"
ok "recheck green, reset-failed fails: need left open" no "$(has 'need resolve' "$(cat "$WORK/pc.calls")")"
printf '✖ fleet ci red: bin/tests/b.test.sh\n' >"$LOG"
out="$(FAILS=5 recheck)"; ok "recheck red: rc 1" 1 $?
ok "recheck red: today's log first, b alone" "yes 1" "$(has 'recheck ' "$(tail -1 "$LOG")") $(cat "$WORK/b.count")"
ok "recheck red: the line counts it" yes "$(has '0/1 green (bin/tests/b.test.sh)' "$(tail -1 "$LOG")")"
ok "recheck red: nothing cleared" 0 "$(calls pc)"
printf 'PASS 2/2 files\n' >"$LOG"
out="$(recheck)"; rc=$?; ok "recheck green log: nothing red, rc 0" "yes 0" "$(has 'recheck: nothing red' "$out") $rc"
# TSP-058: OWNER lines (run.sh, `# owner-data` tests) keep the night green; one high push per new message, none for a repeat.
printf '#!/bin/sh\n# owner-data: fixture\necho "FAIL index over the cap: chars $(cat "%s/od") > 6000"; exit 1\n' "$WORK" >"$B/tests/od.test.sh"
rm -rf "$H/agents/state/fleet-ci"; FAILS=0 run; ok "owner-data: the night is green" 0 $?
ok "owner-data: OWNER line in the log, no fix attempt" "1 0" "$(grep -c '^OWNER bin/tests/od.test.sh: ' "$LOG") $(calls agent-run)"
ok "owner-data: one high push naming the file" "1 yes" "$(calls notify-owner) $(has '-p high -t fleet owner-data OWNER bin/tests/od.test.sh: FAIL index over the cap' "$(cat "$WORK/notify-owner.calls")")"
FAILS=0 run; ok "owner-data: the same message the next night is no push" "0 0" "$? $(calls notify-owner)"
OD=6500 FAILS=0 run; ok "owner-data: a changed message is one push" "0 1" "$? $(calls notify-owner)"
rm -f "$B/tests/od.test.sh"

rm -f "$L"/*.txt; out="$(recheck)"; ok "recheck no log: rc 0" 0 $?
ok "recheck no log: nothing red, nothing cleared" "yes 0" "$(has 'recheck: nothing red' "$out") $(calls pc)"

echo "fleet-ci-daily.test: $bad failed"
[ "$bad" -eq 0 ]
