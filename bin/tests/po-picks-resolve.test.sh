#!/usr/bin/env bash
# T2306: a pick tap resolves its own ask push on the "need you" list (ledgered pc need path); unknown or repeated taps,
# other asks and failure pushes stay. Fixture-only (FLEET §5.6): bwrap --unshare-net, fake ntfy on 127.0.0.1, HOME in a temp dir.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL=$(readlink -f "$HOME/agents")
  exec bwrap --dev-bind / / --ro-bind "$REAL" "$REAL" --unshare-net --setenv PO_SANDBOXED 1 --setenv REAL "$REAL" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"
real_sum() { cat "$REAL"/log/notify.log "$REAL"/log/notify-resolved.jsonl "$REAL"/log/changes.jsonl 2>/dev/null | md5sum; }
before=$(real_sum)

WORK=$(mktemp -d); trap 'kill "${SRV:-0}" 2>/dev/null; rm -rf "$WORK"' EXIT
export HOME="$WORK" HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" AGENT_WORK="$WORK/agent-work" HARNESS_CONFIG=/dev/null \
  PO_PAPERS="$WORK/agent-work/po" PC_LEDGER="$WORK/agents/log/changes.jsonl" PATH="$BIN:$PATH"
mkdir -p "$HARNESS_HOME/log" "$AGENT_WORK"
cp -r "$BIN/../po-template" "$HARNESS_HOME/po-template"
python3 - "$WORK/port" "$WORK/stream.jsonl" <<'PY' &
import json, sys, http.server, urllib.parse
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
    def do_GET(self):
        since = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get('since', [''])[0]
        lines = open(sys.argv[2]).read().splitlines()
        ids = [json.loads(l).get('id') for l in lines]
        if since in ids: lines = lines[ids.index(since) + 1:]
        self.send_response(200); self.end_headers()
        self.wfile.write(('\n'.join(lines) + '\n' if lines else '').encode())
    def log_message(self, *a): pass
s = http.server.HTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_port))
s.serve_forever()
PY
SRV=$!
for _ in $(seq 50); do [ -s "$WORK/port" ] && break; sleep 0.1; done
printf 'NTFY_URL=http://127.0.0.1:%s\nNTFY_TOPIC=fixture\n' "$(cat "$WORK/port")" >"$WORK/ntfy.env"
export NTFY_ENV_FILE="$WORK/ntfy.env" NTFY_LOG_FILE="$WORK/agents/log/notify.log" NTFY_KEYS_FILE="$WORK/agents/log/keys.tsv"

if curl -sS -m 3 -o /dev/null https://ntfy.sh 2>/dev/null; then echo 'FAIL selftest: sandbox reaches the network'; exit 1; fi
ok 'selftest: no route to ntfy.sh'
case "$HOME" in "$WORK") ok 'selftest: HOME is the fixture';; *) nok 'selftest: HOME' "$HOME";; esac

po-new fx "Fixture" >/dev/null
P="$HARNESS_HOME/po-fx"; echo 'PINGS_PER_DAY=9' >>"$P/agent.env"
pid1=$(po-push fx --pick 'A=Keep it;B=Drop it' "Needs your go: pick the look?" | sed -n 's/.*pick \([0-9a-f]*\)$/\1/p')
pid2=$(po-push fx --pick 'A=Yes;B=No' "Needs your go: pick the name?" | sed -n 's/.*pick \([0-9a-f]*\)$/\1/p')
notify-owner -p high "fixture disk full" >/dev/null
key1=$(jq -r '.push // empty' "$P/state/picks/$pid1.json")
open() { pc-need list --json | jq -r '[.[].text] | sort | join("|")'; }
is 'po-push records the push id in the pick' "$(pc-need list --json | jq -r --arg t '[fx] Needs your go: pick the look?' '.[] | select(.text == $t) | .id')" "$key1"
is 'three open before any tap' "$(pc-need list --json | jq length)" 3

{ printf '{"id":"m1","event":"message","message":"fx:%s:A"}\n' "$pid1"
  printf '{"id":"m2","event":"message","message":"fx:0000aaaa:A"}\n{"id":"m3","event":"message","message":"fx:%s:B"}\n' "$pid1"
} >"$WORK/stream.jsonl"
po-picks --once; is 'po-picks: exit 0' "$?" 0
is 'the tap resolves its own push only' "$(open)" '[fx] Needs your go: pick the name?|fixture disk full'
is 'one resolved line, for that push, in his words' \
  "$(jq -sr 'map(.key + " " + .state + " " + .fixed) | join("|")' "$HOME/agents/log/notify-resolved.jsonl")" \
  "$key1 resolved owner picked A = Keep it (ntfy tap, pick $pid1)"
is 'the resolve is ledgered with a rollback' "$(jq -sr --arg k "need:$key1" '[.[] | select(.target == $k)] | length' "$PC_LEDGER")" 1
printf '{"id":"m4","event":"message","message":"fx:%s:A"}\n{"id":"m5","event":"message","message":"fx:%s:Z"}\n' "$pid1" "$pid2" >>"$WORK/stream.jsonl"
po-picks --once
is 'a repeated or unknown tap changes nothing' "$(wc -l <"$HOME/agents/log/notify-resolved.jsonl")$(open)" \
  '1[fx] Needs your go: pick the name?|fixture disk full'
is 'unanswered ask stays unanswered' "$(jq -r .answer "$P/state/picks/$pid2.json")" null
is 'real notify.log, resolved ledger and changes.jsonl untouched' "$(real_sum)" "$before"
[ $bad = 0 ] && echo 'PASS po-picks-resolve' || echo 'FAIL po-picks-resolve'
exit $bad
