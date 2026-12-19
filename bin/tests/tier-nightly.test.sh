#!/usr/bin/env bash
# tier-nightly on a throwaway Mooblox-shaped repo, stub npm and mci, temp state and logs: rows, red exit, the protected project never run, one pass per mci log; T2353: a red row reruns once (fake PSI file).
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
  "test ") red=${RED_TEST:-0}; [ -n "${RED_TEST_ONCE:-}" ] && first test && red=1
    [ "$red" = 0 ] || echo " FAIL  test/world/a.test.ts > walks the bridge"; seq 20
    [ -n "${STARVE:-}" ] && awk '$1 == "some" || $1 == "full" {split($5, t, "="); $5 = "total=" t[2] + 1000000000} 1' "$TIER_PSI" >"$TIER_PSI.n" && mv "$TIER_PSI.n" "$TIER_PSI"
    exit "$red";;
esac
STUB
sed -i "s|\$T/calls|$T/calls|g" "$T/bin/npm"
printf '#!/bin/sh\necho "mci $*" >> "%s/calls"\nexit "${RED_MCI:-0}"\n' "$T" >"$T/mci"
chmod +x "$T/bin/npm" "$T/mci"
L="$T/state/moodle-harness/logs"
echo "$T/plugins/a" >"$L/local_a/mci-1.log.plugin"; echo "$T/envs/acme/local/v" >"$L/local_v/mci-1.log.plugin"
echo "$T/gone" >"$L/local_a/mci-2.log.plugin"
echo '0.10 0.10 0.10 1/100 1' >"$T/loadavg"
psi0() { printf '%s avg10=0.00 avg60=0.00 avg300=0.00 total=0\n' some full >"$T/psi"; }; psi0
run() { : >"$T/calls"; env PATH="$T/bin:$PATH" HOME="$T/home" XDG_STATE_HOME="$T/state" CI_UNITS= CI_LOADAVG="$T/loadavg" CI_QUIET_EVERY=1 \
  TIER_MOOBLOX="$T/repo" TIER_MCI="$T/mci" TIER_STATE="$T/st" TIER_LOGDIR="$T/log" TIER_PSI="$T/psi" TIER_NEVER="$T/envs/acme" \
  "$@" "$BIN/tier-nightly" >"$T/out" 2>&1; echo $?; }

[ "${T#/tmp/}" != "$T" ] || [ "${T#"${TMPDIR:-/tmp}"}" != "$T" ] && ok 'sandbox: temp repo, state and logs' || { nok sandbox "$T"; exit 1; }
is 'green pass: rc 0' "$(run env)" 0
is 'npm ci, npm test in the archived client, no perf gate' "$(grep -c "in /tmp/.*/client$\|in ${TMPDIR:-/tmp}/.*/client$" "$T/calls") $(grep -c '^npm run test:perf' "$T/calls")" '2 0'
is 'mci full on the logged plugin only' "$(grep '^mci' "$T/calls")" "mci full $T/plugins/a"
is 'protected plugin never run' "$(grep -c "^tier-nightly: never $T/envs/acme/local/v" "$T/out")" 1
is 'summary PASS 0/3 rows red' "$(tail -1 "$T/out")" 'tier-nightly: PASS 0/3 rows red'
is 'output kept in the day log' "$(tail -1 "$T/log/$(date +%F).txt")" 'tier-nightly: PASS 0/3 rows red'
is 'second pass: no mci run since the last pass' "$(run env; grep -c '^mci' "$T/calls"; grep -c 'no mci run since the last pass' "$T/out")" $'0\n0\n1'
is 'T2353: npm test red twice while starved of CPU: rc 0, row skip' "$(run env RED_TEST=1 STARVE=1; grep -c '^mooblox .* npm test *skip ' "$T/out"; grep -c '^tier-nightly: npm test not judged, red again while waiting for CPU [0-9]* % of the rerun$' "$T/out")" $'0\n1\n1'
psi0
selfwait() { awk '$1 == "some" {split($5, t, "="); $5 = "total=" t[2] + 1000000000} 1' "$PSI" >"$PSI.n" && mv "$PSI.n" "$PSI"; return 1; }
is 'F02: red twice, only its own workers waited for CPU (PSI some, not full): verdict 1' "$(eval "$(sed -n '/^cpu_waited()/p; /^confirm() {/,/^}/p' "$BIN/tier-nightly")"; PSI="$T/psi" STALL=10; confirm t selfwait >/dev/null; echo "$verdict")" 1
psi0
is 'T2353: npm test red once, green on the rerun: row 0' "$(run env RED_TEST_ONCE=1; grep -c '^npm test' "$T/calls"; grep -c '^mooblox .* npm test *0 ' "$T/out"; grep -c '^tier-nightly: npm test green on the rerun' "$T/out")" $'0\n2\n1\n1'
is 'T2353: npm test red twice: rc 1, its failing test named' "$(run env RED_TEST=1; grep -c '^mooblox .* npm test *1 ' "$T/out"; grep -c '^ FAIL  test/world/a.test.ts > walks the bridge$' "$T/out")" $'1\n1\n2'
touch "$L/local_a/mci-1.log.plugin"
is 'red mci: rc 1' "$(run env RED_MCI=1)" 1
"$BIN/tier-nightly" --bogus >/dev/null 2>&1; is 'bad argument: rc 2' $? 2
exit $bad
