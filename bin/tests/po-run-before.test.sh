#!/usr/bin/env bash
# T2386 po-run before the run: the memory inbox is folded into the card and `memory check` passes before the model
# starts; current/ is read-only while the model runs. T2386_PO_RUN=<file> tests another po-run (the red proof).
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
note 20261205-b untrusted "Fixture outside words"
note 20261205-c agent "Fixture long $(printf 'word %.0s' $(seq 60))"
note 20261205-e agent "Fixture lesson echo, passed on by the keeper"
mkdir -p "$MEMORY_HOME/archive/notes"; cp "$I/20261205-e.md" "$MEMORY_HOME/archive/notes/"
run() { bash "$WORK/bin/po-run" fx >"$WORK/run.out" 2>&1; }

po-ask fx "first request" >/dev/null; run; is 'po-run: exit 0' "$?" 0
ev 'fold: the note is a card line with a new id before the model starts' 'grep -qx -- "- Fixture lesson alpha: the build needs the venv (26-12-05) ^fx04" "$WORK/card.seen"'
ev 'fold: the folded note is filed in archive/notes' '[ -f "$MEMORY_HOME/archive/notes/20261205-a.md" ] && [ ! -e "$I/20261205-a.md" ]'
ev 'fold: a note the keeper passed on (same copy in archive/notes) is folded once and leaves the inbox' 'grep -qx -- "- Fixture lesson echo, passed on by the keeper (26-12-05) ^fx05" "$WORK/card.seen" && [ ! -e "$I/20261205-e.md" ]'
ev 'fold: an untrusted note and a note over 200 characters stay in the inbox' '[ -f "$I/20261205-b.md" ] && [ -f "$I/20261205-c.md" ] && ! grep -q "outside words\|Fixture long" "$C"'
ev 'fold: memory check is green after the fold' 'memory check domains/fx'
is 'current/: a write while the model runs fails (create, append, delete)' "$(paste -sd, "$WORK/writes.log")" 'create fail,append fail,delete fail'
ev 'current/: po-run files the request after the run and current/ is writable again' 'grep -lq "first request" "$PO_PAPERS"/fx/done/*.md && [ -z "$(ls "$P/current")" ] && [ -w "$P/current" ]'

python3 - "$C" <<'PY'
import sys
p = sys.argv[1]; t = open(p).read(); n = 100
while len(t) + 160 < 6130:
    t += f"- Filler {'0' * 140} ^fx{n}\n"; n += 1
t += f"- Pad {'0' * (6130 - len(t) - 15)} ^fx{n}\n"
open(p, "w").write(t)
PY
cp "$C" "$WORK/card.before"; ev 'fixture: the card is green and just under its 6144 B budget' 'memory check domains/fx && [ "$(wc -c <"$C")" -gt 6100 ]'; note 20261205-d agent "Fixture lesson delta"
po-ask fx "second request" >/dev/null; run
ev 'fold: a fold that turns memory check red is undone and the note stays' 'cmp -s "$C" "$WORK/card.before" && [ -f "$I/20261205-d.md" ]'
ev 'fold: the red check is named on stderr' 'grep -q "memory check domains/fx" "$WORK/run.out"'

chmod a-w "$P/current"; po-ask fx "after a killed run" >/dev/null; run
ev 'current/: a read-only current/ left by a killed run still takes the inbox' 'grep -lq "after a killed run" "$PO_PAPERS"/fx/done/*.md && [ -z "$(ls "$P/inbox")" ]'

touch "$REAL_HOME/.po-run-before-probe" 2>/dev/null; is 'selftest: the real agents tree is read-only in the sandbox' "$?" 1
exit $bad
