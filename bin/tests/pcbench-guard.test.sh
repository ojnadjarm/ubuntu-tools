#!/usr/bin/env bash
# pcbench guard_start: a fleet timer due inside its clearance refuses the run; sub-10-min ticks do not.
# Fixture only: a throwaway HOME and a stub systemctl that answers list-timers in text (systemd 259, no "left") and JSON.
set -uo pipefail
PB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/pcbench"
fail=0
t() { printf '%-52s' "pcbench guard: $1"; }
ok() { echo OK; }
no() { echo "FAIL — $1"; fail=1; }

FH=$(mktemp -d); trap 'rm -rf "$FH"' EXIT
mkdir -p "$FH/stub" "$FH/home/agents"
cat > "$FH/stub/systemctl" <<'EOF'
#!/bin/sh
case "$*" in
  *list-timers*json*) cat "$FX/timers.json" ;;
  *list-timers*) cat "$FX/timers.txt" ;;
esac
EOF
chmod +x "$FH/stub/systemctl"

# timers <name> <due-in s> <period s> ...: writes both list-timers forms for the given timers.
timers() {
  local now; now=$(date +%s); : > "$FH/timers.txt"; local js=""
  while [ $# -ge 3 ]; do
    local nx=$(( now + $2 )) ls=$(( now + $2 - $3 )); [ "$3" = 0 ] && ls=0
    printf '%s %ss %s %s %s.service\n' "$(date -d @$nx '+%a %F %T %Z')" "$2" "-" "-" "$1" >> "$FH/timers.txt"
    js="$js${js:+,}{\"next\":${nx}000000,\"left\":${nx}000000,\"last\":$(( ls * 1000000 )),\"unit\":\"$1\",\"activates\":\"${1%.timer}.service\"}"
    shift 3
  done
  echo "[$js]" > "$FH/timers.json"
}
guard() {
  FX="$FH" HOME="$FH/home" PATH="$FH/stub:/usr/bin:/bin" python3 -I -c '
import importlib.machinery, sys
m = importlib.machinery.SourceFileLoader("pcbench", sys.argv[1]).load_module()
print(m.guard_start(None) or "clear")' "$PB" 2>&1
}
case_() { t "$1"; shift; local want=$1; shift; timers "$@"; local got; got=$(guard)
  case $got in $want) ok;; *) no "got '$got', want '$want'";; esac; }

case_ "daily timer due in 300 s refuses"     "fleet-ci-daily.timer fires in *s (need 600s clearance)" fleet-ci-daily.timer 300 86400
case_ "daily timer due in 900 s is clear"    clear fleet-ci-daily.timer 900 86400
case_ "1-min moodle cron is exempt"          clear moodle52-cron.timer 30 60
case_ "5-min tick exempt, daily refuses" "fleet-ci-daily.timer fires in *" liaison-check.timer 20 300 fleet-ci-daily.timer 500 86400
case_ "sentinel-check due in 30 s refuses"   "sentinel-check.timer fires in *s (need 60s clearance)" sentinel-check.timer 30 900
case_ "sentinel-check due in 120 s is clear" clear sentinel-check.timer 120 900
case_ "15-min smchealth due in 51 s refuses"  "cryptodesk-smchealth.timer fires in *s (need 60s clearance)" cryptodesk-smchealth.timer 51 896
case_ "15-min smchealth due in 70 s is clear" clear cryptodesk-smchealth.timer 70 896
case_ "hourly timer due in 300 s refuses"    "cryptodesk-smcstudy.timer fires in *s (need 600s clearance)" cryptodesk-smcstudy.timer 300 3600
case_ "never-run timer due in 300 s refuses" "first.timer fires in *" first.timer 300 0
case_ "pcbench timer is ignored"             clear pcbench-weekly.timer 30 604800

t "inactive timer (next 0) is ignored"
echo '[{"next":0,"left":0,"last":0,"unit":"off.timer","activates":"off.service"}]' > "$FH/timers.json"; : > "$FH/timers.txt"
got=$(guard); [ "$got" = clear ] && ok || no "got '$got'"

# T2351: `pcbench guard` is the launcher's wait condition; PCBENCH_CLOCK_SHIFT is the fake clock.
cli() { FX="$FH" HOME="$FH/home" PATH="$FH/stub:/usr/bin:/bin" "$PB" "$@" 2>&1; }
t "guard CLI: refusal prints why, exits 75"
timers fleet-ci-daily.timer 300 86400; got=$(cli guard); rc=$?
[ "$rc" = 75 ] && [[ $got == "fleet-ci-daily.timer fires in "* ]] && ok || no "rc=$rc '$got'"
t "guard CLI: fake clock 1000 s earlier is clear, exit 0"
got=$(PCBENCH_CLOCK_SHIFT=-1000 cli guard); rc=$?
[ "$rc" = 0 ] && [ "$got" = clear ] && ok || no "rc=$rc '$got'"

t "run refused by the guard exits 75 (try later)"
mkdir -p "$FH/home/agents/bench"; ln -s "$(dirname "$PB")/../bench/tasks" "$FH/home/agents/bench/tasks"
: > "$FH/home/agents/STOP"
got=$(PCBENCH_LOCK="$FH/lock" cli run --task D01 --allow-stale-arm); rc=$?
rm -f "$FH/home/agents/STOP"
[ "$rc" = 75 ] && [[ $got == *"refusing to start: agents-stop is engaged"* ]] && ok || no "rc=$rc '$got'"

[ $fail = 0 ] && echo "pcbench-guard.test.sh: all green" || echo "pcbench-guard.test.sh: FAILURES"
exit $fail
