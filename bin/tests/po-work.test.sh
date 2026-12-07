#!/usr/bin/env bash
# T1626 detached PO workers: po-work start/run/reap/list with po-run and po-ask --from worker, po-new --refresh.
# Fixture-only (FLEET §5.6): bwrap --unshare-net, HARNESS_HOME in a temp dir, fake systemd-run (a detached setsid child
# that runs ExecStopPost after), fake agent-exec (a worker that runs up to 60 s, ends early on $WORK/release), fake
# agent-run (a manager that starts work with po-work and writes outbox replies). No real unit, Discord or LLM.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --unshare-net --setenv PO_SANDBOXED 1 \
    --setenv REAL_HOME "$REAL_HOME" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"
. "$BIN/tests/lib/budget.sh"

WORK=$(mktemp -d)
trap 'touch "$WORK/release"; pkill -f "$WORK/stubs" 2>/dev/null; sleep 0.2; rm -rf "$WORK"' EXIT
export HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" AGENT_WORK="$WORK/agent-work" HARNESS_CONFIG=/dev/null PO_PAPERS="$WORK/agent-work/po"
mkdir -p "$HARNESS_HOME" "$AGENT_WORK/decisions" "$AGENT_WORK/briefs" "$WORK/stubs"
cp -r "$BIN/../po-template" "$HARNESS_HOME/po-template"
: >"$HARNESS_HOME/AGENT-PREAMBLE.head.md"; : >"$HARNESS_HOME/AGENTS.md"

# Fake systemd-run: run the command detached (own session), then its ExecStopPost 0.5 s later (systemd kills the
# whole unit cgroup first; the pause lets stray children such as the stub's `sleep` end), like a transient unit.
cat >"$WORK/stubs/systemd-run" <<'STUB'
#!/usr/bin/env bash
post=''
while [ $# -gt 0 ]; do
  case "$1" in --property=ExecStopPost=*) post=${1#--property=ExecStopPost=} ;; --unit=*) echo "${1#--unit=}" >>"$WORK/units.log" ;;
    --*) ;; *) break ;; esac; shift
done
[ -e "$WORK/launch.fail" ] && exit 1
setsid bash -c '"$@"; sleep 0.5; '"$post" _ "$@" </dev/null >>"$WORK/unit.out" 2>&1 &
STUB
# Fake agent-exec: a worker of up to 60 s; $WORK/release ends it early, $WORK/crash makes it exit 1.
cat >"$WORK/stubs/agent-exec" <<'STUB'
#!/usr/bin/env bash
echo "$$ $*" >>"$WORK/exec.log"
for _ in $(seq 600); do [ -e "$WORK/release" ] && break; sleep 0.1; done
[ -e "$WORK/crash" ] && { echo "boom" >&2; exit 1; }
echo "1. did the work for $(grep -o 'ticket T[0-9]*' "$2")"
STUB
# Fake manager run: per request, `work: <key>` starts a worker (reply = plan, already running or queued); a worker
# report becomes one result reply; anything else gets an answer. Replies go to outbox/discord like the real brief.
cat >"$WORK/stubs/agent-run" <<'STUB'
#!/usr/bin/env bash
d="$HARNESS_HOME/$1"; p=${1#po-}; o="$d/outbox/discord"; mkdir -p "$o" "$PO_PAPERS/$p/done"
for f in "$d"/current/*.md; do
  [ -e "$f" ] || continue
  th=$(sed -n 's/^thread: //p' "$f"); key=$(sed -n 's/^work: //p' "$f")
  if grep -qx 'from: worker' "$f"; then text="result: $(grep -m1 '^po-work: worker' "$f")"
  elif [ -n "$key" ]; then
    n=$(( $(cat "$WORK/ticket" 2>/dev/null || echo 100) + 1 )); echo "$n" >"$WORK/ticket"
    { echo "goal $key"; cat "$WORK/brief.ok"; } >"$AGENT_WORK/briefs/T$n-$p-$key.md"
    msg=$(po-work "$p" start "T$n" --brief "$AGENT_WORK/briefs/T$n-$p-$key.md" --channel discord --thread "$th" --asked-by fx); rc=$?
    case $rc in 0) text="plan: T$n $key" ;; 3) text="already running: $msg" ;; 4) text="queued: $msg" ;; *) text="start failed $rc" ;; esac
  else text="answer: $(tail -1 "$f")"; fi
  r="$(date -u +%Y%m%dT%H%M%S%N)-$th"; printf 'thread: %s\n%s\n' "$th" "$text" >"$o/.$r.tmp"; mv "$o/.$r.tmp" "$o/$r.md"
  echo "$(date +%s.%N) $text" >>"$WORK/replies.log"
  echo "outcome: answered" >>"$f"; mv "$f" "$PO_PAPERS/$p/done/"
done
: >"$d/REPORT.md"
STUB
printf '#!/bin/sh\nexit 0\n' >"$WORK/stubs/plan-usage"
chmod +x "$WORK"/stubs/*
export PATH="$WORK/stubs:$BIN:$PATH" WORK
export SPAWN_GATE=off   # the real CPU never decides a fixture start; the D183 cases set their own stat files
# a brief brief-lint passes (start runs it, T2388); brief <path> [extra lines]
printf '1. Goal (*intent*): a fixture ticket.\n2. Where: the fixture.\n3. Steps: none.\n4. Out of scope: all else.\n5. Claim: none.\n6. Memory: mg. Guides: none.\n7. Check below.\nCHECK: true\n8. Report: max 6 lines.\n' >"$WORK/brief.ok"
brief() { { cat "$WORK/brief.ok"; [ $# -lt 2 ] || printf '%s\n' "${@:2}"; } >"$1"; }

# selftest
if curl -sS -m 3 -o /dev/null https://ntfy.sh 2>/dev/null; then echo 'FAIL selftest: sandbox reaches the network'; exit 1; fi
ok 'selftest: no route to ntfy.sh'
for c in systemd-run agent-exec agent-run plan-usage; do is "selftest: $c is the fake" "$(command -v $c)" "$WORK/stubs/$c"; done
case "$HARNESS_HOME" in "$WORK"/*) ok 'selftest: HARNESS_HOME is the fixture';; *) nok 'selftest: HARNESS_HOME' "$HARNESS_HOME";; esac

po-new rt "Router" >/dev/null && po-new mg "Mg Game" --parent rt >/dev/null || nok 'fixture: po-new' 'failed'
M="$HARNESS_HOME/po-mg"
touch "$AGENT_WORK/decisions/mg.md"
ask() { po-ask mg --from liaison --channel discord --thread "$1" --copy "$2" >/dev/null; }
replies() { grep -c "$1" "$WORK/replies.log" 2>/dev/null; }
status() { jq -r .status "$M/state/work/$1.json"; }

# (a) a request that starts a 60-s worker: the manager answers and frees its lock in < 5 s, the worker keeps running
ask 11 $'please build the map\nwork: map'
t0=$(date +%s.%N); po-run mg >/dev/null 2>&1; rc=$?; t1=$(date +%s.%N)
secs=$(echo "$t1 - $t0" | bc)
is '(a) po-run exit 0' "$rc" 0
lim=$(budget 5)
ev "(a) manager run ended within the ${lim} s budget while the worker runs ($secs s)" 'awk -v s="$secs" -v l="$lim" "BEGIN{exit !(s < l)}"'
is '(a) plan reply written' "$(replies 'plan: T101 map')" 1
ev '(a) lock free after the run' 'flock -n "$M/.po-run.lock" true'
timeout 10 wait-for --every 0.05 --until "[ \"\$(jq -r .status '$M/state/work/T101.json')\" = running ]" >/dev/null 2>&1
is '(a) worker T101 running, detached' "$(status T101)" running
case "$(po-work mg list)" in "T101  running  map  started "*"asked by fx  thread 11  opus") ok '(a) po-work list shows the open work';;
  *) nok '(a) po-work list' "$(po-work mg list)";; esac
case "$(po-status mg)" in *"workers 1"*) ok '(a) po-status counts the worker';; *) nok '(a) po-status' "$(po-status mg)";; esac

# (b) a second request during the worker is answered before the worker ends
ask 12 "how is it going?"
po-run mg >/dev/null 2>&1
is '(b) second request answered' "$(replies 'answer: how is it going?')" 1
is '(b) the worker is still running' "$(status T101)" running

# (e) the same work asked twice never starts twice: through the manager, and two racing starts
ask 13 $'map again please\nwork: map'
po-run mg >/dev/null 2>&1
is '(e) a second ask for running work starts nothing' "$(replies 'already running: po-work: already running: T101 (map)')" 1
is '(e) one unit launched so far' "$(wc -l <"$WORK/units.log")" 1
brief "$AGENT_WORK/briefs/T201-rt-art.md"; brief "$AGENT_WORK/briefs/T202-rt-art.md"
po-work rt start T201 --brief "$AGENT_WORK/briefs/T201-rt-art.md" >"$WORK/s1" 2>&1 & S1=$!
po-work rt start T202 --brief "$AGENT_WORK/briefs/T202-rt-art.md" >"$WORK/s2" 2>&1; r2=$?; wait "$S1"; r1=$?
is '(e) two racing starts of key art: one 0, one 3' "$(printf '%s\n' "$r1" "$r2" | sort | paste -sd' ')" '0 3'

# (f, step 7) a PO without a parent has no cap; a manager runs one task at a time (owner 2026-11-17, T2388); a 4th
# request is answered in < 5 s
ask 14 $'and the sound\nwork: sound'; po-run mg >/dev/null 2>&1
is '(f) manager: a second task while T101 runs starts nothing' "$(replies 'already running: po-work: po-mg is a manager')" 1
brief "$AGENT_WORK/briefs/T203-rt-sound.md"; po-work rt start T203 --brief "$AGENT_WORK/briefs/T203-rt-sound.md" >/dev/null
timeout 10 wait-for --every 0.05 --until "[ \$(po-work rt list | grep -c ' running ') = 2 ]" >/dev/null 2>&1
is '(f) 3 detached workers running at once (mg T101 map, rt art, rt sound)' "$(( $(po-work mg list | grep -c ' running ') + $(po-work rt list | grep -c ' running ') ))" 3
ask 17 "anything new?"
t0=$(date +%s.%N); po-run mg >/dev/null 2>&1; secs=$(echo "$(date +%s.%N) - $t0" | bc)
is '(f) the 4th request is answered' "$(replies 'answer: anything new?')" 1
lim=$(budget 5)
ev "(f) answered within the ${lim} s budget with 3 workers running ($secs s)" 'awk -v s="$secs" -v l="$lim" "BEGIN{exit !(s < l)}"'

# (c) the worker's result reaches the inbox once and is relayed once
: >"$WORK/stop-unused"; touch "$WORK/release"
timeout 15 wait-for --every 0.1 --until "[ \$(grep -ls '^po-work: worker' '$M'/inbox/*.md | wc -l) -ge 1 ]" >/dev/null 2>&1
f=$(grep -l '^po-work: worker T101' "$M"/inbox/*.md 2>/dev/null)
is '(c) one from: worker request for T101' "$(printf '%s' "$f" | grep -c .)" 1
ev '(c) it names the thread, the outcome and the report' 'grep -qx "from: worker" $f && grep -qx "thread: 11" $f && grep -q "^po-work: worker T101 (map) done after" $f && grep -qx "1. did the work for ticket T101" $f'
po-run mg >/dev/null 2>&1; po-work mg reap; po-run mg >/dev/null 2>&1
is '(c) T101 result relayed once' "$(replies 'result: po-work: worker T101 (map) done')" 1
is '(c) reap and later runs file nothing again' "$(grep -l '^po-work: worker T101' "$M"/inbox/*.md "$PO_PAPERS"/mg/done/*.md 2>/dev/null | wc -l)" 1
is '(c) no open work left' "$(po-work mg list | wc -l)" 0
rm -f "$WORK/release"

# (d) a crashed worker is reported, and a runner killed hard is reaped as lost; neither is lost silently
touch "$WORK/crash"; brief "$AGENT_WORK/briefs/T301-mg-crash.md"
po-work mg start T301 --brief "$AGENT_WORK/briefs/T301-mg-crash.md" --thread 15 >/dev/null; touch "$WORK/release"
timeout 15 wait-for --every 0.1 --until "grep -qs '^po-work: worker T301' '$M'/inbox/*.md" >/dev/null 2>&1
ev '(d) a crashed worker files "failed (exit 1)"' 'grep -qs "^po-work: worker T301 (crash) failed (exit 1)" "$M"/inbox/*.md'
rm -f "$WORK/crash" "$WORK/release"
brief "$AGENT_WORK/briefs/T302-mg-killed.md"
po-work mg start T302 --brief "$AGENT_WORK/briefs/T302-mg-killed.md" --thread 16 >/dev/null
timeout 10 wait-for --every 0.05 --until "grep -q T302 '$WORK/exec.log'" >/dev/null 2>&1   # the worker itself runs
pkill -9 -f "^bash [^ ]*po-work mg run T302|[s]tubs/agent-exec"
timeout 15 wait-for --every 0.1 --until "grep -qs '^po-work: worker T302' '$M'/inbox/*.md" >/dev/null 2>&1
ev '(d) a killed runner is reaped as lost by ExecStopPost' 'grep -qs "^po-work: worker T302 (killed) lost" "$M"/inbox/*.md'
po-work mg reap
is '(d) each failure filed once' "$(grep -ls '^po-work: worker T30[12]' "$M"/inbox/*.md | wc -l)" 2
touch "$WORK/launch.fail"; brief "$AGENT_WORK/briefs/T303-mg-launch.md"
po-work mg start T303 --brief "$AGENT_WORK/briefs/T303-mg-launch.md" >/dev/null 2>&1; is '(d) a failed launch exits 1' "$?" 1
rm -f "$WORK/launch.fail"
is '(d) a failed launch is not left open' "$(status T303)" failed
po-work mg start T9 --brief /nope >/dev/null 2>&1; is 'start: missing brief exits 2' "$?" 2
po-work mg start 9 --brief "$AGENT_WORK/briefs/T303-mg-launch.md" >/dev/null 2>&1; is 'start: bad ticket exits 2' "$?" 2
po-ask mg --from worker "x" >/dev/null; is 'po-ask: --from worker accepted' "$?" 0

# (g, step 8) delegate, never work: the generated prompts carry the rule; a "build X" request gives a brief and a
# detached worker, and the manager run ends while the work runs (the fake manager stands in for the LLM)
for b in "$M/BRIEF.md" "$HARNESS_HOME/po-rt/BRIEF.md"; do
  ev "(g) $(basename "$(dirname "$b")") prompt carries the delegate rule" 'grep -q "^## Delegate, never work" "$b" && grep -q "You never do the work yourself: no code" "$b" && grep -q "a task of a few lines and under a minute or" "$b"'
done
n=$(wc -l <"$WORK/units.log")
ask 18 $'build X please\nwork: build-x'
t0=$(date +%s.%N); po-run mg >/dev/null 2>&1; secs=$(echo "$(date +%s.%N) - $t0" | bc)
ev '(g) "build X": a brief was written' 'ls "$AGENT_WORK"/briefs/T*-mg-build-x.md >/dev/null 2>&1'
is '(g) "build X": one detached worker unit launched' "$(( $(wc -l <"$WORK/units.log") - n ))" 1
lim=$(budget 5)
ev "(g) \"build X\": the manager run ended within the ${lim} s budget, the worker still running ($secs s)" 'awk -v s="$secs" -v l="$lim" "BEGIN{exit !(s < l)}" && po-work mg list | grep -q " running  build-x "'
touch "$WORK/release"; timeout 15 wait-for --every 0.1 --until "! po-work mg list | grep -q build-x" >/dev/null 2>&1; rm -f "$WORK/release"

# po-new --refresh: a manager brief made from an older template gets the current head, keeps name and project block
sed -i 's/^## Project$/## Project\nproject block kept/' "$M/BRIEF.md"; sed -i '/{{PROJECT}}/d' "$M/BRIEF.md"
sed -i 's/po-work/OLD-WORDS/g' "$M/BRIEF.md"
out=$(po-new mg --refresh); is 'refresh: exit 0' "$?" 0
ev 'refresh: head from the template, name, parent and project block kept' 'grep -q "po-work mg start" "$M/BRIEF.md" && ! grep -q OLD-WORDS "$M/BRIEF.md" && grep -q "the manager of Mg Game only" "$M/BRIEF.md" && grep -q "goes to po-rt" "$M/BRIEF.md" && grep -qx "project block kept" "$M/BRIEF.md" && ! grep -q "{{" "$M/BRIEF.md"'
is 'refresh: one "## Project" heading' "$(grep -cx '## Project' "$M/BRIEF.md")" 1
ev 'refresh: a PO without PARENT gets the PO template' 'po-new rt --refresh >/dev/null && grep -q "the product owner of Router only" "$HARNESS_HOME/po-rt/BRIEF.md" && grep -q "po-work rt start" "$HARNESS_HOME/po-rt/BRIEF.md"'
printf 'You are po-rt, the Discord router.\n' >"$HARNESS_HOME/po-rt/BRIEF.md"
po-new rt --refresh >/dev/null 2>&1; is 'refresh: a hand-written brief (router) exits 2' "$?" 2
is 'refresh: the hand-written brief is untouched' "$(cat "$HARNESS_HOME/po-rt/BRIEF.md")" 'You are po-rt, the Discord router.'

# the cases below start several tickets on mg: as a PO without a parent (a manager runs one task at a time, T2388)
sed -i '/^PARENT=/d' "$M/agent.env"

# (T1632) the image key reaches a worker only when its brief carries the requester's grant
mkdir -p "$WORK/argstub"; printf '#!/bin/sh\necho "$*" >>"$WORK/args.log"\n' >"$WORK/argstub/systemd-run"; chmod +x "$WORK/argstub/systemd-run"
brief "$AGENT_WORK/briefs/T401-mg-nogrant.md" 'draw him'
brief "$AGENT_WORK/briefs/T402-mg-grant.md" 'AI image grant: "hazme una imagen con IA"'
PATH="$WORK/argstub:$PATH" po-work mg start T401 --brief "$AGENT_WORK/briefs/T401-mg-nogrant.md" >/dev/null 2>&1
PATH="$WORK/argstub:$PATH" po-work mg start T402 --brief "$AGENT_WORK/briefs/T402-mg-grant.md" >/dev/null 2>&1
ev '(T1632, T1634-V10) a brief without a grant: the worker unit gets no key path and no mask' 'grep -q "po-work-mg-T401" "$WORK/args.log" && ! grep "po-work-mg-T401" "$WORK/args.log" | grep -q -e OPENROUTER_KEY_FILE -e secret-mask'
ev '(T1632) a brief with a grant: the key file is left as is' 'grep -q "po-work-mg-T402" "$WORK/args.log" && ! grep "po-work-mg-T402" "$WORK/args.log" | grep -q OPENROUTER_KEY_FILE'

# (T1634-V5) leases come from agent-exec in the worker's own run (--secrets-from the brief): `start` runs inside the
# manager agent, where the vault refuses a lease, so it asks for none and passes none in the unit's arguments
mkdir -p "$HARNESS_HOME/bin"; printf '#!/bin/sh\necho "$*" >>"%s/grant.log"\necho LEASE-FX\n' "$WORK" >"$HARNESS_HOME/bin/secret"
chmod +x "$HARNESS_HOME/bin/secret"
brief "$AGENT_WORK/briefs/T403-mg-lease.md" 'AI image grant: "hazme una imagen con IA"'
PATH="$WORK/argstub:$PATH" po-work mg start T403 --brief "$AGENT_WORK/briefs/T403-mg-lease.md" >/dev/null 2>&1
brief "$AGENT_WORK/briefs/T404-mg-nolease.md" 'draw him again'
PATH="$WORK/argstub:$PATH" po-work mg start T404 --brief "$AGENT_WORK/briefs/T404-mg-nolease.md" >/dev/null 2>&1
ev '(T1634-V5) start asks the vault for no lease, granted brief or not' '[ ! -e "$WORK/grant.log" ] && grep -q "po-work-mg-T403" "$WORK/args.log" && grep -q "po-work-mg-T404" "$WORK/args.log"'
ev '(T1634-V5) no lease in any unit'"'"'s arguments' '! grep -q -e LEASE-FX -e FLEET_LEASE "$WORK/args.log"'
touch "$WORK/release"; po-work mg run T403 >/dev/null 2>&1; rm -f "$WORK/release"
ev '(T1634-V5) run hands its brief and ticket to agent-exec, which asks the leases' \
   'grep -q -- " --secrets-from [^ ]*/T403-mg-lease.md --ticket T403" "$WORK/exec.log"'

touch "$REAL_HOME/.po-test-probe" 2>/dev/null; is 'selftest: the real agents tree is read-only in the sandbox' "$?" 1

# (T1728) start routes the model through model-route: class, downgrade note, owner's words, unknown class
jm() { jq -r "$2" "$M/state/work/$1.json"; }
for k in 1 2 3 4; do brief "$AGENT_WORK/briefs/T50$k-mg-route$k.md"; done
out=$(PATH="$WORK/argstub:$PATH" po-work mg start T501 --brief "$AGENT_WORK/briefs/T501-mg-route1.md" --class fix --model claude-fable-5-2)
is '(T1728) fix asked with Fable records opus high' "$(jm T501 '.class + " " + .model + " " + .effort')" 'fix opus high'
ev '(T1728) the downgrade line is printed, ledgered and logged' 'printf "%s\n" "$out" | grep -q "^model-route: claude-fable-5-2 asked for fix, an Opus class: downgraded" && jm T501 .route | grep -q downgraded && grep -q "downgraded to opus" "$M/logs/work/T501.log"'
ev '(T1728) the started line still follows' 'printf "%s\n" "$out" | tail -1 | grep -q "^started T501 (route1) as po-work-mg-T501"'
PATH="$WORK/argstub:$PATH" po-work mg start T502 --brief "$AGENT_WORK/briefs/T502-mg-route2.md" --class art >/dev/null
is '(T1728) art records Fable medium, no route note' "$(jm T502 '.model + " " + .effort + " " + (.route // "none")')" 'claude-fable-5-2 medium none'
PATH="$WORK/argstub:$PATH" po-work mg start T503 --brief "$AGENT_WORK/briefs/T503-mg-route3.md" --model claude-fable-5-2 --owner-said "use fable" >/dev/null
is '(T1728) the owner'"'"'s words keep Fable on build' "$(jm T503 '.class + " " + .model')" 'build claude-fable-5-2'
ev '(T1728) the route note carries his words' 'jm T503 .route | grep -q "\"use fable\""'
PATH="$WORK/argstub:$PATH" po-work mg start T504 --brief "$AGENT_WORK/briefs/T504-mg-route4.md" --class nonsense >/dev/null 2>&1
is '(T1728) unknown class exits 2' "$?" 2
ev '(T1728) unknown class records and launches nothing' '[ ! -e "$M/state/work/T504.json" ] && ! grep -q T504 "$WORK/args.log"'

# (T1754-B D183) start asks spawn-gate: CPU busy refuses with one line (exit 4, nothing recorded); calm starts
printf 'cpu  1000 0 0 1000 0 0 0 0 0 0\n' >"$WORK/stat.a"; printf 'cpu  1950 0 0 1050 0 0 0 0 0 0\n' >"$WORK/stat.busy"
printf 'cpu  1200 0 0 1800 0 0 0 0 0 0\n' >"$WORK/stat.calm"; brief "$AGENT_WORK/briefs/T601-mg-gate.md"
out=$(SPAWN_GATE= SPAWN_GATE_STAT1="$WORK/stat.a" SPAWN_GATE_STAT2="$WORK/stat.busy" PATH="$WORK/argstub:$PATH" \
      po-work mg start T601 --brief "$AGENT_WORK/briefs/T601-mg-gate.md" 2>&1); rc=$?
is '(D183) busy CPU: exit 4' "$rc" 4
is '(D183) busy CPU: one line that says how to pass' "$out" \
   'po-work: T601 not started: cpu busy 95 % (limit 90); start it later, or SPAWN_GATE=off po-work ... for one light ticket'
ev '(D183) busy CPU: nothing recorded or launched' '[ ! -e "$M/state/work/T601.json" ] && ! grep -q T601 "$WORK/args.log"'
SPAWN_GATE= SPAWN_GATE_STAT1="$WORK/stat.a" SPAWN_GATE_STAT2="$WORK/stat.calm" PATH="$WORK/argstub:$PATH" \
  po-work mg start T601 --brief "$AGENT_WORK/briefs/T601-mg-gate.md" >/dev/null 2>&1
is '(D183) calm CPU: started' "$?" 0

# (T2388) start gates: brief-lint (a FAIL starts nothing, a WARN starts), the BACKLOG row, one task per manager
printf 'goal only\n' >"$AGENT_WORK/briefs/T701-mg-red.md"
out=$(PATH="$WORK/argstub:$PATH" po-work mg start T701 --brief "$AGENT_WORK/briefs/T701-mg-red.md" 2>&1); rc=$?
is '(T2388) a brief brief-lint fails: exit 5' "$rc" 5
ev '(T2388) it prints the FAIL line and records or launches nothing' 'printf "%s\n" "$out" | grep -q "^FAIL .*T701-mg-red.md: missing" && [ ! -e "$M/state/work/T701.json" ] && ! grep -q T701 "$WORK/args.log" && ! grep -q "| T701 |" "$M/state/BACKLOG.md"'
brief "$AGENT_WORK/briefs/T702-mg-warn.md" 'CHECK: false'
out=$(PATH="$WORK/argstub:$PATH" po-work mg start T702 --brief "$AGENT_WORK/briefs/T702-mg-warn.md" 2>&1); rc=$?
is '(T2388) a brief with only a WARN starts' "$rc" 0
ev '(T2388) start adds one BACKLOG row for the ticket' '[ "$(grep -c "^| T702 | warn " "$M/state/BACKLOG.md")" = 1 ]'
po-new m2 "M2" --parent rt >/dev/null; brief "$AGENT_WORK/briefs/T711-m2-one.md"; brief "$AGENT_WORK/briefs/T712-m2-two.md"
PATH="$WORK/argstub:$PATH" po-work m2 start T711 --brief "$AGENT_WORK/briefs/T711-m2-one.md" >/dev/null 2>&1
is '(T2388) manager: the first task starts' "$?" 0
out=$(PATH="$WORK/argstub:$PATH" po-work m2 start T712 --brief "$AGENT_WORK/briefs/T712-m2-two.md" 2>&1); rc=$?
is '(T2388) manager: a second task while one runs: exit 3' "$rc" 3
ev '(T2388) it names the running task and records nothing' 'printf "%s\n" "$out" | grep -q "one task at a time.*T711" && [ ! -e "$HARNESS_HOME/po-m2/state/work/T712.json" ] && ! grep -q T712 "$WORK/args.log"'
exit $bad
