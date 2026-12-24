#!/usr/bin/env bash
# run.sh on throwaway roots with fixture tests: red makes the run red, a hang ends, no child is left, sudo and docker are never real, one full run at a time, unchanged skill tests rest.
set -uo pipefail
RUN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run.sh"
. "$(dirname "$RUN")/lib/assert.sh"
# Hang fixtures sleep on a per-run token, so a concurrent run of this file never counts or kills ours (T944).
hang="sleep 301.$$"
W=$(mktemp -d); trap 'pkill -fx "$hang" 2>/dev/null; rm -rf "$W"' EXIT
export RUN_TESTS_LOCK="$W/suite.lock"; unset FLEET_SUITE_HOLDER
root() { mkdir -p "$W/$1/bin/tests/lib"; cp "$(dirname "$RUN")/lib/sudo-shim" "$W/$1/bin/tests/lib/"; echo "$W/$1"; }
go() { local r=$1; shift; RUN_TESTS_ROOT="$r" RUN_TESTS_SKILLS="$r/skills" bash "$RUN" "$@" 2>&1; }

A=$(root a); T="$A/bin/tests"
echo 'echo fine' >"$T/pass.test.sh"; echo 'echo "FAIL broken thing"; exit 1' >"$T/fail.test.sh"
echo "echo \$(mktemp -d) >$W/tmpdir; trap '' TERM; $hang" >"$T/hang.test.sh"
echo "command -v sudo >$W/sudo.path; sudo -n ufw status; echo \$? >$W/sudo.rc; [ -z \"\${PLANTED_LEAK+x}\" ]" >"$T/sudo.test.sh"
out=$(PLANTED_LEAK=1 RUN_TESTS_TIMEOUT=2 go "$A" --all -j 4); rc=$?
is 'a red file makes the run red' "$rc $(tail -1 <<<"$out" | sed 's/ in .*//')" '1 FAIL 2/4 files'
is 'red files are named, a hang as a timeout' "$(sed -nE 's/^FAIL ([^ ]*test\.sh) [0-9.]+/\1/p' <<<"$out" | LC_ALL=C sort | paste -sd,)" 'bin/tests/fail.test.sh,bin/tests/hang.test.sh timeout'
is 'the output of a red file is shown' "$(grep -c '^  | FAIL broken thing$' <<<"$out")" 1
is 'no hung child survives, its temp dir is gone' "$(pgrep -fx "$hang" | wc -l) $(ls -d "$(cat "$W/tmpdir")" 2>/dev/null | wc -l)" '0 0'
is 'sudo is the stand-in, the caller env stays out' "$(grep -c '/run-tests\..*/sudo/sudo$' "$W/sudo.path") $(cat "$W/sudo.rc")" '1 1'
is 'the last result per file is kept' "$(cut -f1,3 "$A/state/test-timings.tsv" | tr '\t\n' ' ,')" 'bin/tests/fail.test.sh 1,bin/tests/hang.test.sh 124,bin/tests/pass.test.sh 0,bin/tests/sudo.test.sh 0,'
out=$(go "$A" --only '*pass*'); is '--only runs one file' "$? $(tail -1 <<<"$out" | sed 's/ in .*//')" '0 PASS 1/1 files'

out=$(go "$A" --only pass sudo.test.sh -j 2); is '--only takes several names' "$? $(tail -1 <<<"$out" | sed 's/ in .*//')" '0 PASS 2/2 files'
out=$(go "$A" --only pass pas); is '  and a name that is no test is an error, nothing runs' "$? $out" "2 run.sh: no test 'pas'"

exec 7>>"$RUN_TESTS_LOCK"; flock 7
go "$A" --all --no-wait >/dev/null 7>&-; is 'a second full run --no-wait: rc 75' $? 75
go "$A" --only '*pass*' >/dev/null 7>&-; is '--only does not wait for the full run' $? 0
exec 7>&-

O=$(root o); printf '# owner-data: fixture\necho "FAIL index over the cap"; exit 1\n' >"$O/bin/tests/od.test.sh"
echo 'bin/tests/hostx.test.sh  # needs the GPU' >"$O/bin/tests/host-only.txt"; echo 'exit 1' >"$O/bin/tests/hostx.test.sh"
out=$(go "$O" --all --portable); is 'owner data and a host-only file do not make it red' "$? $(grep -cE '^(OWNER bin/tests/od.test.sh: FAIL index|SKIP host-only bin/tests/hostx.test.sh)' <<<"$out")" '0 2'

S=$(root s); mkdir -p "$S/skills/heavy/"{tests,scripts} "$S/skills/other" "$S/skills/held/tests" "$S/bin"
echo "docker ps; echo \$? >>$W/docker.rc # uses skills/other" >"$S/skills/heavy/tests/h.test.sh"; echo '~/agents/bin/tool' >"$S/skills/heavy/scripts/x"
printf 'held\tfixture pause\n' >"$S/bin/tests/paused-skills.txt"; echo "touch $W/held" >"$S/skills/held/tests/x.test.sh"; touch "$S/bin/tool" "$S/skills/other/f"
day() { [ -z "${1:-}" ] || touch "$1"; : >"$W/docker.rc"; go "$S" --all --skills --skip-unchanged >"$W/out"; wc -l <"$W/docker.rc"; }
green() { find "$S/skills" "$S/bin" -exec touch -d '1 hour ago' {} +; mkdir -p "$S/state"; printf 'skills/heavy/tests/h.test.sh\t30\t0\t25.0\t%s\n' "$(date -d '1 minute ago' +%FT%T)" >"$S/state/test-timings.tsv"; }
green; is 'an unchanged heavy green skill test rests' "$(day) $(grep -c '^SKIP unchanged skills/heavy' "$W/out")" '0 1'
for f in skills/heavy/tests/h.test.sh skills/other/f bin/tool; do green; is "  and runs when $f changed" "$(day "$S/$f")" 1; done
is 'docker in a skill test is the stand-in, a paused skill rests' "$(cat "$W/docker.rc") $(ls "$W/held" 2>/dev/null)" '125 '

B=$(root b); mkdir -p "$B/lib"; cp "$(dirname "$RUN")/../../lib/covering.py" "$B/lib/"
echo "touch $W/ran # reads bin/widget" >"$B/bin/tests/uses.test.sh"; touch "$B/bin/widget" "$B/bin/lonely"
git -C "$B" init -q; git -C "$B" add -A; git -C "$B" -c user.name=t -c user.email=t@t commit -qm base; echo x | tee "$B/bin/widget" >"$B/bin/lonely"
out=$(go "$B"); is 'bare: lists the tests of the changed files, runs nothing' "$?|$(head -2 <<<"$out" | paste -sd'|')|$(ls "$W/ran" 2>/dev/null)" '0|bin/widget: bin/tests/uses.test.sh|no test names: bin/lonely|'
exit $bad
