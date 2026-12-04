#!/usr/bin/env bash
# T2301 po-gate: a key reaches its own PO only; 401/413/429; revoke; 202 then GET; the log holds no key or text.
# Fixture-only (FLEET §5.6): bwrap --unshare-net, HARNESS_HOME and the key file in a temp dir, fixture POs answered by a
# fake responder (no PO run, unit, chat or model). The gate's own bwrap cannot nest here: po-gate-sandbox.test.sh.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --unshare-net --setenv PO_SANDBOXED 1 \
    --setenv REAL_HOME "$REAL_HOME" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'kill ${SRV:-} ${FAKE:-} 2>/dev/null; rm -rf "$WORK"' EXIT
export HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" HARNESS_CONFIG=/dev/null PO_PAPERS="$WORK/po" \
  PO_GATE_KEYS="$WORK/cfg/po-gate/keys.json" PO_GATE_STATE="$WORK/state" PO_GATE_WAIT=3 PO_GATE_RATE=3 \
  PO_GATE_MAX=1000 PO_GATE_BIND=127.0.0.1 PO_GATE_PORT=18479
for p in a b c; do mkdir -p "$HARNESS_HOME/po-$p/inbox" "$HARNESS_HOME/po-$p/done"; echo brief >"$HARNESS_HOME/po-$p/BRIEF.md"; done
U=http://127.0.0.1:18479

ev 'selftest: the real agents tree is read-only here' '! touch "$REAL_HOME/.po-gate-probe" 2>/dev/null'
ev 'selftest: no route out (net namespace)' '! curl -s -m 2 -o /dev/null https://example.com'

KA=$("$BIN/po-gate" key new a 2>/dev/null); KB=$("$BIN/po-gate" key new b 2>/dev/null); KC=$("$BIN/po-gate" key new c 2>/dev/null)
ev 'key new prints one key per PO' '[[ "$KA" =~ ^pog_[A-Za-z0-9_-]{40,}$ ]] && [ "$KA" != "$KB" ]'
ev 'key file is mode 600 and holds no key value' '[ "$(stat -c %a "$PO_GATE_KEYS")" = 600 ] && ! grep -qF "$KA" "$PO_GATE_KEYS"'
ev 'key new refuses an unknown PO' '! "$BIN/po-gate" key new nope 2>/dev/null'

# Fake POs: answer each gate request with `po-gate reply`, except bodies with "slow" until $WORK/release exists.
( for _ in $(seq 600); do
    [ -e "$WORK/stop" ] && break
    for f in "$HARNESS_HOME"/po-*/inbox/*.md; do
      [ -e "$f" ] || continue
      grep -q slow "$f" && [ ! -e "$WORK/release" ] && continue
      d=${f%/inbox/*}; p=${d##*/po-}; th=$(sed -n 's/^thread: //p' "$f")
      "$BIN/po-gate" reply "$p" "$th" "reply from $p: $(tail -n 1 "$f")" >/dev/null; mv "$f" "$d/done/"
    done; sleep 0.1
  done ) & FAKE=$!

PO_GATE_SANDBOX=0 "$BIN/po-gate" serve 2>"$WORK/gate.log" & SRV=$!
for _ in $(seq 50); do curl -s -o /dev/null "$U/" && break; sleep 0.1; done

code() { curl -s -o "$WORK/body" -D "$WORK/hdr" -w '%{http_code}' "$@"; }
is 'no key: 401' "$(code -X POST --data-binary hi "$U/ask")" 401; b1=$(cat "$WORK/body")
is 'unknown key: 401' "$(code -H 'Authorization: Bearer pog_wrong' --data-binary hi "$U/ask")" 401
is 'no and unknown key get the same answer' "$(cat "$WORK/body")" "$b1"
is 'GET /ask/<id> without a key: 401' "$(code "$U/ask/0123456789abcdef")" 401
is 'refused request on a kept-alive connection leaves the next one intact' "$(curl -s -o /dev/null -o /dev/null -w '%{http_code}' --data-binary hi "$U/ask" "$U/ask")" 401401
is 'no route lists POs or keys' "$(code -H "Authorization: Bearer $KA" "$U/keys")" 404

is 'key A: 200' "$(code -H "Authorization: Bearer $KA" --data-binary 'hello A' "$U/ask")" 200
is 'key A reaches po-a' "$(cat "$WORK/body")" 'reply from a: hello A'
idA=$(sed -n 's/^X-Ask-Id: \([0-9a-f]*\).*/\1/ip' "$WORK/hdr")
fa=$(grep -l "^thread: $idA" "$HARNESS_HOME"/po-a/done/*.md)
ev 'filed as from gate, channel gate, owner false, thread = id' 'grep -q "^from: gate$" "$fa" && grep -q "^channel: gate$" "$fa" && grep -q "^owner: false$" "$fa"'
is 'key B: 200 from po-b' "$(code -H "Authorization: Bearer $KB" --data-binary 'hello B' "$U/ask"; cat "$WORK/body")" '200reply from b: hello B'
ev 'key A never reached po-b' '! grep -l "hello A" "$HARNESS_HOME"/po-b/done/*.md >/dev/null 2>&1 && [ "$(ls "$HARNESS_HOME"/po-b/done | wc -l)" = 1 ]'
is 'key B cannot read key A'"'"'s ask' "$(code -H "Authorization: Bearer $KB" "$U/ask/$idA")" 404
is 'key A reads its ask again' "$(code -H "Authorization: Bearer $KA" "$U/ask/$idA")" 200

is 'body over the cap: 413' "$(code -H "Authorization: Bearer $KA" --data-binary "$(head -c 1001 /dev/zero | tr '\0' x)" "$U/ask")" 413

is '202 when the PO is slower than the wait' "$(code -H "Authorization: Bearer $KB" --data-binary 'slow one' "$U/ask")" 202
idS=$(sed -n 's/^X-Ask-Id: \([0-9a-f]*\).*/\1/ip' "$WORK/hdr")
is 'GET before the reply: 202' "$(code -H "Authorization: Bearer $KB" "$U/ask/$idS")" 202
touch "$WORK/release"
for _ in $(seq 30); do [ -e "$HARNESS_HOME/po-b/outbox/gate/$idS.md" ] && break; sleep 0.1; done
is 'GET after the reply: 200 with it' "$(code -H "Authorization: Bearer $KB" "$U/ask/$idS"; cat "$WORK/body")" '200reply from b: slow one'

for n in 1 2 3; do code -H "Authorization: Bearer $KC" --data-binary "c$n" "$U/ask" >/dev/null; done
is 'over the rate per key: 429' "$(code -H "Authorization: Bearer $KC" --data-binary c4 "$U/ask")" 429
is 'the rate is per key (A still asks)' "$(code -H "Authorization: Bearer $KA" --data-binary again "$U/ask")" 200

"$BIN/po-gate" key revoke a >/dev/null
is 'revoked key: 401' "$(code -H "Authorization: Bearer $KA" --data-binary 'after revoke' "$U/ask")" 401
ev 'key list: PO, created, last used, no key' '"$BIN/po-gate" key list >"$WORK/list" && grep -q "^b	created .*	last used 20" "$WORK/list" && ! grep -q "^a	" "$WORK/list" && ! grep -qF "$KB" "$WORK/list"'

ev 'log: one line per request with PO, id, bytes, status' 'grep -q "POST po=a id=$idA bytes=7 status=200" "$WORK/gate.log" && grep -q "status=401" "$WORK/gate.log"'
ev 'log holds no key and no message text' '! grep -qF -e "$KA" -e "$KB" -e "$KC" -e pog_wrong -e hello -e slow "$WORK/gate.log"'
ev 'po-ask --from gate refuses --owner' '! "$BIN/po-ask" a --from gate --owner x 2>/dev/null'
ev 'reply refuses a bad id' '! "$BIN/po-gate" reply a "../x" hi 2>/dev/null'
touch "$WORK/stop"
exit $bad
