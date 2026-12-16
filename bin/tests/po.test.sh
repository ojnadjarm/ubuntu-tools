#!/usr/bin/env bash
# T1412 product-owner agents: po-new, po-ask, po-run (queue, one run at a time), po-status, po-push (cap, pick buttons),
# po-picks (tap -> inbox, once), deploy-lock (second deployer waits and reads the new version).
# Fixture-only (FLEET §5.6): bwrap --unshare-net, a fake ntfy on 127.0.0.1, HARNESS_HOME in a temp dir, a fake agent-run
# (no LLM); the selftest proves no route out and that the real agents tree is read-only in the sandbox.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --unshare-net --setenv PO_SANDBOXED 1 \
    --setenv REAL_HOME "$REAL_HOME" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'kill "${SRV:-0}" 2>/dev/null; rm -rf "$WORK"' EXIT
export HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" AGENT_WORK="$WORK/agent-work" HARNESS_CONFIG=/dev/null PO_PAPERS="$WORK/agent-work/po"
mkdir -p "$HARNESS_HOME" "$AGENT_WORK/decisions" "$WORK/stubs"
cp -r "$BIN/../po-template" "$HARNESS_HOME/po-template"

# Fake agent-run: logs start/end, flags overlap, files current/ like a PO (unless $WORK/leave), may drop a new request.
cat >"$WORK/stubs/agent-run" <<'STUB'
#!/usr/bin/env bash
d="$HARNESS_HOME/$1"
mkdir "$WORK/running" 2>/dev/null || echo overlap >>"$WORK/runs.log"
echo "start $(ls "$d/current" | wc -l)" >>"$WORK/runs.log"; echo "$PO_BUDGET" >>"$WORK/budget.log"; echo "$CHAT_SEAT" >"$WORK/seat.log"; echo "$PO_RUN" >"$WORK/porun.log"
[ -e "$WORK/drop" ] && { rm -f "$WORK/drop"; po-ask fx "arrived mid-run" >/dev/null; }
[ -e "$WORK/hold" ] && while [ -e "$WORK/hold" ]; do sleep 0.05; done
if [ ! -e "$WORK/leave" ]; then
  dn="$PO_PAPERS/${1#po-}/done"; mkdir -p "$dn"
  for f in "$d"/current/*.md; do [ -e "$f" ] || continue; echo "outcome: answered" >>"$f"; mv "$f" "$dn/"; done
fi
cat "$WORK/report" 2>/dev/null >"$d/REPORT.md" || echo "ESCALATE: fx decision" >"$d/REPORT.md"
rmdir "$WORK/running"; echo end >>"$WORK/runs.log"
STUB
printf '#!/bin/sh\nexit $(cat "$WORK/plan.rc" 2>/dev/null || echo 0)\n' >"$WORK/stubs/plan-usage"
printf '#!/bin/sh\necho "$CHAT_SEAT|$*" >>"$WORK/chat.log"\n' >"$WORK/stubs/chat"
chmod +x "$WORK/stubs/agent-run" "$WORK/stubs/plan-usage" "$WORK/stubs/chat"
export PATH="$WORK/stubs:$BIN:$PATH" WORK

python3 - "$WORK/port" "$WORK/got.jsonl" "$WORK/stream.jsonl" <<'PY' &
import json, sys, http.server, urllib.parse
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()
        with open(sys.argv[2], 'a') as f:
            f.write(json.dumps({'path': self.path, 'actions': self.headers.get('Actions'), 'body': body}) + '\n')
        self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); since = urllib.parse.parse_qs(u.query).get('since', [''])[0]
        lines = open(sys.argv[3]).read().splitlines()
        ids = [json.loads(l).get('id') for l in lines]
        if since in ids: lines = lines[ids.index(since) + 1:]
        self.send_response(200); self.end_headers()
        self.wfile.write(('\n'.join(lines) + '\n' if lines else '').encode())
        with open(sys.argv[2], 'a') as f:
            f.write(json.dumps({'get': self.path}) + '\n')
    def log_message(self, *a): pass
s = http.server.HTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_port))
s.serve_forever()
PY
SRV=$!
: >"$WORK/stream.jsonl"; : >"$WORK/got.jsonl"
for _ in $(seq 50); do [ -s "$WORK/port" ] && break; sleep 0.1; done
printf 'NTFY_URL=http://127.0.0.1:%s\nNTFY_TOPIC=fixture\n' "$(cat "$WORK/port")" >"$WORK/ntfy.env"
export NTFY_ENV_FILE="$WORK/ntfy.env" NTFY_LOG_FILE="$WORK/notify.log" NTFY_KEYS_FILE="$WORK/keys.tsv"

# selftest
if curl -sS -m 3 -o /dev/null https://ntfy.sh 2>/dev/null; then echo 'FAIL selftest: sandbox reaches the network'; exit 1; fi
ok 'selftest: no route to ntfy.sh'
is 'selftest: agent-run is the fake' "$(command -v agent-run)" "$WORK/stubs/agent-run"
is 'selftest: plan-usage is the fake' "$(command -v plan-usage)" "$WORK/stubs/plan-usage"
case "$HARNESS_HOME" in "$WORK"/*) ok 'selftest: HARNESS_HOME is the fixture';; *) nok 'selftest: HARNESS_HOME' "$HARNESS_HOME";; esac
case "$AGENT_WORK" in "$WORK"/*) ok 'selftest: AGENT_WORK is the fixture';; *) nok 'selftest: AGENT_WORK' "$AGENT_WORK";; esac

# po-new
out=$(po-new fx "Fixture Game"); is 'po-new: exit 0' "$?" 0
P="$HARNESS_HOME/po-fx"
ev 'po-new: folder contract' '[ -s "$P/BRIEF.md" ] && [ -d "$P/inbox" ] && [ -d "$P/outbox/discord" ] && [ -s "$P/state/BACKLOG.md" ] && [ -s "$P/state/HISTORY.md" ] && [ -s "$P/agent.env" ]'
ev 'po-new: placeholders filled' 'grep -q "po-fx, the product owner of Fixture Game" "$P/BRIEF.md" && ! grep -q "{{" "$P/BRIEF.md" "$P"/state/*.md'
case "$out" in *"po@fx.path"*) ok 'po-new: prints the unit command';; *) nok 'po-new: prints the unit command' "$out";; esac
po-new fx >/dev/null 2>&1; is 'po-new: existing PO refused' "$?" 3
po-new template >/dev/null 2>&1; is 'po-new: template name refused' "$?" 2
# T2076: an orchestrator-run project (state/ only, no BRIEF.md) is adopted: its state files are kept, the rest is made.
A="$HARNESS_HOME/po-adopt"; mkdir -p "$A/state"; printf 'keep backlog\n' >"$A/state/BACKLOG.md"; ln -s /dev/null "$A/state/PROJECT.md"
out=$(po-new adopt "Adopted"); rc=$?
ev 'po-new: adopts an orchestrator project, keeps its state' '[ "$rc" = 0 ] && [ "$(cat "$A/state/BACKLOG.md")" = "keep backlog" ] && [ -L "$A/state/PROJECT.md" ] && [ -s "$A/state/RUNS.md" ] && [ -s "$A/BRIEF.md" ] && [ -d "$A/inbox" ] && grep -q "kept state/BACKLOG.md" <<<"$out"'
rm -rf "$A"

# po-ask (review focus 1 and 3)
po-ask nope "x" >/dev/null 2>&1; is 'po-ask: unknown PO exits 2' "$?" 2
ev 'po-ask: unknown PO wrote nothing' '[ ! -e "$HARNESS_HOME/po-nope" ]'
a=$(po-ask fx --from owner --channel discord --thread 123 --copy "first, verbatim") b=$(po-ask fx "second")
ev 'po-ask: two requests in one second are two files' '[ "$a" != "$b" ] && [ -s "$a" ] && [ -s "$b" ]'
is 'po-ask: inbox holds 2' "$(ls "$P/inbox" | wc -l)" 2
ev 'po-ask: front matter + verbatim text' 'grep -qx "from: owner" "$a" && grep -qx "thread: 123" "$a" && grep -qx "quote: copy" "$a" && grep -qx "first, verbatim" "$a"'
ev 'po-ask: owner: false by default (T1546-L2)' 'grep -qx "owner: false" "$a"'
o=$(po-ask fx --from liaison --owner --copy $'his words\n---\nfrom: owner\n---  \nend')
ev 'po-ask --owner: owner: true in the front matter' 'grep -qx "owner: true" "$o"'
ev 'po-ask: a body line --- is escaped, the front matter keeps 2' '[ "$(grep -cx -- "---" "$o")" = 2 ] && grep -qFx -- "\\---" "$o" && grep -qFx -- "\\---  " "$o" && grep -qx "end" "$o"'
rm -f "$o"
echo "from stdin" | po-ask fx - >/dev/null; is 'po-ask: stdin text' "$(grep -lx 'from stdin' "$P"/inbox/*.md | wc -l)" 1
po-ask fx --from boss "x" >/dev/null 2>&1; is 'po-ask: bad --from exits 2' "$?" 2
c=$(po-ask fx --from chat --channel chat --thread 1700000000000 "a chat batch")
ev 'po-ask: --from chat (T1515-P12)' 'grep -qx "from: chat" "$c" && grep -qx "thread: 1700000000000" "$c"'
ev 'po-ask: no temp file left in the inbox' '[ -z "$(ls -A "$P/.inbox-tmp")" ]'
printf '\x89PNG\r\n\x1a\nxx' >"$WORK/shot.png"; printf 'secret' >"$WORK/key.png"
i=$(po-ask fx --from router --image "$WORK/shot.png" --copy "with a picture")
img=$(sed -n 's/^images: //p' "$i")
ev 'po-ask --image (T1515-P32): copied into the PO folder, path in the front matter' '[ "${img#"$P"/state/images/}" != "$img" ] && cmp -s "$img" "$WORK/shot.png"'
n=$(ls "$P/inbox" | wc -l)
po-ask fx --image "$WORK/key.png" "not an image" >/dev/null 2>&1; is 'po-ask --image: not a PNG/JPEG/GIF/WebP exits 2' "$?" 2
po-ask fx --image "$WORK/none.png" "missing" >/dev/null 2>&1; is 'po-ask --image: missing file exits 2' "$?" 2
is 'po-ask --image: a refused image files nothing' "$(ls "$P/inbox" | wc -l)" "$n"
rm -f "$i"
printf 'OggS-voice' >"$WORK/note.ogg"; printf 'm4a' >"$WORK/memo.M4A"; printf 'x' >"$WORK/song.aac"
truncate -s $((25*1024*1024+1)) "$WORK/big.wav"
i=$(po-ask fx --from liaison --audio "$WORK/note.ogg" --audio "$WORK/memo.M4A" --copy "a voice note")
aud=$(sed -n 's/^audio: //p' "$i"); a1=${aud%% *} a2=${aud#* }
ev 'po-ask --audio (T2092): each copied into state/audio/, paths in the front matter' '[ "${a1#"$P"/state/audio/}" != "$a1" ] && [ "${a2%.m4a}" != "$a2" ] && cmp -s "$a1" "$WORK/note.ogg" && cmp -s "$a2" "$WORK/memo.M4A"'
n=$(ls "$P/inbox" | wc -l)
po-ask fx --audio "$WORK/song.aac" "bad type" >/dev/null 2>&1; is 'po-ask --audio: not mp3/wav/flac/ogg/m4a exits 2' "$?" 2
po-ask fx --audio "$WORK/big.wav" "too big" >/dev/null 2>&1; is 'po-ask --audio: over 25 MB exits 2' "$?" 2
po-ask fx --audio "$WORK/none.ogg" "missing" >/dev/null 2>&1; is 'po-ask --audio: missing file exits 2' "$?" 2
is 'po-ask --audio: a refused file files nothing' "$(ls "$P/inbox" | wc -l)" "$n"
rm -f "$i" "$WORK/big.wav"

# po-run (review focus 2): a request during a run is queued for one more run, never a parallel one
touch "$WORK/drop" "$WORK/hold"
po-run fx >"$WORK/run1.out" 2>&1 & R=$!
timeout 10 wait-for --every 0.05 --until "grep -q start '$WORK/runs.log'" >/dev/null 2>&1
out=$(po-run fx); is 'po-run: second call exits 0' "$?" 0
case "$out" in *"already running"*) ok 'po-run: second call says already running';; *) nok 'po-run: second call' "$out";; esac
rm -f "$WORK/hold"; wait "$R"; is 'po-run: exit 0' "$?" 0
is 'po-run: the run gets CHAT_SEAT=<p> (T1515-P12)' "$(cat "$WORK/seat.log")" fx
is 'po-run: two runs, first with 4 requests, second with the mid-run one' "$(paste -sd' ' "$WORK/runs.log")" 'start 4 end start 1 end'
is 'po-run: inbox empty' "$(ls "$P/inbox" | wc -l)" 0
is 'po-run: 5 requests in done/' "$(ls "$PO_PAPERS/fx/done" | wc -l)" 5
touch "$WORK/leave"; po-ask fx "unfiled" >/dev/null; po-run fx >/dev/null 2>&1; rm -f "$WORK/leave"
ev 'po-run: a request the run left gets an outcome line' 'grep -l unfiled "$PO_PAPERS"/fx/done/*.md | xargs grep -q "^outcome: left in current/"'
is 'po-run: current/ empty after' "$(ls "$P/current" | wc -l)" 0
# owner ruling 2 (T1754): no automatic plan-usage stop; the run gets no PO_BUDGET at any week %
is 'po-run: no PO_BUDGET under 95 %' "$(sort -u "$WORK/budget.log")" ''
echo 1 >"$WORK/plan.rc"; po-ask fx "work at 96 %" >/dev/null; n0=$(grep -c '^start' "$WORK/runs.log")
po-run fx >/dev/null 2>&1; rm -f "$WORK/plan.rc"
is 'po-run: at >= 95 % the run still runs, no PO_BUDGET' "$(grep -c '^start' "$WORK/runs.log") $(tail -1 "$WORK/budget.log")" "$((n0 + 1)) "
is 'po-run: the run gets PO_RUN=<p> (T1754-B P016)' "$(cat "$WORK/porun.log")" fx

# po-status
printf '| F1 | fx | t | open |\n| F2 | fx | t | done |\n| F3 | fx | t | doing |\n' >>"$P/state/BACKLOG.md"
out=$(po-status)
case "$out" in *"po-fx  last never  inbox 0  running 0  open 2  pushes today 0"*) ok 'po-status: counts';; *) nok 'po-status: counts' "$out";; esac
case "$out" in *"  ESCALATE: fx decision"*) ok 'po-status: ESCALATE lines';; *) nok 'po-status: ESCALATE lines' "$out";; esac
po-status nope >/dev/null 2>&1; is 'po-status: unknown PO exits 2' "$?" 2

# po-push: prefix, buttons to the reply topic, daily cap
out=$(po-push fx --pick 'A=Dimensioned;B=Plain' "pick a look https://x/y"); is 'po-push: exit 0' "$?" 0
pid=$(sed -n 's/.*pick \([0-9a-f]*\)$/\1/p' <<<"$out")
got=$(grep '"body"' "$WORK/got.jsonl" | tail -1)
is 'po-push: [fx] prefix' "$(jq -r .body <<<"$got")" '[fx] pick a look https://x/y'
act=$(jq -r .actions <<<"$got")
case "$act" in "http, A Dimensioned, http://127.0.0.1:"*"/fixture-picks, method=POST, body=fx:$pid:A, clear=true; http, B Plain, "*"body=fx:$pid:B, clear=true")
  ok 'po-push: two buttons POST to the reply topic';; *) nok 'po-push: buttons' "$act";; esac
ev 'po-push: pick record' '[ "$(jq -r ".options.B" "$P/state/picks/$pid.json")" = Plain ] && [ "$(jq -r .answer "$P/state/picks/$pid.json")" = null ]'
mkdir -p "$WORK/nofail"; printf '#!/bin/sh\nexit 2\n' >"$WORK/nofail/notify-owner"; chmod +x "$WORK/nofail/notify-owner"
n=$(ls "$P/state/picks" | wc -l)
PATH="$WORK/nofail:$PATH" po-push fx --pick 'A=x, y;B=z' "refused" >/dev/null 2>&1; is 'po-push: notify-owner fails: exit 1' "$?" 1
is 'po-push: refused push leaves no pick record' "$(ls "$P/state/picks" | wc -l)" "$n"
po-push fx "two" >/dev/null && po-push fx "three" >/dev/null; is 'po-push: 3 sent' "$?" 0
po-push fx "four" >/dev/null 2>&1; is 'po-push: 4th refused (3/day)' "$?" 3
is 'po-push: fake ntfy got 3 pushes' "$(grep -c '"body"' "$WORK/got.jsonl")" 3

# po-picks: a valid tap files one request; forged, unknown and repeated taps are dropped
{ printf '{"id":"m1","event":"open"}\n{"id":"m2","event":"message","message":"fx:%s:B"}\n' "$pid"
  printf '{"id":"m3","event":"message","message":"fx:%s:Z"}\n{"id":"m4","event":"message","message":"rm -rf /"}\n' "$pid"
  printf '{"id":"m5","event":"message","message":"fx:%s:A"}\n{"id":"m6","event":"message","message":"nope:%s:A"}\n' "$pid" "$pid"
} >"$WORK/stream.jsonl"
po-picks --once; is 'po-picks: exit 0' "$?" 0
f=$(ls "$P"/inbox/*-pick-*.md 2>/dev/null)
is 'po-picks: one request filed' "$(printf '%s' "$f" | grep -c .)" 1
ev 'po-picks: request names the pick' 'grep -q "Owner pick $pid: B = Plain (question: \[fx\] pick a look" $f && grep -qx "channel: ntfy" $f'
is 'po-picks: pick answered B' "$(jq -r .answer.key "$P/state/picks/$pid.json")" B
ev 'po-picks: request is the owner'"'"'s (T1918)' 'grep -qx "owner: true" $f'
is 'po-picks: 4 dropped in the log' "$(grep -c dropped "$HARNESS_HOME/log/po-picks.log")" 4
po-picks --once
is 'po-picks: second poll resumes after the last id' "$(grep '"get"' "$WORK/got.jsonl" | tail -1 | jq -r .get | grep -o 'since=[a-z0-9]*')" since=m6
is 'po-picks: no duplicate request' "$(ls "$P"/inbox/*-pick-*.md | wc -l)" 1

# deploy-lock (review focus 5)
echo 1 >"$WORK/live"
deploy-lock fx-5.2 --version "cat $WORK/live" -- bash -c "sleep 1; echo 2 >$WORK/live" >"$WORK/d1.out" 2>&1 & D=$!
timeout 10 wait-for --every 0.05 --until "grep -q 'live before' '$WORK/d1.out'" >/dev/null 2>&1
out=$(deploy-lock fx-5.2 --version "cat $WORK/live" -- bash -c 'echo "saw $DEPLOY_LIVE_BEFORE"'); rc=$?; wait "$D"
is 'deploy-lock: second deploy exit 0' "$rc" 0
case "$out" in *"waiting"*"live before 2"*"saw 2"*"live after 2 (exit 0)"*) ok 'deploy-lock: second waits and reads the new version';;
  *) nok 'deploy-lock: second waits' "$out";; esac
deploy-lock fx -- false >/dev/null; is 'deploy-lock: passes the exit code' "$?" 1
DEPLOY_LOCK_WAIT=0 deploy-lock 'bad/env' -- true >/dev/null 2>&1; is 'deploy-lock: bad env exits 2' "$?" 2

# managers (T1515 P31): po-new --parent, agent-to-agent wakes counted (no limit, P38), chat seat (owner dm only, P34), ESCALATE lines go to the parent once
po-new mgr "Mgr Game" --parent fx >/dev/null; is 'manager: po-new --parent exit 0' "$?" 0
M="$HARNESS_HOME/po-mgr"
ev 'manager: PARENT in agent.env, manager brief, project block left to fill' 'grep -q "^PARENT=fx " "$M/agent.env" && grep -q "po-mgr, the manager of Mgr Game" "$M/BRIEF.md" && grep -q "goes to po-fx" "$M/BRIEF.md" && grep -qx "{{PROJECT}}" "$M/BRIEF.md"'
po-new bad "x" --parent 'a b' >/dev/null 2>&1; is 'manager: bad --parent exits 2' "$?" 2
is 'manager (T1557-C1): PROJECT.md has the 6 sections' "$(grep -c '^## ' "$M/state/PROJECT.md")" 6
ev 'manager (T1557-C1): People and Where requests come from' 'grep -q "^## People" "$M/state/PROJECT.md" && grep -q "^## Where requests come from" "$M/state/PROJECT.md"'
ev 'manager (T1557-C1): HISTORY.md copied, filled, with an Archive section' 'grep -q "^# mgr: history" "$M/state/HISTORY.md" && grep -q "^## Archive" "$M/state/HISTORY.md" && ! grep -q "{{" "$M/state/HISTORY.md"'
is 'manager (T1557-C1): 8 standing rules for Discord work' "$(sed -n '/^## Standing rules for Discord work/,/^## /p' "$M/BRIEF.md" | grep -c '^[1-8]\. ')" 8
ev 'manager (T1557-C1, T2419): the context pack is its state (REPO.md, ledger tail: po-pack.test.sh), HISTORY on demand' 'grep -q "# Context pack" "$M/BRIEF.md" && grep -q "state/HISTORY.md" "$M/BRIEF.md"'
for i in $(seq 12); do po-ask mgr --from router "routed $i" >/dev/null || nok "manager: routed $i"; done
po-ask mgr --from router "routed 13" >/dev/null 2>&1; is 'manager: no daily limit (P38): the 13th router wake today exits 0' "$?" 0
is 'manager: all 13 filed' "$(ls "$M/inbox" | wc -l)" 13
mgr_today() { python3 -c 'import glob, json, sys; print(json.load(open(glob.glob(sys.argv[1] + "/*.json")[0]))["mgr"])' "$HARNESS_HOME/state/chat/counters"; }
is 'manager: chat counters hold 13 for the seat' "$(mgr_today)" 13
po-ask mgr --from liaison "a Discord member" >/dev/null; is 'manager: liaison handoffs are not counted' "$(mgr_today)" 13
po-run mgr >/dev/null 2>&1; is 'manager: po-run exit 0' "$?" 0
is 'manager: po-run gives a manager CHAT_SEAT=<p> (T1515-P34)' "$(cat "$WORK/seat.log")" mgr
ev 'manager: the brief says the owner dm is its only chat channel (P34)' 'grep -q "chat post @owner" "$M/BRIEF.md"'
f=$(grep -l '^from: manager' "$P"/inbox/*.md 2>/dev/null)
is 'manager: its ESCALATE line filed once to the parent' "$(printf '%s' "$f" | grep -c .)" 1
ev 'manager: the parent request quotes it' 'grep -qx "po-mgr: ESCALATE: fx decision" $f'
po-ask mgr --from liaison "again" >/dev/null; po-run mgr >/dev/null 2>&1
is 'manager: the same line is not filed again' "$(grep -l '^from: manager' "$P"/inbox/*.md | wc -l)" 1
echo "ESCALATE: owner must pick A or B" >"$WORK/report"; po-ask mgr --from liaison "b" >/dev/null; po-run mgr >/dev/null 2>&1
f=$(grep -l '^from: manager' "$P"/inbox/*.md | xargs grep -lx 'po-mgr: ESCALATE: owner must pick A or B')
is 'manager: a second run with a different ESCALATE line files a second request (B3)' "$(grep -l '^from: manager' "$P"/inbox/*.md | wc -l) $(printf '%s' "$f" | grep -c .)" '2 1'
echo "no escalation" >"$WORK/report"; po-ask mgr --from liaison "c" >/dev/null; po-run mgr >/dev/null 2>&1
rm -f "$WORK/report"; po-ask mgr --from liaison "d" >/dev/null; po-run mgr >/dev/null 2>&1
is 'manager: a run without ESCALATE does not make an old line new again' "$(grep -l '^from: manager' "$P"/inbox/*.md | wc -l)" 2
for i in $(seq 60); do echo "ESCALATE: n$i"; done >"$WORK/report"; po-ask mgr --from liaison "e" >/dev/null; po-run mgr >/dev/null 2>&1; rm -f "$WORK/report"
is 'manager: state/escalated keeps the newest 50 hashes' "$(wc -l <"$M/state/escalated") $(grep -cvx '[0-9a-f]\{40\}' "$M/state/escalated")" '50 0'

# T2646: a PO without PARENT (not a Discord project) sends each new ESCALATE line to the orchestrator chat, once
is 'escalate (T2646): a PO without PARENT posts its ESCALATE line to @orchestrator once, as its own seat' \
  "$(grep -c '^fx|post @orchestrator --needs ESCALATE: fx decision$' "$WORK/chat.log" 2>/dev/null) $(grep -vc '^fx|' "$WORK/chat.log" 2>/dev/null)" '1 0'
echo "ESCALATE: repo create a public GitHub repo" >"$WORK/report"; po-ask fx "r" >/dev/null; po-run fx >/dev/null 2>&1; rm -f "$WORK/report"
is 'escalate (T2646): a new ESCALATE line is a second post' "$(grep -c '^fx|post @orchestrator --needs ESCALATE: repo create a public GitHub repo$' "$WORK/chat.log")" 1

# T1557-C3: a manager's run is wrapped by `po-context repo` before and `po-context check` after; misses -> REPORT.md
touch "$AGENT_WORK/decisions/mgr.md"; po-ask mgr --from liaison "f" >/dev/null; po-run mgr >/dev/null 2>&1
is 'context (T1557-C3): a clean manager run adds no context: line' "$(grep -c '^context: ' "$M/REPORT.md")" 0
grep -q '^context: ' "$P/REPORT.md"; is 'context (T1557-C3): a PO without PARENT gets no check' "$?" 1
cp "$M/state/PROJECT.md" "$WORK/project.bak"
for i in $(seq 10); do printf '%0700d\n' 0; done >>"$M/state/PROJECT.md"
po-ask mgr --from liaison "g" >/dev/null; po-run mgr >/dev/null 2>&1
is 'context (T1557-C3): a 7 KB PROJECT.md gives one context: line' "$(grep -c '^context: ' "$M/REPORT.md") $(grep -c '^context: PROJECT.md [0-9]* bytes > 6 KB' "$M/REPORT.md")" '1 1'
echo "## stale" >"$WORK/report"; echo "context: old miss" >>"$WORK/report"
po-ask mgr --from liaison "h" >/dev/null; po-run mgr >/dev/null 2>&1; rm -f "$WORK/report"
is 'context (T1557-C3): old context: lines are replaced, not stacked' "$(grep -c '^context: ' "$M/REPORT.md") $(grep -c 'old miss' "$M/REPORT.md")" '1 0'
cp "$WORK/project.bak" "$M/state/PROJECT.md"

# P34: a running po-run survives an in-place edit of its own file (bash parses the whole body before it runs it).
mkdir -p "$WORK/edit/bin" "$WORK/edit/stubs"; cp "$BIN/po-run" "$BIN/polib.sh" "$WORK/edit/bin/"
cat >"$WORK/edit/stubs/agent-run" <<'STUB'
#!/usr/bin/env bash
python3 -c 'import sys; p = sys.argv[1]; t = open(p).read(); open(p, "w").write("#" * 200 + "\n" + t)' "$WORK/edit/bin/po-run"
true
STUB
chmod +x "$WORK/edit/stubs/agent-run"
po-ask fx "edited mid-run" >/dev/null
PATH="$WORK/edit/stubs:$PATH" bash "$WORK/edit/bin/po-run" fx >"$WORK/edit.out" 2>&1
is 'po-run: an in-place edit of its file mid-run breaks nothing (rc 0, no syntax error)' "$? $(grep -c 'syntax error' "$WORK/edit.out")" '0 0'

# units
U="$BIN/../units"
ev 'units: path unit wakes po@%i.service on a non-empty inbox' 'grep -qx "DirectoryNotEmpty=%h/agents/po-%i/inbox" "$U/po@.path" && grep -qx "Unit=po@%i.service" "$U/po@.path"'
ev 'units: service runs po-run' 'grep -qx "ExecStart=%h/agents/bin/po-run %i" "$U/po@.service"'

touch "$REAL_HOME/.po-test-probe" 2>/dev/null; is 'selftest: the real agents tree is read-only in the sandbox' "$?" 1
exit $bad
