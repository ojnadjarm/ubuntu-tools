#!/usr/bin/env bash
# T74: code-review helper, swarm control flow (canned agents), sandbox, roster and kill switch — fixtures only, no model.
# Every write goes to a temp fixture home (CR_HOME) or a fixture under code-review/state/selftest/; systemctl and
# notify-owner are shims for the roster checks (FLEET.md §5.6). The real agents-stop is never run; git commits and pushes only in a temp repo with a local bare remote.
set -uo pipefail
BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT="$(cd "$BIN/.." && pwd)"
CR="$ROOT/code-review"
fail=0; n=0
t() { n=$((n+1)); printf '%-66s ' "code-review: $1"; }
ok() { echo OK; }
no() { echo "FAIL — $1"; fail=1; }

WORK=$(mktemp -d); SBX=""
trap 'rm -rf "$WORK"; [ -n "$SBX" ] && rm -rf "$SBX"' EXIT

# Sandbox: a fixture under state/selftest/, the home read-only, the fixture writable, sockets and network blocked.
# These blocks share no fixture with the main sequence, so they run in the background from the start.
sandbox_checks() {
unset CR_HOME CR_DATE
python3 "$CR/selftest/build.py" "$SBX/home" >/dev/null

if [ -n "${CR_SANDBOX:-}" ]; then
  echo "code-review: sandbox checks skipped (already inside the code-review sandbox; bwrap cannot nest)"
else
nonet=; [ "$(curl -s -m 10 -o /dev/null -w '%{http_code}' https://api.anthropic.com/)" = 000 ] && nonet=1
if [ -n "$nonet" ]; then
  echo "code-review: SKIP needs network: fixture-mode sandbox selftest proves the Claude API is reachable (no route here)"
else
t "sandbox (fixture): selftest proves read-only, hidden, blocked, shimmed"
out="$(bash "$BIN/code-review-sandbox" --fixture "$SBX/home" --selftest 2>&1)" && ok || no "$out"
fi

t "sandbox (fixture): real bin unwritable, fixture writable, shims refuse by full path"
out="$(bash "$BIN/code-review-sandbox" --fixture "$SBX/home" -- bash -c \
  '[ -w "$1" ] && echo realw; touch "$2/agents/bin/probe" && echo fxw; notify-owner hi >/dev/null 2>&1; echo "n=$?"; /usr/bin/systemctl --user status >/dev/null 2>&1; echo "s=$?"' _ "$BIN" "$SBX/home")"
[ "$out" = "$(printf 'fxw\nn=97\ns=97')" ] && ok || no "$out"

t "sandbox: a setsid child does not outlive a timeout (pid namespace)"
timeout 30 bash "$BIN/code-review-sandbox" --fixture "$SBX/home" -- bash -c 'setsid sleep 4747 & : >"$1/setsid-up"; sleep 30' _ "$SBX/home" >/dev/null 2>&1 & p0=$!
timeout 10 wait-for --every 0.05 --until "[ -e '$SBX/home/setsid-up' ]" >/dev/null; kill -TERM "$p0"; wait "$p0"; rm -f "$SBX/home/setsid-up"
timeout 2 wait-for --every 0.05 --until "! pgrep -f '^[s]leep 4747\$'" >/dev/null && ok || no "sleep 4747 still alive"

t "sandbox: a second run leaves the first run's proxy socket alive"
first=': >"$1/first-up"; until [ -e "$1/second-done" ]; do sleep 0.1; done
exec 3<>/dev/tcp/127.0.0.1/18474 && printf "CONNECT x.invalid:1 HTTP/1.1\r\n\r\n" >&3 && head -c 12 <&3'
timeout 60 bash "$BIN/code-review-sandbox" --fixture "$SBX/home" -- bash -c "$first" _ "$SBX/home" >"$WORK/first.out" 2>&1 & p1=$!
timeout 10 wait-for --every 0.05 --until "[ -e '$SBX/home/first-up' ]" >/dev/null
bash "$BIN/code-review-sandbox" --fixture "$SBX/home" -- true >/dev/null 2>&1; : >"$SBX/home/second-done"
wait "$p1"; rm -f "$SBX/home/second-done" "$SBX/home/first-up"
[ "$(cat "$WORK/first.out")" = "HTTP/1.1 403" ] && ok || no "first run got: $(head -c 200 "$WORK/first.out")"

t "sandbox (real): selftest skips while the code-review lock is held (fake HOME)"
LH="$WORK/lockhome"; mkdir -p "$LH/agents/code-review"; exec 9>"$LH/agents/code-review/.lock"; flock -n 9
out="$(HOME="$LH" timeout 20 bash "$BIN/code-review-sandbox" --selftest 2>&1)"; rc=$?
exec 9>&-
[ "$rc" = 0 ] && grep -q 'selftest skipped' <<<"$out" && [ ! -e "$LH/.claude" ] && ok || no "rc=$rc $(head -c 300 <<<"$out")"

if [ -e "$CR/.lock" ] && ! flock -n "$CR/.lock" true; then
  echo "code-review: real-mode sandbox selftest skipped (a code-review run holds $CR/.lock)"
elif [ -n "$nonet" ]; then
  echo "code-review: SKIP needs network: real-mode sandbox selftest proves the Claude API is reachable (no route here)"
else
t "sandbox (real): selftest proves owner data, containment and sockets"
out="$(bash "$BIN/code-review-sandbox" --selftest 2>&1)" && ok || no "$out"
fi

# T1886: real-mode layout ($AGENT_WORK read-only, rw_after children) on a fake HOME under state/selftest/.
t "sandbox (real layout, fake HOME): prep creates its run dir under a read-only \$AGENT_WORK"
RL="$SBX/rl"; mkdir -p "$RL/agents/bin" "$RL/agents/hooks" "$RL/agents/code-review/state" "$RL/agent-work" "$RL/.claude"
cp "$BIN"/{env.sh,code-review,code-review-netproxy,auditlib.py} "$RL/agents/bin/"  # copies: bwrap cannot mount over a symlink
cp -r "$ROOT/lib" "$RL/agents/lib"; cp "$ROOT/hooks/audit-log.py" "$RL/agents/hooks/"
for b in notify-owner plan-publish; do printf '#!/bin/sh\nexit 0\n' >"$RL/agents/bin/$b"; chmod +x "$RL/agents/bin/$b"; done
real_runs="$(ls -A "$CODE_REVIEW_PAPERS/runs" 2>/dev/null | wc -l)"
out="$(env -u AGENT_WORK -u FLEET_BACKUPS_DIR -u TOOLSMITH_PAPERS -u IMPROVE_PAPERS -u CODE_REVIEW_PAPERS -u ASR_CORPUS \
  -u HARNESS_ENV_LOADED HOME="$RL" HARNESS_CONFIG="$RL/none" timeout 60 bash "$BIN/code-review-sandbox" -- \
  python3 "$RL/agents/bin/code-review" prep 2>"$WORK/rl.err")"
{ [ -f "$out" ] && case "$out" in "$RL/agent-work/code-review/runs/"*/args.json) true ;; *) false ;; esac &&
  [ "$(ls -A "$CODE_REVIEW_PAPERS/runs" 2>/dev/null | wc -l)" = "$real_runs" ]; } && ok || no "$(tail -c 300 <<<"$out") $(tail -c 300 "$WORK/rl.err")"

t "sandbox --post: a failed prep pushes once and exits 1"
PF="$SBX/pf"; python3 "$CR/selftest/build.py" "$PF" >/dev/null
mkdir -p "$PF/agent-work/code-review"; : >"$PF/agent-work/code-review/runs"
timeout 60 bash "$BIN/code-review-sandbox" --fixture "$PF" --post -- bash -c \
  'CR_HOME="$1" python3 "$2/code-review" prep; exit 0' _ "$PF" "$BIN" >"$WORK/pf.out" 2>&1; rc=$?
nl="$PF/agents/code-review/state/outbox/notify.log"
{ [ "$rc" = 1 ] && [ "$(wc -l <"$nl" 2>/dev/null)" = 1 ] && grep -q '^code-review: not started: ' "$nl"; } && ok ||
  no "rc=$rc pushes=$(cat "$nl" 2>/dev/null | head -c 200) $(tail -c 200 "$WORK/pf.out")"
fi
}
focus_checks() {
export CR_DATE=2026-09-26
# T447: focus = files changed since the last finished run + a rotation quarter; every 4th finished run is a full sweep.
FH="$WORK/focushome"; python3 "$CR/selftest/build.py" "$FH" >/dev/null
for i in $(seq -w 1 40); do echo "# fx $i" >"$FH/agents/bin/fx-$i"; done
fcr() { CR_HOME="$FH" cr "$@"; }
T0=$(( $(date +%s) - 86400 ))
done_run() { printf '{"found":0,"items":[]}\n' >"$(dirname "$1")/result.json"; touch -d "@$T0" "$1"; }
fa="$(fcr prep 2>/dev/null)"; s0="$(jq -c '[.areas[].sweep] | unique' "$fa")"; done_run "$fa"
find "$FH/agents" "$FH/.claude" "$FH/agent-work/code-review" -type f -exec touch -d "@$((T0 - 100))" {} +
touch -d "@$((T0 + 100))" "$FH/agents/bin/log-size"
all="$(cd "$FH" && jq -r '.areas[].paths[]' "$fa" | sed "s|^$FH/||" | xargs find | while read -r p; do [ -f "$p" ] && [ ! -L "$p" ] && echo "$FH/$p"; done | sort)"
reads=""; sw=""; rot=""
for k in 0 1 2 3; do
  fa="$(fcr prep 2>/dev/null)"; sw="$sw$(jq -c '[.areas[].sweep] | unique | .[0]' "$fa") "
  if [ "$(jq '.areas[0].sweep' "$fa")" = true ]; then reads="$reads$all"$'\n'
  else reads="$reads$(jq -r '.areas[].focus[]' "$fa")"$'\n'
    rot="$rot$(jq -r '.areas[].focus[]' "$fa" | grep -vx "$FH/agents/bin/log-size")"$'\n'
    [ "$(jq -r '.areas[0].focus[0]' "$fa")" = "$FH/agents/bin/log-size" ] || sw="$sw(log-size not first) "
  fi
  [ $k = 0 ] && fa0="$fa"; done_run "$fa"
done

t "focus: no history → sweep; then 3 focused runs, the 4th a full sweep"
[ "$s0" = '[true]' ] && [ "$sw" = "false false false true " ] && [ "$(jq -r '.focus.since' "$fa0")" != "" ] && ok || no "s0=$s0 sweeps=$sw"

t "focus: the changed file leads every focused list; quarters disjoint; 4 runs cover every file"
nall=$(grep -c . <<<"$all")
{ [ "$(grep . <<<"$rot" | sort | uniq -d | wc -l)" = 0 ] && [ "$(grep -c . <<<"$rot")" -gt 0 ] &&
  [ "$(grep . <<<"$reads" | sort -u | grep -c .)" = "$nall" ] && [ "$(jq '[.areas[].focus[]] | length' "$fa0")" -lt "$nall" ] &&
  [ "$(jq '.areas[0].files' "$fa0")" -gt 40 ]; } && ok || no "rot dups=$(grep . <<<"$rot" | sort | uniq -d | wc -l) reads=$(grep . <<<"$reads" | sort -u | grep -c .)/$nall"

t "swarm: a focused area lists FOCUS in its lanes; an empty focused area gets no lanes"
jq '.areas[1].focus = [] | .areas[1].sweep = false | .areas[0].sweep = false' "$fa0" >"$WORK/focus-args.json"
fmock="$(node "$BIN/tests/fixtures/code-review/swarm-mock.mjs" "$CR/swarm.js" "$WORK/focus-args.json" 2>>"$WORK/mock.err")"
nl=$(jq '.areas | length' "$fa0")
{ [ "$(jq '.res.lanes' <<<"$fmock")" = $(( (nl - 1) * 5 )) ] &&
  ! jq -e --arg k "$(jq -r '.areas[1].key' "$fa0")" 'any(.calls[]; startswith("review:" + $k + ":"))' <<<"$fmock" >/dev/null &&
  grep -q 'FOCUS: read only these' "$CR/swarm.js"; } && ok || no "lanes=$(jq '.res.lanes' <<<"$fmock") nl=$nl"
}
netproxy_checks() {
t "netproxy serve: a live socket is never replaced, a dead one is"
ND="$(mktemp -d)"; NP="$BIN/code-review-netproxy"
python3 "$NP" serve "$ND/p.sock" 2>/dev/null & s1=$!
timeout 5 wait-for --every 0.05 --until "[ -S '$ND/p.sock' ]" >/dev/null
timeout 5 python3 "$NP" serve "$ND/p.sock" 2>/dev/null; r2=$?
alive="$(python3 -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); s.sendall(b"CONNECT x.invalid:1 HTTP/1.1\r\n\r\n"); print(s.recv(12).decode())' "$ND/p.sock" 2>&1)"
kill "$s1" 2>/dev/null; wait "$s1" 2>/dev/null
timeout 1 python3 "$NP" serve "$ND/p.sock" 2>/dev/null; r3=$?
rm -rf "$ND"
[ "$r2" = 1 ] && [ "$alive" = "HTTP/1.1 403" ] && [ "$r3" = 124 ] && ok || no "second serve rc=$r2 first=$alive dead-replace rc=$r3"
}
roster_checks() {
unset CR_HOME CR_DATE
# Roster and kill switch on shims (the pattern of agents-stop.test.sh): nothing real is stopped or started.
F="$WORK/fleet"; FB="$F/agents/bin"; mkdir -p "$FB" "$F/agents/KB" "$F/agents/code-review"
ln -s "$BIN/env.sh" "$FB/env.sh"; ln -s "$BIN/fleetlib.sh" "$FB/fleetlib.sh"; cp -r "$BIN/guards" "$FB/guards"
cp "$CR/BRIEF.md" "$F/agents/code-review/BRIEF.md"; : >"$F/config.env"
if [ -r "$ROOT/KB/orchestrator.md" ]; then sed -n '/^| Agent | Unit/,/^$/p' "$ROOT/KB/orchestrator.md"
else printf '| Agent | Unit |\n|---|---|\n| code-review | `agent@code-review` |\n'; fi >"$F/agents/KB/orchestrator.md"
CALLS="$F/calls.log"; : >"$CALLS"
cat >"$FB/systemctl" <<'EOF'
#!/bin/sh
echo "systemctl $*" >>"$CALLS"
case "$*" in
  *list-units*agent@*.service*) echo "agent@code-review.service loaded active running agent code-review" ;;
  *list-units*agent@*.timer*) echo "agent@code-review.timer loaded active waiting" ;;
  *is-active*agent@code-review*) echo active ;;
  *is-active*) echo inactive ;;
esac
exit 0
EOF
for c in notify-owner claude; do printf '#!/bin/sh\necho "%s $*" >>"$CALLS"\n' "$c" >"$FB/$c"; done
chmod +x "$FB/systemctl" "$FB/notify-owner" "$FB/claude"
frun() { HOME="$F" HARNESS_HOME="$F/agents" HARNESS_CONFIG="$F/config.env" HARNESS_AGENT="" CALLS="$CALLS" \
         PATH="$FB:/usr/bin:/bin" bash "$BIN/$1"; }
resolved="$(HOME="$F" HARNESS_HOME="$F/agents" HARNESS_CONFIG="$F/config.env" PATH=/usr/bin:/bin \
  bash -c '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; command -v systemctl; command -v notify-owner')"

t "kill switch selftest: the shims, not the real tools, are on PATH"
[ "$resolved" = "$(printf '%s\n%s' "$FB/guards/systemctl" "$FB/notify-owner")" ] && [ -x "$FB/systemctl" ] && ok || { no "$resolved"; echo aborting; exit 1; }

t "agents-stop stops agent@code-review service and timer"
frun agents-stop >/dev/null 2>&1
grep -q 'stop agent@code-review.service' "$CALLS" && grep -q 'stop agent@code-review.timer' "$CALLS" && ok || no "$(cat "$CALLS")"

t "agents-start re-enables agent@code-review.timer from KB/orchestrator.md"
: >"$CALLS"; frun agents-start >/dev/null 2>&1
grep -q '^systemctl --user enable --now agent@code-review.timer$' "$CALLS" && ok || no "$(grep enable "$CALLS")"

t "agent.env: Sat 03:00 schedule valid, Workflow tool, sandbox wrap with --post, unit timeout > TIMEOUT"
( . "$CR/agent.env"; systemd-analyze calendar "$SCHEDULE" >/dev/null 2>&1 && [ "$SCHEDULE" = "Sat *-*-* 03:00" ] &&
  case ",$AGENT_TOOLS," in *,Workflow,*) true ;; *) false ;; esac && [ "$AGENT_WRAP" = "code-review-sandbox --post --" ] &&
  [ "$UNIT_TIMEOUT" -gt "$TIMEOUT" ] ) && ok || no "agent.env"

t "agent.env: headless claude waits for the swarm (bg ceiling > 1 h, < TIMEOUT)"
( . "$CR/agent.env"; v=$(bash -c 'echo "${CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS:-}"')
  [ -n "$v" ] && [ "$v" -gt 3600000 ] && [ "$v" -lt $((TIMEOUT * 1000)) ] ) && ok || no "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS not exported in range"
}
# Each block runs in a background subshell with its own counters; join waits, prints its output in place, adds its counts.
bg() { ( n=0; fail=0; "$1"; echo "$n $fail" >"$WORK/$1.counts" ) >"$WORK/$1.out" 2>&1 & eval "pid_$1=$!"; }
join() {
  eval "wait \"\$pid_$1\""; cat "$WORK/$1.out"
  read -r sn sf <"$WORK/$1.counts" 2>/dev/null || { sn=0; sf=1; echo "code-review: $1 block died"; }
  n=$((n + sn)); [ "$sf" = 0 ] || fail=1
}
# `cr` without an interpreter start per case: one warm Python (imports done, the CLI compiled once) forks a child per
# call; the child takes the caller's environ, cwd, stdout and stderr (/proc/<caller>), runs the CLI and hands back its rc.
read -r -d '' CRD_PY <<'PY'
import argparse, ast, importlib, os, signal, sys, traceback
CR = sys.argv[1]
BIN = os.path.dirname(os.path.realpath(CR))
sys.path[:0] = [os.path.join(BIN, '..', 'lib'), BIN]
SRC = open(CR).read()
CODE = compile(SRC, CR, 'exec')
LIB = os.path.join(BIN, '..', 'lib', 'code_review')
for f in [CR] + [os.path.join(LIB, x) for x in sorted(os.listdir(LIB)) if x.endswith('.py')]:
    for n in ast.parse(open(f).read()).body:  # code_review reads CR_HOME/CR_DATE at import: each child imports it fresh
        for m in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and not n.level else []:
            m.startswith('code_review') or importlib.import_module(m)
argparse.ArgumentParser().parse_args([])
signal.signal(signal.SIGCHLD, signal.SIG_IGN)
for line in sys.stdin:
    q, pid = line.split()
    if os.fork():
        continue
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    try:
        os.chdir(f'/proc/{pid}/cwd')
        os.environb.clear()
        os.environb.update(kv.split(b'=', 1) for kv in open(q + '.env', 'rb').read().split(b'\0') if b'=' in kv)
        sys.argv = [CR] + [os.fsdecode(a) for a in open(q + '.argv', 'rb').read().split(b'\0')[:-1]]
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
        for fd in (1, 2):
            os.dup2(os.open(f'/proc/{pid}/fd/{fd}', os.O_WRONLY | os.O_APPEND), fd)
        exec(CODE, {'__name__': '__main__', '__file__': CR})
        rc = 0
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 0 if e.code is None else print(e.code, file=sys.stderr) or 1
    except BaseException:
        traceback.print_exc()
        rc = 1
    sys.stdout.flush()
    sys.stderr.flush()
    with open(q + '.rc', 'w') as f:
        f.write(f'{rc}\n')
    os._exit(0)
PY
exec 6> >(python3 -c "$CRD_PY" "$BIN/code-review")  # the driver reads until this shell, its last writer, is gone
CRD=$!
trap 'kill "$CRD" 2>/dev/null; rm -rf "$WORK"; [ -n "$SBX" ] && rm -rf "$SBX"' EXIT
crn=0
cr() {
  local q="$WORK/crq.$BASHPID.$((crn += 1))" rc fd
  env -0 >"$q.env"; : >"$q.argv"; (($#)) && printf '%s\0' "$@" >"$q.argv"; mkfifo "$q.rc"
  exec {fd}<>"$q.rc"  # read-write: the open never blocks, so a dead driver or child ends in the read timeout
  if ! kill -0 "$CRD" 2>/dev/null; then rc=97; echo "cr $1: the cr driver is gone" >&2
  elif ! { echo "$q $BASHPID" >&6; read -r -t 120 rc <&"$fd"; }; then rc=98; echo "cr $1: no exit code in 120 s (driver or child died)" >&2; fi
  exec {fd}<&-; rm -f "$q.env" "$q.argv" "$q.rc"
  return "$rc"
}

SBX="$CR/state/selftest/test-$$"; mkdir -p "$SBX"
for b in sandbox_checks focus_checks netproxy_checks roster_checks; do bg "$b"; done

python3 "$CR/selftest/build.py" "$WORK/home" >/dev/null
H="$WORK/home"; export CR_HOME="$H" CR_DATE=2026-09-26

t "policy: bin edit, backups/research/containment forbidden, harness review-only"
got="$(cr policy "$H/agents/bin/x" "$H/agents/backups/x" "$H/agent-work/backups/x" "$H/agent-work/research/x" "$H/moodle-harness/x" "$H/CLAUDE.md" \
  "$H/agents/bin/code-review-sandbox" "$H/agents/bin/guards/git" "$H/agents/.git/index" "$H/agent-work/toolsmith/BACKLOG.md" | cut -f1 | tr '\n' ' ')"
[ "$got" = "edit forbidden forbidden forbidden review-only forbidden forbidden forbidden forbidden edit " ] && ok || no "$got"

t "policy: owner-go paths (units, hooks, installer, guards) review-only"
got="$(cr policy "$H/agents/units/x.timer" "$H/agents/hooks/x" "$H/agents/install.sh" "$H/agents/uninstall.sh" \
  "$H/agents/git-guard/x" "$H/agents/bin/work-repo-guard" "$H/agents/bin/protected" "$H/agents/bin/protectedlib.py" \
  "$H/agents/toolsmith/BRIEF.md" "$H/agents/bin/protected-x" | cut -f1 | tr '\n' ' ')"
[ "$got" = "review-only review-only review-only review-only review-only review-only review-only review-only review-only edit " ] && ok || no "$got"

t "usage: 0 uses of old-sweeper, >0 of disk-report, coverage >= 28 d"
u="$(cr usage old-sweeper disk-report)"
[ "$(jq '.names["old-sweeper"].uses' <<<"$u")" = 0 ] && [ "$(jq '.names["disk-report"].uses > 0' <<<"$u")" = true ] &&
  [ "$(jq '.coverage_days >= 28' <<<"$u")" = true ] && ok || no "$u"

t "retire: no --why (low use is never a reason) → kept, rc 4"
out="$(cr retire "$H/agents/bin/old-sweeper" --check)"; rc=$?
[ "$rc" = 4 ] && grep -q -- '--why must be one of' <<<"$out" && ok || no "rc=$rc $out"

t "retire: a referenced tool is kept whatever the reason (rc 4)"
out="$(cr retire "$H/agents/bin/disk-report" --why obsolete)"; rc=$?
[ "$rc" = 4 ] && [ -f "$H/agents/bin/disk-report" ] && grep -q 'reference' <<<"$out" && ! grep -q 'use(s)' <<<"$out" && ok || no "rc=$rc $out"

t "retire: duplicate needs an installed --by and a non-empty --proof"
out="$(cr retire "$H/agents/bin/old-sweeper" --why duplicate --by no-such-tool --check)"; rc=$?
[ "$rc" = 4 ] && grep -q 'not installed' <<<"$out" && grep -q -- '--proof' <<<"$out" && ok || no "rc=$rc $out"

t "retire: moves to backups/retired/<date>/ with the reason, restore line works"
out="$(cr retire "$H/agents/bin/old-sweeper" --id F09 --why obsolete)"; rc=$?
line="$(cut -f3 "$H/agent-work/backups/retired/2026-09-26/MANIFEST.tsv" 2>/dev/null)"
{ [ "$rc" = 0 ] && [ ! -e "$H/agents/bin/old-sweeper" ] && [ -f "$H/agent-work/backups/retired/2026-09-26/agents/bin/old-sweeper" ] &&
  [ "$(cut -f4 "$H/agent-work/backups/retired/2026-09-26/MANIFEST.tsv")" = obsolete ] && ! ls "$H/agents/bin" | grep -q cr-retiring &&
  eval "$line" && [ -x "$H/agents/bin/old-sweeper" ]; } && ok || no "rc=$rc $out / $line"

t "claim: absolute, relative and extension-less rows all block (rc 3)"
printf -- '- T99 · %s/agents/bin/log-size · 2026-09-26\n- T77 · KB/guides/INDEX (one line), bin/disk-report · 2026-09-26\n- T74-other · bin/orbit-lite · 2026-09-26\n' "$H" >>"$H/agents/FILE-CLAIMS.md"
r=""; for p in bin/log-size KB/guides/INDEX.md bin/disk-report bin/orbit-lite; do cr claim F01 "$H/agents/$p" >/dev/null 2>&1; r="$r$? "; done
[ "$r" = "3 3 3 3 " ] && ok || no "$r"
sed -i '/^- T99 ·/d; /^- T77 ·/d; /^- T74-other ·/d' "$H/agents/FILE-CLAIMS.md"

t "claim: own claim added and dropped; 10 parallel pairs on one file → 1 winner each"
cr claim F02 "$H/agents/bin/orbit-lite" >/dev/null; rc2=$?
has=$(grep -c '^- code-review-F02 ·' "$H/agents/FILE-CLAIMS.md"); cr unclaim F02 >/dev/null
race=""; for i in $(seq 10); do
  cr claim "A$i" "$H/agents/bin/log-size" >/dev/null 2>&1 & pa=$!; cr claim "B$i" "$H/agents/bin/log-size" >/dev/null 2>&1 & wait "$pa" $!
  race="$race$(grep -cE "^- code-review-(A|B)$i ·" "$H/agents/FILE-CLAIMS.md")"
  cr unclaim "A$i" >/dev/null; cr unclaim "B$i" >/dev/null
done
[ "$rc2" = 0 ] && [ "$has" = 1 ] && ! grep -q 'code-review-F02' "$H/agents/FILE-CLAIMS.md" && [ "$race" = 1111111111 ] && ok || no "rc2=$rc2 has=$has race=$race"

export CR_RUN=2026-09-26-030000
B1="$H/agent-work/backups/code-review/$CR_RUN"
t "backup/restore: content back, what the fix created is moved to displaced/, never deleted"
before="$(sha256sum <"$H/agents/bin/log-size")"
cr backup F03 "$H/agents/bin/log-size" "$H/agents/bin/sizelib.py" >/dev/null
echo '# changed' >>"$H/agents/bin/log-size"; echo 'x=1' >"$H/agents/bin/sizelib.py"
cr restore "$CR_RUN" F03 >/dev/null
{ [ "$(sha256sum <"$H/agents/bin/log-size")" = "$before" ] && [ ! -e "$H/agents/bin/sizelib.py" ] &&
  [ "$(cat "$B1/F03/displaced/agents/bin/sizelib.py")" = x=1 ] && grep -q '# changed' "$B1/F03/displaced/agents/bin/log-size" &&
  [ -f "$B1/F03/RESTORED" ]; } && ok || no "not restored"

t "backup: a same-id rerun gets its own run; restore touches only its run"
echo '# run1 fix' >>"$H/agents/bin/log-size"
CR_RUN=2026-09-26-040000 cr backup F03 "$H/agents/bin/log-size" >/dev/null; r1=$?
echo '# run2 broken' >>"$H/agents/bin/log-size"
CR_RUN=2026-09-26-040000 cr restore 2026-09-26-040000 F03 >/dev/null
cr restore "$CR_RUN" F03 >/dev/null 2>&1; r2=$?
{ [ "$r1" = 0 ] && grep -q '# run1 fix' "$H/agents/bin/log-size" && ! grep -q 'run2 broken' "$H/agents/bin/log-size" && [ "$r2" = 2 ]; } && ok || no "r1=$r1 r2=$r2"
sed -i '/# run1 fix/d' "$H/agents/bin/log-size"

t "backup: dir restore keeps a file written after the backup (displaced/)"
mkdir -p "$H/agents/bin/lib"; echo a >"$H/agents/bin/lib/a.py"
cr backup F04 "$H/agents/bin/lib" >/dev/null; echo b >"$H/agents/bin/lib/new.py"; echo z >"$H/agents/bin/lib/a.py"
cr restore "$CR_RUN" F04 >/dev/null
{ [ "$(cat "$H/agents/bin/lib/a.py")" = a ] && [ ! -e "$H/agents/bin/lib/new.py" ] && [ -f "$B1/F04/displaced/agents/bin/lib/new.py" ]; } && ok || no "dir restore"
rm -rf "$H/agents/bin/lib"

t "backup: refuses forbidden paths, an area root and anything above it"
r=""; for p in agents/secrets/x agents/bin agents .claude/skills; do cr backup F05 "$H/$p" >/dev/null 2>&1; r="$r$? "; done
[ "$r" = "3 3 3 3 " ] && ok || no "$r"

t "tests: a regression and a deletion are not verified (rc 5); a clean change is"
cr backup F06 "$H/agents/bin/disk-report" >/dev/null; cr tests F06 before >/dev/null
cp -p "$H/agents/bin/disk-report" "$WORK/dr"; printf '#!/bin/sh\nexit 3\n' >"$H/agents/bin/disk-report"
cr tests F06 after >/dev/null; r1=$?; cr restore "$CR_RUN" F06 >/dev/null
cr backup F07 "$H/agents/bin/log-size" >/dev/null; cr tests F07 before >/dev/null
mv "$H/agents/bin/log-size" "$WORK/ls"; out="$(cr tests F07 after)"; r2=$?; mv "$WORK/ls" "$H/agents/bin/log-size"
cr backup F08 "$H/agents/KB/guides/disk-report.md" >/dev/null; cr tests F08 before >/dev/null
echo 'Note.' >>"$H/agents/KB/guides/disk-report.md"; cr tests F08 after >/dev/null; r3=$?
{ [ "$r1" = 5 ] && [ "$r2" = 5 ] && grep -q 'deleted agents/bin/log-size' <<<"$out" && [ "$r3" = 0 ] &&
  [ -f "$B1/F08/VERIFIED" ] && [ ! -f "$B1/F06/VERIFIED" ] && cmp -s "$WORK/dr" "$H/agents/bin/disk-report"; } && ok || no "r1=$r1 r2=$r2 r3=$r3 $out"

t "lint: fixture skills and guides pass; a dangling INDEX slug fails"
cr lint skills >/dev/null && cr lint guides >/dev/null; r1=$?
echo '- ghost — nothing · triggers: x' >>"$H/agents/KB/guides/INDEX.md"; cr lint guides >/dev/null; r2=$?
sed -i '/^- ghost —/d' "$H/agents/KB/guides/INDEX.md"
[ "$r1" = 0 ] && [ "$r2" = 1 ] && ok || no "r1=$r1 r2=$r2"

t "refs: skip dirs are matched below HOME, so a fixture under state/ still sees refs"
mkdir -p "$WORK/state/fx"; cp -a "$H" "$WORK/state/fx/h"
mkdir -p "$WORK/state/fx/h/.config/systemd/user"; echo 'ExecStart=%h/agents/bin/old-sweeper' >"$WORK/state/fx/h/.config/systemd/user/sweep.service"
out="$(CR_HOME="$WORK/state/fx/h" cr refs "$WORK/state/fx/h/agents/bin/old-sweeper")"
grep -q '^.config/systemd/user/sweep.service:1$' <<<"$out" && ok || no "$out"
rm -rf "$WORK/state"

t "queue-new: reserves CR-001 with the improve-gate header"
q="$(cr queue-new 'demo item')"
{ [ "$(basename "$q")" = CR-001.md ] && head -1 "$q" | grep -q '^# CR-001 — demo item' && grep -q '^class: owner-go' "$q"; } && ok || no "$q"
rm -f "$q"

unset CR_RUN
t "prep: run id, args.json with fixture areas, 5 lenses, deferred comes back"
args="$(cr prep 2>/dev/null)"; RUN="$(cat "$H/agents/code-review/state/current-run")"
{ [ "$(jq -r '.mode' "$args")" = fixture ] && [ "$(jq -c '[.areas[].key]' "$args")" = '["bin","skills","guides"]' ] &&
  [ "$(jq '.lenses|length' "$args")" = 5 ] && [ "$(jq -r '.run' "$args")" = "$RUN" ] && [[ "$RUN" == 2026-09-26-* ]] &&
  [ "$(jq '.skip_verdicts | index("deferred")' "$args")" = null ] && [ "$(jq -c '.areas[1].tests' "$args")" = '["code-review lint skills"]' ]; } &&
  ok || no "$(jq -c . "$args" | head -c 300)"

# TSP-074: prep hands the swarm a path (args.js), not the args object; the Workflow payload stays under 1 KB.
BH="$WORK/big"; python3 "$CR/selftest/build.py" "$BH" >/dev/null
mkdir -p "$BH/agents/bin/many" "$BH/agents/bin/.ruff_cache/0.5"; : >"$BH/agents/bin/.ruff_cache/0.5/cache"
for i in $(seq 500); do : >"$BH/agents/bin/many/f$i"; done
python3 - "$BH/agents/code-review/state/seen.jsonl" <<'EOF'
import json, sys
v = ['refuted', 'fixed', 'deferred', 'queued', 'reported', 'unverified']
with open(sys.argv[1], 'a') as fh:
    for i in range(600):
        fh.write(json.dumps({'key': f'/h/agents/bin/t{i}|bug|main', 'date': '2026-11-28', 'run': 'r', 'verdict': v[i % 6],
                             'title': f'finding {i} about a tool that misbehaves', 'file': f'/h/agents/bin/t{i}'}) + '\n')
EOF
: >"$WORK/big.mark"
t "prep (600 seen, 500 changed): Workflow payload < 1 KB, args.js = args.json"
bargs="$(CR_HOME="$BH" cr prep 2>"$WORK/big.err")"; rc=$?
wf="$(sed -n 's/^workflow: //p' "$WORK/big.err")"
same="$(node -e 'const fs = require("fs"); const [js, j] = process.argv.slice(1)
  const a = new Function(fs.readFileSync(js, "utf8").replace(/^export const meta/m, "const meta"))()
  console.log(JSON.stringify(a) === JSON.stringify(JSON.parse(fs.readFileSync(j, "utf8"))))' \
  "$(jq -r '.args.args_path' <<<"$wf" 2>/dev/null)" "$bargs" 2>&1)"
{ [ "$rc" = 0 ] && [ -n "$wf" ] && [ "${#wf}" -lt 1024 ] && [[ "$(jq -r '.scriptPath' <<<"$wf")" == */code-review/swarm.js ]] &&
  [ "$same" = true ]; } && ok || no "rc=$rc wf=${wf:0:200} same=${same:0:200}"

t "prep: seen only skip verdicts, no dates; cache dirs out of the focus"
{ [ "$(jq '[.seen[] | select(.verdict as $v | $sv | index($v) | not)] | length' --argjson sv "$(jq -c .skip_verdicts "$bargs")" "$bargs")" = 0 ] &&
  [ "$(jq '.seen | length' "$bargs")" -ge 300 ] && [ "$(jq '[.seen[] | select(has("date"))] | length' "$bargs")" = 0 ] &&
  [ "$(jq '[.areas[].focus[] | select(test("ruff_cache"))] | length' "$bargs")" = 0 ] && [ "$(jq '.areas[0].changed >= 500' "$bargs")" = true ]; } &&
  ok || no "seen=$(jq '.seen | length' "$bargs") $(jq -c '.seen[0]' "$bargs")"

t "prep (selftest): only its run dir and current-run written in the fixture"
w="$(find "$BH" -newer "$WORK/big.mark" -type f | sed "s|^$BH/||" | LC_ALL=C sort | tr '\n' ' ')"
rd="$(jq -r '.run_dir' "$bargs" | sed "s|^$BH/||")"
[ "$w" = "$rd/args.js $rd/args.json agents/code-review/state/current-run " ] && ok || no "$w"

t "swarm: args_path loads the args through workflow(); same result as inline"
MOCK="$BIN/tests/fixtures/code-review/swarm-mock.mjs"
printf '{"args_path": "%s"}\n' "${bargs%.json}.js" >"$WORK/byref.json"
m1="$(node "$MOCK" "$CR/swarm.js" "$bargs" 2>>"$WORK/mock.err" | jq -c '[.res, (.calls | sort)]')"
m2="$(node "$MOCK" "$CR/swarm.js" "$WORK/byref.json" 2>>"$WORK/mock.err" | jq -c '[.res, (.calls | sort)]')"
{ [ -n "$m1" ] && [ "$m1" = "$m2" ] && [ "$(jq '.[0].lanes' <<<"$m2")" -gt 0 ]; } && ok || no "m2=${m2:0:200} $(tail -2 "$WORK/mock.err")"

# TSP-074: deliver --since: a run whose swarm did not run pushes high once and exits 1.
DH="$WORK/dlv"; python3 "$CR/selftest/build.py" "$DH" >/dev/null
dnl="$DH/agents/code-review/state/outbox/notify.log"
dcase() {  # $1 result.json, $2 session seconds → rc:pushes:start of the push
  CR_HOME="$DH" cr prep >/dev/null 2>&1; local run rc; run="$(cat "$DH/agents/code-review/state/current-run")"
  printf '%s\n' "$1" >"$DH/agent-work/code-review/runs/$run/result.json"; rm -f "$dnl"
  CR_HOME="$DH" cr finish >/dev/null; CR_HOME="$DH" cr deliver --since "$(($(date +%s) - $2))" >/dev/null; rc=$?
  CR_HOME="$DH" cr deliver --since "$(($(date +%s) - $2))" >/dev/null
  echo "$rc:$(wc -l <"$dnl"):$(head -c 30 "$dnl")"
}
t "deliver --since: an error result with found 0 pushes high once, rc 1"
got="$(dcase '{"found": 0, "items": [], "error": "swarm not started: args too large"}' 4000)"
[[ "$got" == "1:1:[high] code-review: found 0"* ]] && ok || no "$got"

t "deliver --since: under 5 min pushes high, rc 1; a full run default, rc 0"
a="$(dcase '{"found": 0, "items": []}' 40)"; b="$(dcase '{"found": 0, "items": []}' 4000)"
[[ "$a" == "1:1:[high] code-review: found 0"* && "$b" == "0:1:code-review: found 0"* ]] && ok || no "short=$a full=$b"

# TSP-084: a session killed before the swarm returned still reports the verified fixes it kept, from the backups.
t "cleanup, swarm never returned: 2 verified + 1 unverified backup → fixed 2, rc 1"
CR_HOME="$DH" cr prep >/dev/null 2>&1; krun="$(cat "$DH/agents/code-review/state/current-run")"
KR="$DH/agent-work/code-review/runs/$krun"; KB="$DH/agent-work/backups/code-review/$krun"
if [[ "$KR" != "$WORK"/* || "$KB" != "$WORK"/* ]]; then no "run folder $KR outside the fixture"; else
  for f in log-size orbit-lite old-sweeper; do echo "# fix" >>"$DH/agents/bin/$f"; done
  CR_HOME="$DH" cr backup F01 "$DH/agents/bin/log-size" >/dev/null; : >"$KB/F01/VERIFIED"
  CR_HOME="$DH" cr backup F02 "$DH/agents/bin/orbit-lite" >/dev/null; : >"$KB/F02/VERIFIED"
  CR_HOME="$DH" cr backup F03 "$DH/agents/bin/old-sweeper" >/dev/null; rm -f "$dnl"
  CR_HOME="$DH" cr cleanup >/dev/null; CR_HOME="$DH" cr deliver --since "$(($(date +%s) - 4000))" >/dev/null; rc=$?
  kept='killed before the swarm returned: 2 fixes kept, files: agents/bin/log-size, agents/bin/orbit-lite'
  { [ "$rc" = 1 ] && grep -qx 'fixed 2' "$DH/agents/code-review/REPORT.md" && grep -qF "$kept" "$DH/agents/code-review/REPORT.md" &&
    grep -qF "$kept" "$KR/findings.md" && [ "$(grep -c '^- \*\*' "$KR/findings.md")" = 2 ] &&
    grep -q '^\[high\] .*fixed 2.*2 fixes kept' "$dnl" && [ "$(jq '.items | length' "$KR/result.json")" = 2 ] &&
    jq -e '.error | test("timeout or crash")' "$KR/result.json" >/dev/null; } &&
    ok || no "rc=$rc $(tr '\n' '|' <"$DH/agents/code-review/REPORT.md") $(cat "$dnl" 2>/dev/null)"
fi

# TSP-085: deliver commits each verified fix on a temp repo with a local bare remote; a hand-edited path is skipped.
t "deliver: 2 verified fixes + 1 hand edit → 2 commits, 1 skipped, 1 push"
GH="$WORK/git"; GA="$GH/agents"; python3 "$CR/selftest/build.py" "$GH" >/dev/null; real_head="$(git -C "$ROOT" rev-parse HEAD)"
git init -q --bare -b main "$GH/remote.git"
{ git -C "$GA" init -q -b main && git -C "$GA" config user.email fx@fixture.invalid && git -C "$GA" config user.name fixture &&
  git -C "$GA" add -A && git -C "$GA" commit -qm base && git -C "$GA" remote add origin "$GH/remote.git" &&
  git -C "$GA" push -q -u origin main; } >/dev/null 2>&1
printf '#!/bin/sh\necho push >>"%s"\n' "$GH/pushes" >"$GH/remote.git/hooks/post-receive"; chmod +x "$GH/remote.git/hooks/post-receive"
CR_HOME="$GH" cr prep >/dev/null 2>&1; grun="$(cat "$GA/code-review/state/current-run")"
GB="$GH/agent-work/backups/code-review/$grun"; GR="$GH/agent-work/code-review/runs/$grun"
CR_HOME="$GH" cr backup F01 "$GA/bin/log-size" >/dev/null; CR_HOME="$GH" cr backup F02 "$GA/bin/orbit-lite" "$GA/bin/disk-report" >/dev/null
for f in log-size orbit-lite disk-report; do echo "# fix" >>"$GA/bin/$f"; touch -d '-2 minutes' "$GA/bin/$f"; done
for f in F01 F02; do : >"$GB/$f/VERIFIED"; touch -d '-1 minute' "$GB/$f/VERIFIED"; done
echo '# hand edit' >>"$GA/bin/disk-report"; echo '# other work' >>"$GA/bin/old-sweeper"
printf '%s\n' '{"found":2,"items":[{"id":"F01","title":"log-size off by one","file":"agents/bin/log-size","kind":"bug","verdict":"confirmed","status":"fixed"},
{"id":"F02","title":"orbit-lite quoting","file":"agents/bin/orbit-lite","kind":"bug","verdict":"confirmed","status":"fixed"}]}' >"$GR/result.json"
CR_HOME="$GH" cr finish >/dev/null; CR_HOME="$GH" cr deliver >/dev/null; CR_HOME="$GH" cr finish >/dev/null; CR_HOME="$GH" cr deliver >/dev/null
subj="$(git -C "$GH/remote.git" log --format=%s main | tr '\n' '|')"
{ [ "$subj" = "code-review $grun F02: orbit-lite quoting|code-review $grun F01: log-size off by one|base|" ] &&
  [ "$(git -C "$GA" show --name-only --format= HEAD)" = bin/orbit-lite ] && [ "$(wc -l <"$GH/pushes")" = 1 ] &&
  [ "$(git -C "$GA" status --porcelain -- bin | tr '\n' '|')" = " M bin/disk-report| M bin/old-sweeper|" ] &&
  grep -qx 'committed 2 · skipped 1 (agents/bin/disk-report)' "$GA/code-review/REPORT.md" &&
  grep -q 'committed 2, skipped 1' "$GA/code-review/state/outbox/notify.log" &&
  case "$(git -C "$GA" remote get-url origin)" in "$GH"/*) true ;; *) false ;; esac &&
  ! git -C "$ROOT" log --format=%s "$real_head"..HEAD | grep -q "code-review $grun"; } &&
  ok || no "$subj pushes=$(cat "$GH/pushes" 2>/dev/null | wc -l) $(tr '\n' '|' <"$GA/code-review/REPORT.md")"

# swarm.js control flow with canned agents: dedup, seen-skip, refute, routing, per-area serial fixes.
mkdir -p "$H/moodle-harness/skills/x"
jq --arg h "$H" '.areas += [{key:"harness", paths:[$h+"/moodle-harness"], tests:[]}]' "$args" >"$WORK/args.json"
seenkey="$(printf '%s' "$H/agents/bin/log-size|bug|main" | tr 'A-Z' 'a-z')"
jq --arg k "$seenkey" --arg f "$H/agents/bin/log-size" '.seen = [{key:$k, verdict:"refuted", date:"2026-09-19", title:"old refuted claim", file:$f}]' "$WORK/args.json" >"$WORK/args2.json"
mock="$(node "$BIN/tests/fixtures/code-review/swarm-mock.mjs" "$CR/swarm.js" "$WORK/args2.json" 2>"$WORK/mock.err")"
res="$(jq -c '.res' <<<"$mock")"
st() { jq -r --arg t "$1" '[.items[] | select(.title == $t) | (.verdict + "/" + (.status // "-"))] | join(",")' <<<"$res"; }

t "swarm: 20 lanes; 11 unique, key-seen 1, reworded-seen 1, merged 1 → 8 distinct"
[ "$(jq '.lanes' <<<"$res")" = 20 ] && [ "$(jq '.unique' <<<"$res")" = 11 ] && [ "$(jq '.fresh' <<<"$res")" = 10 ] &&
  [ "$(jq '.found' <<<"$res")" = 8 ] && [ "$(jq '.merged' <<<"$res")" = 1 ] && ok || no "$(jq -c '{lanes,raw,unique,fresh,found}' <<<"$res") $(cat "$WORK/mock.err")"

t "swarm: 2 refuters per finding, the third only on a split or a removal (19 verify calls)"
[ "$(jq '[.calls[] | select(startswith("verify:"))] | length' <<<"$mock")" = 19 ] && ok || no "$(jq -c '.calls' <<<"$mock")"

t "swarm: a 1-1 split gets the third refuter, which decides; 2 agreeing votes decide alone"
id() { jq -r --arg t "$1" '.items[] | select(.title == $t) | .id' <<<"$res"; }
{ [ "$(jq -r '.items[] | select(.title == "harness skill typo") | .votes' <<<"$res")" = 2/3 ] &&
  jq -e --arg c "verify:$(id 'harness skill typo'):evidence" 'any(.calls[]; . == $c)' <<<"$mock" >/dev/null &&
  [ "$(jq -r '.items[] | select(.title == "walk is slow") | .votes' <<<"$res")" = 0/2 ] &&
  [ "$(jq -r '.items[] | select(.title == "label read before meta lands") | .votes' <<<"$res")" = 2/2 ] &&
  ! jq -e --arg c "verify:$(id 'walk is slow'):evidence" 'any(.calls[]; . == $c)' <<<"$mock" >/dev/null; } && ok || no "$(jq -c '[.items[] | {title, votes}]' <<<"$res")"

t "swarm: routing — fixes, retire first, bug on the retired tool deferred, valuable tool kept"
got="$(st 'label read before meta lands') $(st 'human_size copied') $(st '--json documented') $(st 'old-sweeper unused') $(st 'old-sweeper hides errors') $(st 'restore-config never used') $(st 'walk is slow') $(st 'harness skill typo')"
[ "$got" = "confirmed/fixed confirmed/fixed confirmed/fixed confirmed/retired confirmed/deferred refuted/- refuted/- confirmed/left" ] && ok || no "$got"

t "swarm: a removal needs 3/3; the valuable tool got 2/3 and no retire lane"
{ [ "$(jq -r '.items[] | select(.title == "restore-config never used") | .votes' <<<"$res")" = 2/3 ] &&
  ! jq -e '.calls[] | select(startswith("retire:")) | select(. != "retire:'"$(jq -r '.items[] | select(.title == "old-sweeper unused") | .id' <<<"$res")"'")' <<<"$mock" >/dev/null; } && ok || no "$(jq -c '.calls' <<<"$mock")"

t "swarm: the merged twin carries its keeper's verdict and is not verified"
{ [ "$(st 'guide label claim wrong')" = "confirmed/fixed" ] &&
  [ "$(jq -r '.items[] | select(.title == "guide label claim wrong") | .merged_into' <<<"$res")" != null ]; } && ok || no "$(st 'guide label claim wrong')"

t "swarm: fix lanes inside one area never overlap"
[ "$(jq '.maxBinLive' <<<"$mock")" = 1 ] && ok || no "max live in bin: $(jq '.maxBinLive' <<<"$mock")"

t "finish: an unverified 'fixed' is restored and deferred; 5 report lines; deliver pushes once"
: >"$H/agents/code-review/REPORT.md"
RD="$H/agent-work/code-review/runs/$RUN"; BR="$H/agent-work/backups/code-review/$RUN"
id() { jq -r --arg t "$1" '.items[] | select(.title == $t and (.merged_into|not)) | .id' <<<"$res"; }
for t_ in 'label read before meta lands' '--json documented'; do mkdir -p "$BR/$(id "$t_")"; : >"$BR/$(id "$t_")/VERIFIED"; done
D="$(id 'human_size copied')"; cr backup "$D" "$H/agents/bin/log-size" >/dev/null; echo '# unverified edit' >>"$H/agents/bin/log-size"
printf '%s\n' "$res" >"$RD/result.json"
cr finish >/dev/null; cr deliver >/dev/null
rep="$(tr '\n' '|' <"$H/agents/code-review/REPORT.md")"
{ [ "$rep" = "found 8|confirmed 6|fixed 2|retired 1|left 3 (deferred 1, left 1, unverified 1)|" ] &&
  ! grep -q 'unverified edit' "$H/agents/bin/log-size" &&
  [ "$(wc -l <"$H/agents/code-review/state/outbox/notify.log")" = 1 ] && [ -f "$H/agents/code-review/state/outbox/published.md" ] &&
  [ "$(grep -c '"verdict": "deferred"' "$H/agents/code-review/state/seen.jsonl")" = 2 ] &&
  grep -q '^## Fixed' "$RD/findings.md"; } && ok || no "$rep"

t "finish + deliver again for the same run: doc republished, no second push"
n0=$(wc -l <"$H/agents/code-review/state/outbox/notify.log")
cr finish >/dev/null; cr deliver >/dev/null; cr deliver >/dev/null
n1=$(wc -l <"$H/agents/code-review/state/outbox/notify.log")
[ $((n1 - n0)) = 0 ] && ok || no "pushes $((n1 - n0))"

t "cleanup: stale claims dropped, unverified backups restored (a retired item stays retired), timeout report"
cr prep >/dev/null 2>&1; RUN2="$(cat "$H/agents/code-review/state/current-run")"
cr claim F01 "$H/agents/bin/orbit-lite" >/dev/null; cr backup F01 "$H/agents/bin/orbit-lite" >/dev/null
echo '# half-applied' >>"$H/agents/bin/orbit-lite"
cr backup F03 "$H/agents/bin/old-sweeper" >/dev/null; cr tests F03 before >/dev/null
cr retire "$H/agents/bin/old-sweeper" --id F03 --why obsolete >/dev/null; vt="$(cr tests F03 after)"; rv=$?
rm -f "$H/agent-work/backups/code-review/$RUN2/F03/VERIFIED"
out="$(cr cleanup)"
{ ! grep -q '^- code-review-' "$H/agents/FILE-CLAIMS.md" && ! grep -q 'half-applied' "$H/agents/bin/orbit-lite" &&
  [ "$rv" = 0 ] && [ ! -e "$H/agents/bin/old-sweeper" ] &&
  grep -q '2 unverified backup(s) restored' <<<"$out" && grep -q 'timeout or crash' "$H/agent-work/code-review/runs/$RUN2/findings.md"; } && ok || no "rv=$rv $vt / $out"

t "redact: tokens and secret-looking values are masked in findings.md"
printf '%s\n' '{"found":1,"items":[{"id":"F01","key":"k","file":"x","kind":"bug","title":"leak","verdict":"confirmed","status":"left","note":"token=abcdef123456 and sk-ant-api03-XXXXYYYYZZZZ"}]}' >"$H/agent-work/code-review/runs/$RUN2/result.json"  # push-ready: test vector
cr finish >/dev/null
f="$H/agent-work/code-review/runs/$RUN2/findings.md"
! grep -q 'abcdef123456\|sk-ant-api03' "$f" && grep -q 'redacted' "$f" && ok || no "$(grep leak -A2 "$f")"

# T455: code-review reads the audit log through auditlib and redacts with the audit core; same fixture, same answer.
TOK='token=abcdef123456 ghp_ABCDEFGHIJKLMNOPqrst1234 Authorization: Bearer eyJhbGciOiJIUzI1NiJ9xyz'
AH="$WORK/audithome"; mkdir -p "$AH/agents/log"
python3 - "$AH/agents/log/actions.jsonl" "$TOK" <<'PY'
import datetime as dt, gzip, json, sys
p, tok = sys.argv[1:]
now = dt.datetime.now().astimezone()
row = lambda d, s: json.dumps({'ts': (now - dt.timedelta(days=d)).strftime('%Y-%m-%dT%H:%M:%S%z'), 'tool': 'Bash',
                               'summary': f'{s} {tok}'}) + '\n'
with gzip.open(p + '.1.gz', 'wt') as f:
    f.writelines([row(40, 'fx-tool'), row(30, 'fx-tool'), row(20, 'other'), row(12, 'fx-tool')])
with open(p, 'w') as f:
    f.writelines([row(5, 'fx-tool'), row(2, 'other'), 'not json\n', row(1, 'fx-tool')])
PY
t "audit: usage over live + .1.gz equals auditlib rotated_rows/row_stamp"
got="$(CR_HOME="$AH" cr usage fx-tool | jq -c '[.names["fx-tool"].uses, .names["fx-tool"].last, .coverage_days]')"
want="$(python3 - "$AH/agents/log/actions.jsonl" "$BIN" <<'PY'
import datetime as dt, json, sys, time
sys.path.insert(0, sys.argv[2])
from auditlib import rotated_rows, row_stamp
now = time.time(); cut = now - 28 * 86400
ts = [(row_stamp(r), 'fx-tool' in r['summary']) for r in rotated_rows(sys.argv[1], cut)]
hits = [t for t, hit in ts if hit]
print(json.dumps([sum(t >= cut for t in hits), dt.datetime.fromtimestamp(max(hits)).isoformat(timespec='seconds'),
                  round((now - min(t for t, _ in ts)) / 86400, 1)], separators=(',', ':')))
PY
)"
[ "$got" = "$want" ] && [ "$(jq '.[0]' <<<"$got")" = 3 ] && ok || no "code-review $got / auditlib $want"

t "redact: findings.md masks 3 token shapes exactly as hooks/audit-log redact()"
printf '{"found":1,"items":[{"id":"F01","key":"k","file":"x","kind":"bug","title":"leak","verdict":"confirmed","status":"left","note":"%s"}]}\n' "$TOK" >"$H/agent-work/code-review/runs/$RUN2/result.json"
cr finish >/dev/null
want="$(python3 - "$ROOT/hooks/audit-log.py" "$TOK" <<'PY'
import importlib.util, sys
s = importlib.util.spec_from_file_location('audit_log', sys.argv[1]); m = importlib.util.module_from_spec(s)
s.loader.exec_module(m); print(m.redact(sys.argv[2]))
PY
)"
grep -qF -- "$want" "$f" && [ "$(grep -o '<redacted>' <<<"$want" | wc -l)" = 3 ] && ! grep -q 'abcdef123456\|ghp_\|eyJhb' "$f" && ok ||
  no "want '$want' in: $(grep leak -A2 "$f")"

# Toolsmith lane (TSP-029): fixture BACKLOG.md and proposals in the fixture home only.
TS="$H/agent-work/toolsmith"; mkdir -p "$TS/proposals"
cat >"$TS/BACKLOG.md" <<'EOF'
| rank | id | title | class | status | metric before → target | sessions | score |
|---|---|---|---|---|---|---|---|
| 1 | TSP-101 | needs the owner | owner-go | proposed | x → y | 1 | 9 |
| 2 | TSP-102 | vetoed | auto-ok | hold | x → y | 1 | 9 |
| 3 | TSP-103 | open and scoped | auto-ok | proposed | x → y | 1 | 6 |
| 4 | TSP-104 | owner said go | auto-ok | go | x → y | 1 | 6 |
| - | TSP-000 | example (reference only) | auto-ok | proposed | x → y | 1 | - |
EOF
for i in 101 102 103 104 000; do printf '# TSP-%s\n\n## Success check\n- metric: m\n- measured by: `grep -c x f%s`\n' "$i" "$i" >"$TS/proposals/TSP-$i.md"; done

t "prep: toolsmith lane takes auto-ok go rows first, then proposed (not owner-go, hold, example)"
targs="$(cr prep 2>/dev/null)"; RUN3="$(cat "$H/agents/code-review/state/current-run")"
[ "$(jq -c '[.toolsmith_backlog[] | [.id, .status, .path, .accept]]' "$targs")" = "[[\"TSP-104\",\"go\",\"$TS/proposals/TSP-104.md\",\"\`grep -c x f104\`\"],[\"TSP-103\",\"proposed\",\"$TS/proposals/TSP-103.md\",\"\`grep -c x f103\`\"]]" ] &&
  ok || no "$(jq -c '.toolsmith_backlog' "$targs")"

t "swarm: one toolsmith lane per backlog item, result carries it as kind toolsmith"
tmock="$(node "$BIN/tests/fixtures/code-review/swarm-mock.mjs" "$CR/swarm.js" "$targs" 2>>"$WORK/mock.err")"
{ [ "$(jq -c '[.calls[] | select(startswith("toolsmith:"))]' <<<"$tmock")" = '["toolsmith:TSP-104","toolsmith:TSP-103"]' ] &&
  [ "$(jq -r '.res.items[] | select(.id == "TSP-103") | [.kind, .verdict, .status] | join("/")' <<<"$tmock")" = toolsmith/confirmed/fixed ]; } &&
  ok || no "$(jq -c '.calls' <<<"$tmock" | head -c 300)"

t "finish: toolsmith append + status flip kept; a changed earlier line is restored"
BR3="$H/agent-work/backups/code-review/$RUN3"
tsb() { cr backup "TSP-$1" "$TS/proposals/TSP-$1.md" "$TS/BACKLOG.md" >/dev/null; : >"$BR3/TSP-$1/VERIFIED"; }
tsb 103; printf '\n## Result\nlanded\n' >>"$TS/proposals/TSP-103.md"; sed -i 's/| auto-ok | proposed | x → y | 1 | 6 |/| auto-ok | measuring | x → y | 1 | 6 |/' "$TS/BACKLOG.md"
tsb 101; sed -i 's/^- metric: m$/- metric: rewritten/' "$TS/proposals/TSP-101.md"
jq -c '{found: 2, items: [.res.items[] | select(.id == "TSP-103")] + [.res.items[] | select(.id == "TSP-103") | .id = "TSP-101" | .key = "toolsmith|tsp-101"]}' \
  <<<"$tmock" >"$H/agent-work/code-review/runs/$RUN3/result.json"
cr finish >/dev/null
{ grep -q '^## Result' "$TS/proposals/TSP-103.md" && grep -q '| TSP-103 | open and scoped | auto-ok | measuring |' "$TS/BACKLOG.md" &&
  grep -q '^- metric: m$' "$TS/proposals/TSP-101.md" && [ -f "$BR3/TSP-101/RESTORED" ] && [ ! -f "$BR3/TSP-103/RESTORED" ] &&
  grep -q 'earlier lines of the proposal changed' "$H/agent-work/code-review/runs/$RUN3/findings.md"; } && ok ||
  no "$(grep -A1 TSP-10 "$H/agent-work/code-review/runs/$RUN3/findings.md" | head -c 400)"

t "snapshot/snapdiff: equal trees rc 0, one changed byte rc 1"
cr snapshot "$WORK/a.json" "$H/agents/bin" >/dev/null; cr snapshot "$WORK/b.json" "$H/agents/bin" >/dev/null
cr snapdiff "$WORK/a.json" "$WORK/b.json" >/dev/null; r1=$?
echo '#' >>"$H/agents/bin/disk-report"; cr snapshot "$WORK/c.json" "$H/agents/bin" >/dev/null
cr snapdiff "$WORK/a.json" "$WORK/c.json" >/dev/null; r2=$?
[ "$r1" = 0 ] && [ "$r2" = 1 ] && ok || no "r1=$r1 r2=$r2"

# T347-02: a refuter that fails is no vote; one retry; too few answers to decide → unverified, back next week.
mock="$(MOCK_NULL='walk is slow' MOCK_FLAKY='label read before meta lands' \
  node "$BIN/tests/fixtures/code-review/swarm-mock.mjs" "$CR/swarm.js" "$WORK/args2.json" 2>"$WORK/mock.err")"
res="$(jq -c '.res' <<<"$mock")"

t "swarm: null votes retried once (25 verify calls); 0 answers → unverified"
{ [ "$(jq '[.calls[] | select(startswith("verify:"))] | length' <<<"$mock")" = 25 ] &&
  [ "$(st 'walk is slow')" = "unverified/-" ] && [ "$(st 'label read before meta lands')" = "confirmed/fixed" ]; } &&
  ok || no "$(st 'walk is slow') $(st 'label read before meta lands') $(cat "$WORK/mock.err" | tail -3)"

t "finish: an unverified finding is recorded unverified, not refuted, and is not skipped"
cr prep >/dev/null 2>&1; RUN4="$(cat "$H/agents/code-review/state/current-run")"
printf '%s\n' "$res" >"$H/agent-work/code-review/runs/$RUN4/result.json"
cr finish >/dev/null
wk="$(jq -r '.items[] | select(.title == "walk is slow") | .key' <<<"$res")"
{ [ "$(jq -r --arg k "$wk" --arg r "$RUN4" 'select(.key == $k and .run == $r) | .verdict' "$H/agents/code-review/state/seen.jsonl")" = unverified ] &&
  [ "$(jq '.skip_verdicts | index("unverified")' "$(cr prep 2>/dev/null)")" = null ] &&
  grep -q '^## Unverified' "$H/agent-work/code-review/runs/$RUN4/findings.md"; } && ok ||
  no "$(grep -F "$wk" "$H/agents/code-review/state/seen.jsonl" | tail -1)"

# T2460: the ambient files a lane wrote to ambient.txt reach the report as one line; none or empty → no line.
t "finish: ambient.txt of 2 files → one 'red in the tree' line; empty or none → no line"
AMB="$H/agent-work/code-review/runs/$RUN4/ambient.txt"; rt() { cr finish --run "$RUN4" >/dev/null; grep -c '^red in the tree' "$H/agents/code-review/REPORT.md"; }
printf 'bin/tests/a.test.sh\nbin/tests/b.test.sh\n' >"$AMB"; two="$(rt)"; line="$(grep '^red in the tree' "$H/agents/code-review/REPORT.md")"
: >"$AMB"; empty="$(rt)"; rm -f "$AMB"; none="$(rt)"
{ [ "$two/$empty/$none" = 1/0/0 ] && [ "$line" = 'red in the tree (red without the fix too): bin/tests/a.test.sh, bin/tests/b.test.sh' ]; } &&
  ok || no "$two/$empty/$none $line"

join focus_checks

t "fail_lines: passing lines that name FAIL are not failures"
got="$(python3 - "$ROOT/lib/code_review/fixes.py" <<'EOF'
import ast, re, sys
fn = [n for n in ast.parse(open(sys.argv[1]).read()).body if isinstance(n, ast.FunctionDef) and n.name == 'fail_lines']
ns = {'re': re}; exec(compile(ast.Module(fn, []), 'code-review', 'exec'), ns)
print(len(ns['fail_lines']('ok   the FAIL row names both ids\nPASS x FAIL y\n  pass FAIL z\nOK   doctor FAIL row\n'
                           'not ok 3 FAIL z\nFAIL real\nTraceback (most recent call last):\n')))
EOF
)"
[ "$got" = 3 ] && ok || no "$got failing lines, want 3"

t "tests after: random tmp paths are not new; touched file real; outside file re-run"
cr backup F20 "$H/agents/bin/disk-report" >/dev/null
got="$(PYTHONPATH="$ROOT/lib" python3 - F20 2>/dev/null <<'EOF'
import argparse, json, os, sys
import code_review.fixes as fx
from code_review.common import BACKUPS, current_run
calls, boom = [], []
fx.subprocess.run = lambda *a, **k: boom.append(a)
BASE = ('$ bash agents/bin/tests/run.sh\nFAIL bin/tests/push-ready.test.sh 0.7\n--- bin/tests/push-ready.test.sh (failure lines, then the last 8)\n'
        '  | FAIL clean repo (rc 2: not a git repo: /tmp/fleet-tmp.%s/t.QJHs/tmp.%s/clean)\n'
        '  | FAIL copy: STARTED --user-data-dir /tmp/fleet-tmp.%s/profile-default --config c.js\n')
def case(extra, rerun_rc=0):
    logs = [(1, BASE % ('WC8oct', 'iQX5U0U1xi', 'WC8oct') + 'rc=1\n'), (1, BASE % ('zDKNMM', '2fYhlIeTEN', 'zDKNMM') + extra + 'rc=1\n')]
    del calls[:]
    def stub(cmds, timeout=1200):
        calls.append(cmds)
        return logs.pop(0) if logs else (rerun_rc, 'rerun\n')
    fx.run_tests = stub
    fx.cmd_tests(argparse.Namespace(id=sys.argv[1], phase='before'))
    try:
        fx.cmd_tests(argparse.Namespace(id=sys.argv[1], phase='after')); rc = 0
    except SystemExit as e:
        rc = e.code
    j = json.load(open(os.path.join(BACKUPS, current_run(), sys.argv[1], 'tests.after.json')))
    return [rc, len(j.get('new_real', '?')), len(j.get('flaky', '?')), j.get('masked'), [c[0].split()[-1] for c in calls[2:]]]
sys.stdout = sys.stderr
r = [case(''),
     case('--- bin/tests/disk-report.test.sh (failure lines, then the last 8)\n  | FAIL new break\n'),
     case('--- bin/tests/other.test.sh (failure lines, then the last 8)\n  | FAIL flaky thing\n'),
     case('--- bin/tests/other.test.sh (failure lines, then the last 8)\n  | FAIL flaky thing\n', 1)]
print(json.dumps(r + [len(boom)]), file=sys.__stdout__)
EOF
)"
want='[[0, 0, 0, 2, []], [5, 1, 0, 2, []], [0, 0, 1, 2, ["bin/tests/other.test.sh"]], [0, 0, 0, 2, ["bin/tests/other.test.sh", "bin/tests/other.test.sh"]], 0]'
[ "$got" = "$want" ] && ok || no "$got"

# TSP-078: an untouched file still red after the re-run runs once more on the pre-fix tree; red there too → ambient.
AH="$WORK/amb"; python3 "$CR/selftest/build.py" "$AH" >/dev/null
rm -f "$AH"/agents/bin/tests/*.test.sh; printf 'good\n' >"$AH/agents/bin/widget"; : >"$AH/agents/bin/tree-ok"
cat >"$AH/agents/bin/tests/run.sh" <<'EOF'
#!/usr/bin/env bash
only='*'; [ "${1:-}" = --only ] && only=$2
cd "$(dirname "$0")/../.." || exit 2; bad=0
for f in bin/tests/*.test.sh; do [[ $f == $only ]] || continue; out="$(bash "$f" 2>&1)" && continue
  bad=1; echo "FAIL $f 0.1"; echo "--- $f (failure lines, then the last 8)"; sed 's/^/  | /' <<<"$out"; done
exit $bad
EOF
echo '[ -f bin/tree-ok ] || { echo "FAIL tree broken by another agent"; exit 1; }  # also runs bin/widget' >"$AH/agents/bin/tests/tree.test.sh"
echo 'grep -q good bin/widget || { echo "FAIL widget lost good"; exit 1; }' >"$AH/agents/bin/tests/usage.test.sh"
ar() { CR_HOME="$AH" CR_RUN=2026-09-26-050000 cr "$@"; }
AB="$AH/agent-work/backups/code-review/2026-09-26-050000"
outside() { stat -c '%n %Y' "$HOME/agents/bin" "$HOME/agents/bin/tests" "$HOME/agent-work/backups/code-review" "$HOME/agent-work/code-review/runs" 2>&1; }
m0="$(outside)"

t "tests after: red with and without the fix → ambient, verified"
ar backup FA "$AH/agents/bin/widget" >/dev/null; ar tests FA before >/dev/null
rm "$AH/agents/bin/tree-ok"; printf 'good fixed\n' >"$AH/agents/bin/widget"; fixed="$(sha256sum <"$AH/agents/bin/widget")"
out="$(ar tests FA after)"; rc=$?; : >"$AH/agents/bin/tree-ok"; shaA="$(sha256sum <"$AH/agents/bin/widget")"
{ [ "$rc" = 0 ] && [ -f "$AB/FA/VERIFIED" ] && [ "$(jq -c '[(.new_real | length), (.ambient | length)]' "$AB/FA/tests.after.json")" = '[0,2]' ] &&
  grep -q 'ambient.*bin/tests/tree.test.sh' <<<"$out" &&
  [ "$(cat "$AH/agent-work/code-review/runs/2026-09-26-050000/ambient.txt" 2>/dev/null)" = bin/tests/tree.test.sh ]; } && ok || no "rc=$rc $out"

t "tests after: red only with the fix → new_real, rc 5"
ar backup FB "$AH/agents/bin/widget" >/dev/null; ar tests FB before >/dev/null
printf 'bad\n' >"$AH/agents/bin/widget"; broken="$(sha256sum <"$AH/agents/bin/widget")"
out="$(ar tests FB after)"; rc=$?
{ [ "$rc" = 5 ] && [ ! -f "$AB/FB/VERIFIED" ] && [ "$(jq -c '[(.new_real | length), (.ambient | length)]' "$AB/FB/tests.after.json")" = '[2,0]' ]; } &&
  ok || no "rc=$rc $out"

t "tests after: the without-fix swap leaves the fix byte-identical"
{ [ "$(sha256sum <"$AH/agents/bin/widget")" = "$broken" ] && [ "$shaA" = "$fixed" ] &&
  [ -z "$(find "$AH/agents/bin" -name '*.cr-*')" ] && [ "$(ls "$AH/agents/bin" | grep -c widget)" = 1 ]; } && ok || no "$(ls -a "$AH/agents/bin")"

t "tests after (selftest): no path outside the fixture root changed"
[ "$(outside)" = "$m0" ] && ok || no "$(diff <(echo "$m0") <(outside))"

# T2581: a call moved to the background by the 600 s Bash cap was started again and ran the whole suite twice.
t "tests: a second call while the same id+phase runs → rc 6, suite not run"
ar backup FC "$AH/agents/bin/widget" >/dev/null
exec 9>"$AB/FC/tests.before.lock"; flock 9
out="$(ar tests FC before 9>&- 2>&1)"; rc=$?
exec 9>&-
{ [ "$rc" = 6 ] && grep -q 'already running' <<<"$out" && [ ! -f "$AB/FC/tests.before.json" ]; } && ok || no "rc=$rc $out"

# T2584: a fix gate runs the suite files that cover the touched files (run.sh --only), not the whole suite.
SH="$WORK/sel"; python3 "$CR/selftest/build.py" "$SH" >/dev/null
rm -f "$SH"/agents/bin/tests/*.test.sh; printf 'good\n' >"$SH/agents/bin/widget"; printf 'x\n' >"$SH/agents/bin/lonely"
cat >"$SH/agents/bin/tests/run.sh" <<'EOF'
#!/usr/bin/env bash
only='*'; [ "${1:-}" = --only ] && only=$2
cd "$(dirname "$0")/../.." || exit 2; ok=0 n=0
for f in bin/tests/*.test.sh; do [[ $f == $only ]] || continue; n=$((n+1)); echo "$f" >>"$RAN"
  if out="$(bash "$f" 2>&1)"; then ok=$((ok+1)); echo "ok $f 0.1"; else echo "FAIL $f 0.1"; echo "--- $f (failure lines, then the last 8)"; sed 's/^/  | /' <<<"$out"; fi; done
[ $ok = $n ] && [ $n -gt 0 ] && { echo "PASS $ok/$n files in 0 s"; exit 0; }; echo "FAIL $ok/$n files in 0 s"; exit 1
EOF
echo 'grep -q good bin/widget || { echo "FAIL widget lost good"; exit 1; }' >"$SH/agents/bin/tests/widget.test.sh"
echo '# reads bin/widget too
grep -q o bin/widget || { echo "FAIL widget lost o"; exit 1; }' >"$SH/agents/bin/tests/usage.test.sh"
echo 'grep -q good bin/widgets 2>/dev/null; exit 0' >"$SH/agents/bin/tests/widgets-sibling.test.sh"
echo 'exit 0' >"$SH/agents/bin/tests/other.test.sh"
sr() { CR_HOME="$SH" CR_RUN=2026-09-26-060000 RAN="$WORK/ran" cr "$@"; }
SB="$SH/agent-work/backups/code-review/2026-09-26-060000"

t "tests: a fix runs only the files that test or name what it touched"
: >"$WORK/ran"; sr backup FS "$SH/agents/bin/widget" >/dev/null; out="$(sr tests FS before)"
ran="$(sort "$WORK/ran" | tr '\n' ' ')"
{ [ "$ran" = "bin/tests/usage.test.sh bin/tests/widget.test.sh " ] && [ "$(jq '.files' "$SB/FS/tests.before.json")" = 2 ] &&
  grep -q '2 test file' <<<"$out"; } && ok || no "ran: $ran / $out"

t "tests: a new failure in a selected file is still not verified (rc 5)"
printf 'bad\n' >"$SH/agents/bin/widget"; out="$(sr tests FS after)"; rc=$?; printf 'good\n' >"$SH/agents/bin/widget"
{ [ "$rc" = 5 ] && [ ! -f "$SB/FS/VERIFIED" ] && grep -q 'widget lost good' <<<"$out"; } && ok || no "rc=$rc $out"

t "tests: a touched file no test names falls back to its area's whole suite"
: >"$WORK/ran"; sr backup FL "$SH/agents/bin/lonely" >/dev/null; sr tests FL before >/dev/null
{ [ "$(wc -l <"$WORK/ran")" = 4 ] && [ "$(jq -c '.cmds' "$SB/FL/tests.before.json")" = '["bash agents/bin/tests/run.sh"]' ] &&
  [ "$(jq '.files' "$SB/FL/tests.before.json")" = 4 ]; } && ok || no "ran $(wc -l <"$WORK/ran"): $(cat "$SB/FL/tests.before.json")"

t "finish: the report names how many test files each verified fix ran"
sr tests FS after >/dev/null; RS="$SH/agent-work/code-review/runs/2026-09-26-060000"; mkdir -p "$RS"
echo '{"found":1,"items":[{"id":"FS","title":"w","file":"agents/bin/widget","kind":"bug","verdict":"confirmed","status":"fixed"}]}' >"$RS/result.json"
sr finish --run 2026-09-26-060000 >/dev/null
line="$(grep '^test files per fix' "$SH/agents/code-review/REPORT.md")"
[ "$line" = 'test files per fix: FS 2' ] && ok || no "$line / $(cat "$SH/agents/code-review/REPORT.md")"

join netproxy_checks

unset CR_HOME CR_DATE
join sandbox_checks

join roster_checks

[ $fail = 0 ] && echo "code-review.test.sh: $n/$n green" || echo "code-review.test.sh: FAILURES"
exit $fail
