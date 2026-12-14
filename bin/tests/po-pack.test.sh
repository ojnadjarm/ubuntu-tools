#!/usr/bin/env bash
# T2270 context pack: `po_pack` (polib.sh) content and cap, po-run hands it to agent-run, agent-run puts it after
# BRIEF.md in the prompt, the PO template carries the answer-first rule.
# Fixture-only (FLEET §5.6): bwrap --unshare-net, the real agents tree read-only, HARNESS_HOME, AGENT_WORK and
# MEMORY_HOME in a temp dir, fake agent-run / agent-exec / po-work (no LLM); the selftest proves it.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --unshare-net --setenv PO_SANDBOXED 1 \
    --setenv REAL_HOME "$REAL_HOME" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" AGENT_WORK="$WORK/agent-work" HARNESS_CONFIG=/dev/null \
  PO_PAPERS="$WORK/agent-work/po" MEMORY_HOME="$WORK/memory" WORK
mkdir -p "$HARNESS_HOME/bin" "$AGENT_WORK/decisions" "$MEMORY_HOME/domains" "$WORK/stubs"
cp -r "$BIN/../po-template" "$HARNESS_HOME/po-template"
printf '#!/bin/sh\n[ "$2" = list ] && echo "T9001 running fixture job" ; exit 0\n' >"$WORK/stubs/po-work"
cat >"$WORK/stubs/agent-run" <<'STUB'
#!/usr/bin/env bash
echo "$AGENT_PROMPT_APPEND" >"$WORK/append.path"; cp "$AGENT_PROMPT_APPEND" "$WORK/pack.seen"
STUB
chmod +x "$WORK/stubs/po-work" "$WORK/stubs/agent-run"
export PATH="$WORK/stubs:$BIN:$PATH"

# selftest
if curl -sS -m 3 -o /dev/null https://github.com 2>/dev/null; then echo 'FAIL selftest: sandbox reaches the network'; exit 1; fi
ok 'selftest: no route out'
is 'selftest: po-work is the fake' "$(command -v po-work)" "$WORK/stubs/po-work"
is 'selftest: agent-run is the fake' "$(command -v agent-run)" "$WORK/stubs/agent-run"
case "$HARNESS_HOME$AGENT_WORK$MEMORY_HOME" in "$WORK"/*"$WORK"/*"$WORK"/*) ok 'selftest: HARNESS_HOME, AGENT_WORK, MEMORY_HOME are the fixture';;
  *) echo "FAIL selftest: $HARNESS_HOME $AGENT_WORK $MEMORY_HOME"; exit 1;; esac

po-new fx "Fixture" >/dev/null; P="$HARNESS_HOME/po-fx"
printf -- '---\nfrom: chat\nchannel: chat\nowner: true\n---\nfirst question\n' >"$P/current/20261203T100000Z-chat-a.md"
printf -- '---\nfrom: worker\n---\nsecond report\n' >"$P/current/20261203T100100Z-worker-b.md"
for i in $(seq 30); do echo "run line $i"; done >"$P/state/RUNS.md"
for i in $(seq 50); do echo "- ledger line $i"; done >"$AGENT_WORK/decisions/fx.md"
echo "| F1 | backlog row | v | open |" >>"$P/state/BACKLOG.md"
printf 'start: x\ncontext: PROJECT.md too big\nother\n' >"$P/REPORT.md"
. "$BIN/polib.sh"
pack=$(po_pack fx)
ev 'pack: both requests, oldest first' '[ "$(grep -n "first question\|second report" <<<"$pack" | cut -d: -f2 | paste -sd,)" = "first question,second report" ]'
ev 'pack: card is state/PROJECT.md without a memory domain' 'grep -q "^## card ($P/state/PROJECT.md)" <<<"$pack"'
ev 'pack: BACKLOG' 'grep -q "backlog row" <<<"$pack"'
ev 'pack: RUNS last 20 lines' 'grep -qx "run line 30" <<<"$pack" && grep -qx "run line 11" <<<"$pack" && ! grep -qx "run line 10" <<<"$pack"'
ev 'pack: ledger last 40 lines' 'grep -qx -- "- ledger line 50" <<<"$pack" && grep -qx -- "- ledger line 11" <<<"$pack" && ! grep -qx -- "- ledger line 10" <<<"$pack"'
ev 'pack: context: lines of REPORT.md, nothing else of it' 'grep -qx "context: PROJECT.md too big" <<<"$pack" && ! grep -qx "other" <<<"$pack"'
ev 'pack: po-work list' 'grep -qx "T9001 running fixture job" <<<"$pack"'
ev 'pack: the requests heading says current/ is read-only and po-run files it (TSP-080)' 'sed -n "/^## Requests in current\//{n;p;q}" <<<"$pack" | grep -q "read-only.*po-run files"'
ev 'pack: no REPO section without REPO.md, no Discord rules for a plain PO' '! grep -q "^## REPO\|^## Discord rules" <<<"$pack"'
echo "HEAD abc" >"$P/state/REPO.md"; mkdir -p "$MEMORY_HOME/domains/fx/inbox"
echo "card of fx" >"$MEMORY_HOME/domains/fx/DOMAIN.md"; echo "note to fold" >"$MEMORY_HOME/domains/fx/inbox/n1.md"
pack=$(po_pack fx)
ev 'pack: REPO.md when present' 'grep -qx "HEAD abc" <<<"$pack"'
ev 'pack: the memory card wins over PROJECT.md' 'grep -q "^## card ($MEMORY_HOME/domains/fx/DOMAIN.md)" <<<"$pack" && grep -qx "card of fx" <<<"$pack"'
ev 'pack: memory inbox notes' 'grep -qx "note to fold" <<<"$pack"'

# cap: a file over PO_PACK_CAP is cut at a line with a pointer; a tail keeps its newest lines
for i in $(seq 400); do printf 'big line %03d %s\n' "$i" "$(printf '%040d' 0)"; done >"$P/current/20261203T100200Z-chat-c.md"
size=$(wc -c <"$P/current/20261203T100200Z-chat-c.md")
for i in $(seq 40); do printf -- '- ledger %02d %s\n' "$i" "$(printf '%0300d' 0)"; done >"$AGENT_WORK/decisions/fx.md"
pack=$(po_pack fx)
sec=$(sed -n '/^## request 20261203T100200Z-chat-c.md/,/^## /p' <<<"$pack")
ev 'cap: a request over 8 KB is cut to at most 8 KB' '[ "$(grep -c "^big line" <<<"$sec")" -lt 400 ] && [ "$(grep "^big line" <<<"$sec" | wc -c)" -le 8192 ]'
ev 'cap: the cut keeps whole lines from the start' 'grep -q "^big line 001 " <<<"$sec" && [ -z "$(grep "^big line" <<<"$sec" | awk "length(\$0) != 53")" ]'
ev 'cap: the pointer names the size and the file' 'grep -qx "\[cut at 8192 of $size bytes; read $P/current/20261203T100200Z-chat-c.md for the rest\]" <<<"$sec"'
led=$(sed -n '/^## ledger, last 40 lines/,/^## /p' <<<"$pack")
ev 'cap: a cut tail keeps the newest line and says so' 'grep -q "^- ledger 40 " <<<"$led" && ! grep -q "^- ledger 01 " <<<"$led" && grep -q "^\[cut: the newest 8192 of [0-9]* bytes below; read $AGENT_WORK/decisions/fx.md" <<<"$led"'
PO_PACK_CAP=100 po_pack fx >"$WORK/small"
ev 'cap: PO_PACK_CAP sets the cap' 'grep -q "^\[cut at 100 of $size bytes" "$WORK/small"'
rm "$P/current/20261203T100200Z-chat-c.md"
ev 'pack: Discord rules when the brief names them (managers, po-discord)' 'mkdir -p "$HARNESS_HOME/discord-liaison" && echo "rule one" >"$HARNESS_HOME/discord-liaison/RULES.md" && echo "Read ~/agents/discord-liaison/RULES.md first" >>"$P/BRIEF.md" && grep -qx "rule one" <<<"$(po_pack fx)"'

# po-run writes the pack and hands it to agent-run
rm -f "$P"/current/*.md; po-ask fx --from chat --channel chat "is anything running?" >/dev/null
po-run fx >/dev/null 2>&1; is 'po-run: exit 0' "$?" 0
is 'po-run: AGENT_PROMPT_APPEND is state/pack.md' "$(cat "$WORK/append.path")" "$P/state/pack.md"
ev 'po-run: the pack holds the request moved to current/' 'grep -qx "is anything running?" "$WORK/pack.seen"'

# agent-run: the prompt is BRIEF.md then the pack; without AGENT_PROMPT_APPEND it is BRIEF.md alone
printf '#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = --prompt-file ] && cp "$2" "$WORK/prompt.seen"; shift; done\n' >"$HARNESS_HOME/bin/agent-exec"
chmod +x "$HARNESS_HOME/bin/agent-exec"
echo "# head" >"$HARNESS_HOME/AGENT-PREAMBLE.head.md"; echo "# contract" >"$HARNESS_HOME/AGENTS.md"
echo "# Context pack fixture" >"$WORK/p.md"
HARNESS_AGENT=fake AGENT_PROMPT_APPEND="$WORK/p.md" "$BIN/agent-run" po-fx >/dev/null 2>&1
is 'agent-run: prompt = BRIEF.md + pack' "$(cat "$WORK/prompt.seen")" "$(cat "$P/BRIEF.md" "$WORK/p.md")"
HARNESS_AGENT=fake "$BIN/agent-run" po-fx >/dev/null 2>&1
is 'agent-run: no AGENT_PROMPT_APPEND, prompt = BRIEF.md' "$(cat "$WORK/prompt.seen")" "$(cat "$P/BRIEF.md")"

# the rule reaches both templates
po-new mg "Mgr" --parent fx >/dev/null
for b in "$P/BRIEF.md" "$HARNESS_HOME/po-mg/BRIEF.md"; do
  ev "rule: $(basename "$(dirname "$b")") brief has answer-first, pack is the state (current/ read-only: po-run-before.test.sh)" 'grep -q "^## Answer first" "$b" && grep -q "first tool call is the .chat post. answer" "$b" && grep -q "is your state: open a file only where the pack says it was cut" "$b"'
done

touch "$REAL_HOME/.po-pack-probe" 2>/dev/null; is 'selftest: the real agents tree is read-only in the sandbox' "$?" 1
exit $bad
