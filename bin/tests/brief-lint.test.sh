#!/usr/bin/env bash
# brief-lint names four facts (double-used id, a PO's folder, a whole-suite CHECK; the vault names: vault-grant.test.sh) and asks for no form.
set -uo pipefail
BIN="$HOME/agents/bin"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export AGENT_WORK="$WORK" MEMORY_HOME="$WORK/memory" HARNESS_HOME="$WORK/agents"
. "$HOME/agents/bin/tests/lib/assert.sh"
P="$WORK/proj"
mkdir -p "$WORK/briefs" "$MEMORY_HOME" "$HARNESS_HOME"/po-{own,zeb}/state
printf '# own\n' >"$HARNESS_HOME/po-own/BRIEF.md"
printf '# own: backlog\nFolders: %s\n' "$P/extra" >"$HARNESS_HOME/po-own/state/BACKLOG.md"
printf '# zeb: backlog\n' >"$HARNESS_HOME/po-zeb/state/BACKLOG.md"
printf '%s own\n%s zeb\n%s zeb\n' "$P/own" "$P/own/part" "$P/zeb" >"$MEMORY_HOME/domains.map"

# mk NAME TEXT: write the brief, lint it; output in $out, exit code in $rc, path in $f
mk() { f="$WORK/briefs/$1.md"; printf '%b\n' "$2" >"$f"; out=$("$BIN/brief-lint" "$f"); rc=$?; }
quiet() { [ "$rc" = 0 ] && [ "$out" = "ok   $f" ] && ok "$1" || nok "$1" "rc=$rc $out"; }
refused() { [ "$rc" = 1 ] && [ "$out" = "FAIL $f: refused: $2 belongs to po-own; relay with \`po-ask own --from owner --copy\`, no briefs for it from here" ] && ok "$1" || nok "$1" "rc=$rc $out"; }

mk T950-free 'Make the button blue.'; quiet 'a brief in free words is ok'
cp "$HOME/agents/KB/brief.template.md" "$WORK/briefs/T951-form.md"; f="$WORK/briefs/T951-form.md"; out=$("$BIN/brief-lint" "$f"); rc=$?
quiet 'KB/brief.template.md is ok'

printf '# T961 other\n' >"$WORK/briefs/T961-other.md"; mk T961-mine 'x'
[ "$rc" = 1 ] && [ "$out" = "FAIL $f: id T961 double-used (\`ticket-id check T961\`, take a new one with \`ticket-id next --reserve\`)" ] \
  && ok 'a double-used id fails' || nok 'dup id' "rc=$rc $out"

mk T962-fix "Fix $P/own/src/a.py."; refused "a folder of a PO's project is refused" "$P/own"
mk T963-fix "Fix $P/extra/a."; refused "a folder on the PO's Folders: line is refused" "$P/extra"
mk T964-own-fix "Fix $P/own/src/a.py."; quiet "the PO's own brief passes"
mk T965-fix "Fix $P/zeb/a and $P/own/part/b."; quiet 'a project without a PO passes, inside a PO folder too'
mk T966-fix "## Out of scope\n$P/own stays.\n\nDone when: it works"; quiet 'a PO folder only under Out of scope passes'
mk T967-fix "4. Out of scope: $P/own.\n5. Where: $P/own/src"; refused 'the same folder outside that part is still refused' "$P/own"

warns() { mk "$1" "CHECK: $2"; [ "$rc" = 0 ] && grep -q "^WARN $f: CHECK runs a whole suite .*$3" <<<"$out" && ok "whole suite warns: $2" || nok "$2" "rc=$rc $out"; }
warns T970-a 'cd ~/x && bash bin/tests/run.sh -j 8' 'run.sh --only'
warns T971-a 'mci full' 'mtest phpunit <file>'
warns T972-a 'npm test' 'vitest related'
warns T973-a 'pytest -q' 'pytest <file>'
warns T974-a 'godot-test.sh' 'godot-test.sh <test>'
mk T975-a 'CHECK: run.sh --only a.test.sh && npm test -- a.test.ts && pytest tests/test_a.py && godot-test.sh a && mci auto'; quiet 'the narrow forms are quiet'

[ "$bad" = 0 ] && echo "all brief-lint cases pass" || echo "FAILURES"
exit "$bad"
