#!/usr/bin/env bash
# T2386 po-run before the run: `memory check` runs before the model starts and a red one is named; po-run never writes
# the card or the memory inbox (the model folds); current/ is read-only while the model runs. T2386_PO_RUN=<file> tests another po-run (the red proof).
# Fixture-only (FLEET §5.6): bwrap --unshare-net, the real agents tree read-only, HARNESS_HOME, AGENT_WORK and
# MEMORY_HOME in a temp dir, a stub agent-run and po-work (no LLM); the selftest proves it.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --unshare-net --setenv PO_SANDBOXED 1 \
    --setenv REAL_HOME "$REAL_HOME" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'chmod -R u+w "$WORK"; rm -rf "$WORK"' EXIT
export HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" AGENT_WORK="$WORK/agent-work" HARNESS_CONFIG=/dev/null \
  PO_PAPERS="$WORK/agent-work/po" MEMORY_HOME="$WORK/memory" WORK
mkdir -p "$HARNESS_HOME" "$AGENT_WORK/decisions" "$MEMORY_HOME/domains/fx/inbox" "$MEMORY_HOME/checks" "$WORK/stubs" "$WORK/bin"
cp -r "$BIN/../po-template" "$HARNESS_HOME/po-template"
cp "${T2386_PO_RUN:-$BIN/po-run}" "$WORK/bin/po-run"; cp "$BIN/polib.sh" "$WORK/bin/"
printf '#!/bin/sh\nexit 0\n' >"$WORK/stubs/po-work"
# Stub model: what the card holds at its start, then three writes to current/ (each logs ok or fail).
cat >"$WORK/stubs/agent-run" <<'STUB'
#!/usr/bin/env bash
cur="$HARNESS_HOME/$1/current"
cp "$MEMORY_HOME/domains/fx/DOMAIN.md" "$WORK/card.seen"
{ touch "$cur/new.md" 2>/dev/null && echo "create ok" || echo "create fail"
  for f in "$cur"/*.md; do echo x >>"$f"; done 2>/dev/null && echo "append ok" || echo "append fail"
  rm -f "$cur"/*.md 2>/dev/null && echo "delete ok" || echo "delete fail"; } >"$WORK/writes.log"
STUB
chmod +x "$WORK/stubs/po-work" "$WORK/stubs/agent-run"
export PATH="$WORK/stubs:$BIN:$PATH"

if curl -sS -m 3 -o /dev/null https://github.com 2>/dev/null; then echo 'FAIL selftest: sandbox reaches the network'; exit 1; fi
ok 'selftest: no route out'
is 'selftest: agent-run is the stub' "$(command -v agent-run)" "$WORK/stubs/agent-run"
case "$HARNESS_HOME$AGENT_WORK$MEMORY_HOME" in "$WORK"/*"$WORK"/*"$WORK"/*) ok 'selftest: HARNESS_HOME, AGENT_WORK, MEMORY_HOME are the fixture';;
  *) echo "FAIL selftest: $HARNESS_HOME $AGENT_WORK $MEMORY_HOME"; exit 1;; esac

po-new fx "Fixture" >/dev/null; P="$HARNESS_HOME/po-fx"; C="$MEMORY_HOME/domains/fx/DOMAIN.md"; I="$MEMORY_HOME/domains/fx/inbox"
printf '# memory: fx\n- First fixture fact. (26-11-01) ^fx01\n- Second fixture fact. (26-11-02) ^fx02\n' >"$C"
printf 'id\tpage\tstate\tsource\nfx03\tdomains/fx/DOMAIN.md\tretired:fixture\t-\n' >"$MEMORY_HOME/checks/ids.tsv"
note() { printf 'source: %s\nseat: fx\ndomain: fx\ndate: 2026-12-05T10:00:00+0100\ntext: %s\n' "$2" "$3" >"$I/$1.md"; }
note 20261205-a agent "Fixture lesson alpha: the build needs the venv"
run() { bash "$WORK/bin/po-run" fx >"$WORK/run.out" 2>&1; }
cp "$C" "$WORK/card.before"

po-ask fx "first request" >/dev/null; run; is 'po-run: exit 0' "$?" 0
ev 'card: po-run does not write the card; the note stays in the inbox for the model' 'cmp -s "$C" "$WORK/card.before" && cmp -s "$C" "$WORK/card.seen" && [ -f "$I/20261205-a.md" ] && [ ! -e "$MEMORY_HOME/archive" ]'
ev 'memory check: run before the model, green findings file' '[ -f "$P/state/memory-check.txt" ] && [ ! -s "$P/state/memory-check.txt" ] && ! grep -q "memory check" "$WORK/run.out"'
is 'current/: a write while the model runs fails (create, append, delete)' "$(paste -sd, "$WORK/writes.log")" 'create fail,append fail,delete fail'
ev 'current/: po-run files the request after the run and current/ is writable again' 'grep -lq "first request" "$PO_PAPERS"/fx/done/*.md && [ -z "$(ls "$P/current")" ] && [ -w "$P/current" ]'

printf -- '- %s ^fx09\n' "$(printf 'x%.0s' $(seq 210))" >>"$C"; cp "$C" "$WORK/card.before"
po-ask fx "second request" >/dev/null; run
ev 'memory check: a red card is named on stderr and its findings kept; the card is not touched' 'grep -q "memory check domains/fx red" "$WORK/run.out" && grep -q "format" "$P/state/memory-check.txt" && cmp -s "$C" "$WORK/card.before"'

chmod a-w "$P/current"; po-ask fx "after a killed run" >/dev/null; run
ev 'current/: a read-only current/ left by a killed run still takes the inbox' 'grep -lq "after a killed run" "$PO_PAPERS"/fx/done/*.md && [ -z "$(ls "$P/inbox")" ]'

touch "$REAL_HOME/.po-run-before-probe" 2>/dev/null; is 'selftest: the real agents tree is read-only in the sandbox' "$?" 1
exit $bad
