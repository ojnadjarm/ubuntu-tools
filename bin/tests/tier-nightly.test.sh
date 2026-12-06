#!/usr/bin/env bash
# tier-nightly on a throwaway Mooblox-shaped repo, stub npm and mci, temp state and logs: rows, red exit, the protected project never run, one pass per mci log; T2061: perf gate skipped (not red) when a heavy run is active or overlapped a red gate (fixture cgroup and ledger); T2353: a red row reruns once (fake PSI file).
set -uo pipefail
BIN="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
. "$HOME/agents/bin/tests/lib/assert.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
mkdir -p "$T/repo/client" "$T/bin" "$T/state/moodle-harness/logs/local_a" "$T/state/moodle-harness/logs/local_v" "$T/plugins/a" "$T/envs/acme/local/v"
echo '{}' >"$T/repo/client/package.json"; git -C "$T/repo" init -q && git -C "$T/repo" add -A && git -C "$T/repo" commit -qm base
cat >"$T/bin/npm" <<'STUB'
#!/bin/sh
echo "npm $* in $PWD" >> "$T/calls"
first() { [ "$(grep -c "^npm $1" "$T/calls")" = 1 ]; }
case "$1 $2" in
  "run test:perf") red=${RED_PERF:-0}; [ -n "${RED_PERF_ONCE:-}" ] && first 'run test:perf' && red=1
    [ "$red" = 0 ] || echo "${FAIL_LINE:-FAIL demo low: fps 41 >= 58}"; seq 20
    [ -n "${HEAVY_DURING:-}" ] && echo "{\"ts\":\"$(date -Is)\",\"rc\":0}" >>"$HEAVY_LOG"
    [ -n "${STARVE:-}" ] && echo "some avg10=0.00 avg60=0.00 avg300=0.00 total=$(( $(sed 's/.*total=//' "$TIER_PSI") + 1000000000 ))" >"$TIER_PSI"
    exit "$red";;
  "test ") red=${RED_TEST:-0}; [ -n "${RED_TEST_ONCE:-}" ] && first test && red=1
    [ "$red" = 0 ] || echo " FAIL  test/world/a.test.ts > walks the bridge"; seq 20; exit "$red";;
esac
STUB
sed -i "s|\$T/calls|$T/calls|g" "$T/bin/npm"
printf '#!/bin/sh\necho "mci $*" >> "%s/calls"\nexit "${RED_MCI:-0}"\n' "$T" >"$T/mci"
chmod +x "$T/bin/npm" "$T/mci"
L="$T/state/moodle-harness/logs"
echo "$T/plugins/a" >"$L/local_a/mci-1.log.plugin"; echo "$T/envs/acme/local/v" >"$L/local_v/mci-1.log.plugin"
echo "$T/gone" >"$L/local_a/mci-2.log.plugin"
echo '0.10 0.10 0.10 1/100 1' >"$T/loadavg"; mkdir -p "$T/cg"
psi0() { echo 'some avg10=0.00 avg60=0.00 avg300=0.00 total=0' >"$T/psi"; }; psi0
run() { : >"$T/calls"; env PATH="$T/bin:$PATH" HOME="$T/home" XDG_STATE_HOME="$T/state" CI_UNITS= CI_LOADAVG="$T/loadavg" CI_QUIET_EVERY=1 \
  HEAVY_CGROUP="$T/cg" HEAVY_LOG="$T/heavy.jsonl" HEAVY_EVERY=0.1 TIER_HEAVY_WAIT_S=1 TIER_MOOBLOX="$T/repo" TIER_MCI="$T/mci" TIER_STATE="$T/st" TIER_LOGDIR="$T/log" TIER_PERF_LOCK="$T/perf.lock" TIER_PSI="$T/psi" TIER_NEVER="$T/envs/acme" \
  "$@" "$BIN/tier-nightly" >"$T/out" 2>&1; echo $?; }

[ "${T#/tmp/}" != "$T" ] || [ "${T#"${TMPDIR:-/tmp}"}" != "$T" ] && ok 'sandbox: temp repo, state and logs' || { nok sandbox "$T"; exit 1; }
is 'green pass: rc 0' "$(run env)" 0
is 'npm ci, npm test, perf gate in the archived client' "$(grep -c "in /tmp/.*/client$\|in ${TMPDIR:-/tmp}/.*/client$" "$T/calls") $(grep -c '^npm run test:perf' "$T/calls")" '3 1'
is 'mci full on the logged plugin only' "$(grep '^mci' "$T/calls")" "mci full $T/plugins/a"
is 'protected plugin never run' "$(grep -c "^tier-nightly: never $T/envs/acme/local/v" "$T/out")" 1
is 'summary PASS 0/4 rows red' "$(tail -1 "$T/out")" 'tier-nightly: PASS 0/4 rows red'
is 'output kept in the day log' "$(tail -1 "$T/log/$(date +%F).txt")" 'tier-nightly: PASS 0/4 rows red'
is 'second pass: no mci run since the last pass' "$(run env; grep -c '^mci' "$T/calls"; grep -c 'no mci run since the last pass' "$T/out")" $'0\n0\n1'
touch "$L/local_a/mci-1.log.plugin"
is 'red perf gate: rc 1 and FAIL' "$(run env RED_PERF=1; tail -1 "$T/out")" $'1\ntier-nightly: FAIL 1/4 rows red'
is 'T2353: a red gate reruns only its failed shape and tier' "$(grep '^npm run test:perf' "$T/calls" | sed 's/ in .*//')" $'npm run test:perf --\nnpm run test:perf -- --shapes demo --tiers low'
is 'T2353: red again on the rerun: a real regression' "$(grep -c '^tier-nightly: perf gate red again (CPU wait 0 %): a real regression$' "$T/out")" 1
is 'a red row names the perf gate' "$(grep -c '^mooblox .* perf gate *1 ' "$T/out")" 1
is 'T2061: a red row keeps its FAIL line past the tail (T2353: first run and rerun)' "$(grep -c '^FAIL demo low: fps 41 >= 58' "$T/out")" 2
mkdir "$T/cg/run-p1-i1.scope"
is 'T2061: heavy run active: rc 0, gate not run' "$(run env RED_PERF=1; grep -c '^npm run test:perf' "$T/calls")" $'0\n0'
is 'T2061: heavy run active: perf gate row skip' "$(grep -c '^mooblox .* perf gate *skip ' "$T/out") $(grep -c '^tier-nightly: perf gate not judged, heavy runs: 1 active$' "$T/out")" '1 1'
rmdir "$T/cg/run-p1-i1.scope"
is 'T2061: red gate while a heavy run ended mid-gate: rc 0, row skip' "$(run env RED_PERF=1 HEAVY_DURING=1; grep -c '^mooblox .* perf gate *skip ' "$T/out")" $'0\n1'
is 'T2061: green gate while a heavy run ended mid-gate stays 0' "$(run env HEAVY_DURING=1; grep -c '^mooblox .* perf gate *0 ' "$T/out")" $'0\n1'
: >"$T/heavy.jsonl"
is 'T2353: gate red once, green on the rerun: rc 0, row 0' "$(run env RED_PERF_ONCE=1; grep -c '^mooblox .* perf gate *0 ' "$T/out"; tail -1 "$T/out")" $'0\n1\ntier-nightly: PASS 0/3 rows red'
is 'T2353: the noise is named in the log' "$(grep -c '^tier-nightly: perf gate green on the rerun: machine noise, not a regression$' "$T/out") $(grep -c '^FAIL demo low: fps 41 >= 58' "$T/out")" '1 1'
is 'T2353: red twice while starved of CPU: rc 0, row skip, no heavy line' "$(run env RED_PERF=1 STARVE=1; grep -c '^mooblox .* perf gate *skip ' "$T/out"; grep -c '^tier-nightly: perf gate not judged, red again while waiting for CPU [0-9]* % of the rerun$' "$T/out"; grep -c 'heavy runs' "$T/out")" $'0\n1\n1\n0'
psi0
is 'T2353: a big-course check reruns demo and 20x30 of its tier' "$(run env RED_PERF=1 FAIL_LINE='FAIL 20x30 medium: draws 99 <= 1.5 x demo 45' >/dev/null; grep -o -- '--shapes [^ ]* --tiers [^ ]*' "$T/calls" | tr ', ' '\n\n' | LC_ALL=C sort | paste -sd' ')" '--shapes --tiers 20x30 demo medium'
is 'T2353: npm test red once, green on the rerun: row 0' "$(run env RED_TEST_ONCE=1; grep -c '^npm test' "$T/calls"; grep -c '^mooblox .* npm test *0 ' "$T/out"; grep -c '^tier-nightly: npm test green on the rerun' "$T/out")" $'0\n2\n1\n1'
is 'T2353: npm test red twice: rc 1, its failing test named' "$(run env RED_TEST=1; grep -c '^mooblox .* npm test *1 ' "$T/out"; grep -c '^ FAIL  test/world/a.test.ts > walks the bridge$' "$T/out")" $'1\n1\n2'
touch "$L/local_a/mci-1.log.plugin"
is 'red mci: rc 1' "$(run env RED_MCI=1)" 1
"$BIN/tier-nightly" --bogus >/dev/null 2>&1; is 'bad argument: rc 2' $? 2
exit $bad
