#!/usr/bin/env bash
# T1515, T2364 bin/chat: the notify section (run alone or via chat.test.sh notify); fixture and sandbox: lib/chat-fixture.sh.
. "$(dirname "$(readlink -f "$0")")/lib/chat-fixture.sh"

t_notify() {
  # P18: an agent's --urgent message to the owner pings notify-owner (the fake), 3 a day per seat; a protected seat's text never.
  local out rc
  rm -rf "$ST"; rm -f "$WORK/notify.log" "$WORK/notify.rc"
  calls() { cat "$WORK/notify.log" 2>/dev/null | wc -l; }
  last() { python3 -c "import json; r = [json.loads(l) for l in open('$ST/audit.jsonl') if '\"alert\"' in l]
print(r[-1]['alert'], r[-1]['outcome'])"; }
  CHAT_SEAT=fx chat post --urgent @owner 'build is done' >/dev/null
  is 'notify: dm to the owner pings once, title is the seat' "$(cat "$WORK/notify.log")" '-t|chat: Fixture PO|[fx] to you: build is done|'
  is 'notify: audit says sent' "$(last)" 'fx sent'
  CHAT_SEAT=fx chat post --urgent harness 'no ping here, @gx' >/dev/null
  CHAT_SEAT=orchestrator chat post --urgent @fx 'not for you' >/dev/null
  CHAT_SEAT=fx chat post --urgent harness 'mail owner@example.org' >/dev/null
  is 'notify: messages not to the owner do not ping' "$(calls)" 1
  CHAT_SEAT=fx chat post --urgent harness $'look @owner\nsecond line' >/dev/null
  is 'notify: @owner in a channel pings, text on one line' "$(tail -1 "$WORK/notify.log")" \
     '-t|chat: Fixture PO|[fx] #harness: look @owner second line|'
  CHAT_SEAT=fx chat post --urgent @owner "$(printf 'y%.0s' $(seq 400))" >/dev/null
  is 'notify: text cut to 200 characters' "$(tail -1 "$WORK/notify.log" | cut -d'|' -f3 | tr -d '\n' | wc -m)" 200
  out=$(CHAT_SEAT=fx chat post --urgent @owner 'fourth'); rc=$?
  is 'notify: 4th of the day from fx is stored (rc 0), not pinged' "$rc $(calls)" '0 3'
  is 'notify: audit says cap' "$(last)" 'fx cap'
  CHAT_SEAT=gx chat post --urgent @owner 'from gx' >/dev/null
  is 'notify: the cap is per seat' "$(calls) $(last)" '4 gx sent'
  echo 1 >"$WORK/notify.rc"
  CHAT_SEAT=gx chat post --urgent @owner 'phone down' >/dev/null; rc=$?
  is 'notify: a failed push keeps the post (rc 0), audit fail' "$rc $(last)" '0 gx fail'
  rm "$WORK/notify.rc"
  CHAT_SEAT=gx chat post --urgent @owner 'two' >/dev/null; CHAT_SEAT=gx chat post --urgent @owner 'three' >/dev/null
  CHAT_SEAT=gx chat post --urgent @owner 'four' >/dev/null
  is 'notify: a failed push is not counted' "$(calls) $(last)" '7 gx cap'
  touch "$ST/PAUSED"
  CHAT_SEAT=orchestrator chat post --urgent @owner 'quiet please' >/dev/null
  is 'notify: paused, no ping' "$(calls) $(last)" '7 orchestrator paused'
  rm "$ST/PAUSED"
  is 'notify: an owner message never pings' "$(python3 -c "import sys; sys.path.insert(0, '$BIN/../lib'); import chat_notify
print(chat_notify.alert({'id': 1, 'ch': 'dm-fx--owner', 'from': 'owner', 'to': ['fx'], 'text': '@owner', 'needs': True, 'urgent': True}))")" None
  sed 's/^]}/,{"id": "hx", "name": "Held PO", "role": "po", "parent": "orchestrator", "wake": "pull", "match": "~\/acme"}\n]}/' \
    "$HARNESS_HOME/org.json" >"$WORK/org-hx.json"
  ORG_FILE="$WORK/org-hx.json" CHAT_SEAT=hx chat post --urgent @owner 'the plan' >/dev/null
  is 'notify: a protected seat pings without its text' "$(tail -1 "$WORK/notify.log")" \
     '-t|chat: Held PO|[hx] wrote to you; read it on the Chat screen|'
}

t_defer() {
  # T2364: --needs pings only when still unread DELAY s later (one transient timer, a fake clock here); no flag never.
  local a b c d ch=dm-fx--owner
  rm -rf "$ST"; rm -f "$WORK/notify.log" "$WORK/notify.rc" "$WORK/systemd-run.log"
  calls() { cat "$WORK/notify.log" 2>/dev/null | wc -l; }
  timers() { grep -c 'chat_notify.py flush' "$WORK/systemd-run.log" 2>/dev/null || echo 0; }
  last() { python3 -c "import json; r = [json.loads(l) for l in open('$ST/audit.jsonl') if '\"alert\"' in l]
print(r[-1]['alert'], r[-1]['outcome'], r[-1].get('n', ''))"; }
  flush_at() { python3 -c "import sys; sys.path.insert(0, '$BIN/../lib'); import chat_notify
chat_notify._now_ms = lambda: $1
print(chat_notify.flush('$2', '$3'))"; }
  delay=$(python3 -c "import sys; sys.path.insert(0, '$BIN/../lib'); import chat_notify; print(chat_notify.DELAY * 1000)")
  CHAT_SEAT=fx chat post @owner 'just so you know' >/dev/null
  is 'defer: an informative message never pings, arms nothing, no audit' \
     "$(calls) $(timers) $(grep -c '"alert"' "$ST/audit.jsonl")" '0 0 0'
  a=$(CHAT_SEAT=fx chat post --needs @owner 'pick A or B')
  is 'defer: --needs does not ping at once, audit deferred' "$(calls) $(last)" '0 fx deferred '
  ev 'defer: one transient timer runs the flush in 600 s, with PATH and HARNESS_HOME' \
     'grep -qE -- "^--user --quiet --collect --unit=chat-alert-fx-[0-9]+ --on-active=600 --timer-property=RemainAfterElapse=no --setenv=PATH=[^ ]+ --setenv=HARNESS_HOME=$HARNESS_HOME .*chat_notify.py flush fx $ch$" "$WORK/systemd-run.log"'
  b=$(CHAT_SEAT=fx chat post --needs @owner 'and C or D?')
  is 'defer: a second --needs joins the armed batch, no second timer' "$(timers) $(last)" '1 fx deferred '
  is 'defer: before the delay the flush pushes nothing and re-arms the rest' "$(flush_at $((a + 1000)) fx $ch) $(calls)" 'None 0'
  ev 'defer: the re-armed timer runs at the oldest unread + 600 s' 'tail -1 "$WORK/systemd-run.log" | grep -q -- "--on-active=599 "'
  is 'defer: unread after the delay, one push for both' "$(flush_at $((a + delay)) fx $ch) $(calls) $(last)" 'sent 1 fx sent 2'
  is 'defer: the push carries the count and the newest text' "$(tail -1 "$WORK/notify.log")" \
     '-t|chat: Fixture PO|[fx] to you (2 unread): and C or D?|'
  is 'defer: the batch is gone after the push' "$(flush_at $((b + delay)) fx $ch) $(calls)" 'None 1'
  c=$(CHAT_SEAT=fx chat post --needs @owner 'read me')
  python3 -c "import sys; sys.path.insert(0, '$BIN/../lib'); import chat_store; chat_store.mark('owner', '$ch', $c)"
  is 'defer: read in time, no push, audit read' "$(flush_at $((c + delay)) fx $ch) $(calls) $(last)" 'read 1 fx read 1'
  d=$(CHAT_SEAT=fx chat post --needs @owner 'later one')
  flush=$(sed -n 's/.* --setenv=HARNESS_HOME=[^ ]* //p' "$WORK/systemd-run.log" | tail -1)
  $flush
  ev 'defer: the logged timer command runs; on the real clock it is not due yet and re-arms' \
     'tail -1 "$WORK/systemd-run.log" | grep -qE -- "--on-active=(59[0-9]|600) .*flush fx $ch$"'
  touch "$ST/PAUSED"
  is 'defer: paused at the delay, no push' "$(flush_at $((d + delay)) fx $ch) $(calls)" 'paused 1'
  rm "$ST/PAUSED"
  touch "$WORK/no-timer"
  CHAT_SEAT=gx chat post --needs @owner 'no timer' >/dev/null
  is 'defer: no timer could be armed, it pings at once' "$(calls) $(last)" '2 gx sent '
  rm "$WORK/no-timer"
  rm -f "$WORK/systemd-run.log"
  CHAT_SEAT=gx chat post --urgent @owner 'fire' >/dev/null
  is 'defer: --urgent pings at once, arms no timer' "$(calls) $(timers)" '3 0'
  sed 's/^]}/,{"id": "hx", "name": "Held PO", "role": "po", "parent": "orchestrator", "wake": "pull", "match": "~\/acme"}\n]}/' \
    "$HARNESS_HOME/org.json" >"$WORK/org-hx.json"
  a=$(ORG_FILE="$WORK/org-hx.json" CHAT_SEAT=hx chat post --needs @owner 'secret plan')
  ORG_FILE="$WORK/org-hx.json" CHAT_SEAT=hx chat post --needs @owner 'secret plan 2' >/dev/null
  is 'defer: a protected seat pings with the count, without its text' \
     "$(ORG_FILE="$WORK/org-hx.json" flush_at $((a + delay)) hx dm-hx--owner) $(tail -1 "$WORK/notify.log")" \
     'sent -t|chat: Held PO|[hx] wrote to you (2 unread); read it on the Chat screen|'
}

t_notify
t_defer
chat_done
