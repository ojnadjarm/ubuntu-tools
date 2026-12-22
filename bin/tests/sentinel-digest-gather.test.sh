#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2034,SC2154,SC1007  # ev evals its single-quoted checks; bad comes from lib/assert.sh
# T2399 sentinel-digest-gather: the daily digest with no model: 6 REPORT lines, one history line a day, one push <= 200 chars;
# a source that fails exits 1 with no push. Sandbox only (AGENTS.md §5.6): HARNESS_HOME is a temp tree, pc, agents-log
# and notify-owner are stubs first on PATH; the selftest proves it. T2399_GATHER=<file> tests another copy.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; G="${T2399_GATHER:-$HERE/../sentinel-digest-gather}"
. "$HERE/lib/assert.sh"
SB="$(mktemp -d)"; trap 'rm -rf "$SB"' EXIT
A="$SB/agents"; ST="$SB/stubs"; mkdir -p "$A/sentinel/state" "$A/sentinel-digest/state" "$A/demo/logs" "$A/other/logs" "$ST"
now=$(date +%Y-%m-%dT%H:%M:%S%:z); old=$(date -d '3 days ago' +%Y-%m-%dT%H:%M:%S%:z); y=$(date -d yesterday +%F)
printf '%s runaway killed pid 1 (rule1: x): sh\n%s runaway removed /tmp/x (rule5)\n%s runaway removed /tmp/y (rule5)\n%s runaway killed pid 2 (rule1)\n%s FAIL: network.internet\tunreachable;\n%s cleared on re-check\n' \
  "$now" "$now" "$now" "$old" "$now" "$now" >"$A/sentinel/state/sentinel.log"
hdr=$(printf 'start\tend\texit\tseconds\tcost_usd\tlog')
printf '%s\n%s\t%s\t0\t1\t\tl\n%s\t%s\t0\t1\t\tl\n%s\t%s\t1\t1\t\tl\n' "$hdr" "$now" "$now" "$now" "$now" "$old" "$old" >"$A/demo/logs/index.tsv"
printf '%s\n%s\t%s\t2\t1\t\tl\n' "$hdr" "$now" "$now" >"$A/other/logs/index.tsv"
printf '%s\t48\t60\t0\t10\tPASSED\t7\t72\n' "$y" >"$A/sentinel-digest/state/history.tsv"
cat >"$ST/pc" <<EOS
#!/usr/bin/env bash
case "\$1 \$2" in
  "status --brief") echo "AC 59% lid=closed disk=49% smart=PASSED wear=7% bhealth=72% FAIL=none" ;;
  "doctor --quick") [ -e "$SB/doctor-empty" ] && exit 3
    [ -e "$SB/doctor-broken" ] && { echo oops; exit 1; }
    echo '[{"status":"OK","name":"env","detail":"fine"},{"status":"FAIL","name":"roster","detail":"MISMATCH fixture"}]' ;;
esac
EOS
cat >"$ST/agents-log" <<'EOS'
#!/usr/bin/env bash
printf 'session    turns  mean ctx    median       max  cacheR M   out k\naaaaaaaa 10 1 1 1 5.0 1\nbbbbbbbb 10 1 1 1 9.5 1\ncccccccc 10 1 1 1 0.5 1\ndddddddd 10 1 1 1 7.0 1\nTOTAL 40 1,000 22.0 4.0\n'
EOS
printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"%s/push.log"\n' "$SB" >"$ST/notify-owner"
chmod +x "$ST"/*
for n in pc agents-log notify-owner; do is "selftest: $n is the stub" "$(PATH="$ST:$PATH" command -v $n)" "$ST/$n"; done
R="$SB/REPORT.md"; H="$A/sentinel-digest/state/history.tsv"
# T2461: a full swap is a fact on the trend line, read from meminfo.
mkdir -p "$SB/proc"; printf 'MemTotal: 32000000 kB\nMemAvailable: 30000000 kB\nSwapTotal: 1000000 kB\nSwapFree: 10000 kB\n' >"$SB/proc/meminfo"
gather() { HARNESS_HOME="$A" PC_PROC="$SB/proc" PATH="$ST:$PATH" bash "$G" --report "$R" "$@" 2>"$SB/err"; }

gather; is 'a run: exit 0' "$?" 0
is 'REPORT has 6 lines' "$(grep -c . "$R" 2>/dev/null)" 6
grep -q '^- Incidents: 1 in 24 h (1 cleared or fixed, 0 escalated). Doctor FAIL: roster = MISMATCH fixture.$' "$R" 2>/dev/null && ok 'incidents and doctor FAIL rows' || nok 'incidents and doctor FAIL rows' "$(sed -n 1p "$R" 2>&1)"
grep -qE '^- Runaway: (killed 1, removed 2|removed 2, killed 1)\.$' "$R" 2>/dev/null && ok 'runaway counts the window only' || nok 'runaway' "$(sed -n 2p "$R" 2>&1)"
grep -q '^- Agent runs: 3, not exit 0: other 1\. Tokens: 40 turns, mean ctx 1,000, cacheR 22.0 M, out 4.0 k\. Top 3 token sinks: bbbbbbbb 9.5 M, dddddddd 7.0 M, aaaaaaaa 5.0 M\.$' "$R" 2>/dev/null && ok 'runs, failed runs, tokens, top 3' || nok 'runs line' "$(sed -n 3p "$R" 2>&1)"
grep -q '^- Disk 49% (was 48%), swap 99%, battery 59% on AC, SMART PASSED, wear 7% (flat), bhealth 72% (flat)\.$' "$R" 2>/dev/null && ok 'trend vs yesterday' || nok 'trend' "$(sed -n 4p "$R" 2>&1)"
is 'one push' "$(grep -c . "$SB/push.log" 2>/dev/null)" 1
p=$(sed 's/^-t daily digest //' "$SB/push.log" 2>/dev/null); ev 'the push is <= 200 chars and names the failure' '[ -n "$p" ] && [ "${#p}" -le 200 ] && grep -q "failed: other 1" <<<"$p"'
is 'one history line for today' "$(grep -c "^$(date +%F)	49	59	1	3	PASSED	7	72$" "$H")" 1
gather; is 'a second run the same day adds no history line' "$(grep -c "^$(date +%F)" "$H")" 1
grep -q '^- Night: tier-nightly left no line today\.$' "$R" && ok 'no night log: says so' || nok 'no night log' "$(sed -n 5p "$R")"
mkdir -p "$A/log/tier-nightly"; echo 'tier-nightly: FAIL · ran: a (npm test), b (test.sh) · red: a (npm test) · no suite: c' >"$A/log/tier-nightly/$(date +%F).txt"
rm -f "$SB/push.log"; gather
ev 'a red night: the whole line in the report, the red one first in the push' 'grep -q "^- Night: FAIL · ran: a (npm test), b (test.sh) · red: a (npm test) · no suite: c\.$" "$R" && grep -q "night red: a (npm test); " "$SB/push.log"'
rm -f "$SB/push.log"; gather --dry-run >"$SB/dry"; ev 'dry-run: no push' '[ ! -e "$SB/push.log" ]'
touch "$SB/doctor-broken"; gather; rc=$?
ev 'a broken doctor: exit 1, no push, the reason on stderr' '[ "$rc" = 1 ] && [ ! -e "$SB/push.log" ] && grep -q "pc doctor" "$SB/err"'
rm -f "$SB/doctor-broken"; touch "$SB/doctor-empty"; gather; rc=$?
ev 'a doctor that prints nothing: exit 1, no push' '[ "$rc" = 1 ] && [ ! -e "$SB/push.log" ] && grep -q "pc doctor" "$SB/err"'
exit $bad
