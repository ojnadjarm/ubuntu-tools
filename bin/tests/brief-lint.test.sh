#!/usr/bin/env bash
# T2382: brief-lint holds the 8 items of a brief: one red fixture per rule, a complete brief green; temp AGENT_WORK, MEMORY_HOME, HARNESS_HOME.
set -uo pipefail
BIN="$HOME/agents/bin"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export AGENT_WORK="$WORK" MEMORY_HOME="$WORK/memory" HARNESS_HOME="$WORK/agents"
. "$HOME/agents/bin/tests/lib/assert.sh"
mkdir -p "$WORK/briefs" "$MEMORY_HOME" "$HARNESS_HOME/po-own/state"
printf '# own\n' >"$HARNESS_HOME/po-own/BRIEF.md"; printf '# own: backlog\n' >"$HARNESS_HOME/po-own/state/BACKLOG.md"
printf '%s own\n' "$WORK/proj/own" >"$MEMORY_HOME/domains.map"

GOOD='# T{n} fixture
1. Goal (*intent*): a fixture.
2. Where: ~/x.
3. Steps: none.
4. Out of scope: everything else.
5. Claim: ~/x/a.
6. Memory: memory load x · Guides: guide brief-check.
CHECK: bash ~/x/check.sh
8. Report: max 6 lines.'
# mk NAME [sed-expr]: the complete brief, edited by the sed expression, linted; prints the lint output, returns its rc.
mk() { local f="$WORK/briefs/$1.md"; printf '%s\n' "$GOOD" | sed "s/{n}/${1%%-*}/; ${2:-}" >"$f"; "$BIN/brief-lint" "$f"; }

out=$(mk T950-good); rc=$?
[ "$rc" = 0 ] && [ "$out" = "ok   $WORK/briefs/T950-good.md" ] && ok 'complete brief: ok, no WARN' || nok 'good' "rc=$rc $out"

# Six required items: each missing one fails and is named.
red() {  # red LABEL NAME SED WANT
  local out rc; out=$(mk "$2" "$3"); rc=$?
  [ "$rc" = 1 ] && grep -qx "FAIL $WORK/briefs/$2.md: missing $4" <<<"$out" && ok "$1" || nok "$1" "rc=$rc $out"; }
red 'goal without copy/intent mark fails' T951-goal 's/ (\*intent\*)//' 'goal (copy\/intent)'
red 'no Where fails' T952-where '/Where:/d' 'where'
red 'no Out of scope fails' T953-oos '/Out of scope/d' 'out of scope'
red 'no Claim fails' T954-claim '/Claim:/d' 'claim'
red 'no Report fails' T955-report '/Report:/d' 'report'
red 'Memory line naming no guides or skills fails' T956-guides 's/ · Guides: guide brief-check//' 'guides'
cp "$HOME/agents/KB/brief.template.md" "$WORK/briefs/T957-template.md"
out=$("$BIN/brief-lint" "$WORK/briefs/T957-template.md"); rc=$?
[ "$rc" = 0 ] && ok 'KB/brief.template.md passes' || nok 'template' "rc=$rc $out"

# Two warnings: a second CHECK line, a relative path in the CHECK; rc stays 0. A CHECK that cds to an absolute path is quiet.
out=$(mk T958-twocheck '$a CHECK: true'); rc=$?
[ "$rc" = 0 ] && grep -qx "WARN $WORK/briefs/T958-twocheck.md: 2 CHECK lines; only the first runs, chain with &&" <<<"$out" \
  && ok 'second CHECK line warns, rc 0' || nok 'two checks' "rc=$rc $out"
out=$(mk T959-relpath 's#^CHECK: .*#CHECK: bash bin/tests/x.test.sh 2>/dev/null \&\& grep -q "a/b" ~/y#'); rc=$?
[ "$rc" = 0 ] && grep -qx "WARN $WORK/briefs/T959-relpath.md: CHECK names relative path bin/tests/x.test.sh; it runs in the caller's cwd, use an absolute path" <<<"$out" \
  && [ "$(grep -c WARN <<<"$out")" = 1 ] && ok 'relative path in CHECK warns once, rc 0' || nok 'relpath' "rc=$rc $out"
out=$(mk T960-cd 's#^CHECK: .*#CHECK: cd ~/x \&\& bash bin/t.sh#'); rc=$?
[ "$rc" = 0 ] && ! grep -q WARN <<<"$out" && ok 'CHECK after cd to an absolute path is quiet' || nok 'cd' "rc=$rc $out"
out=$(mk T965-refs 's#^CHECK: .*#CHECK: gh pr list -R o/r --head feat/x | gh pr view fix/y --repo o/r \&\& git -C ~/x log origin/master refs/remotes/origin/main \&\& TZ=Europe/Madrid date#'); rc=$?
[ "$rc" = 0 ] && ! grep -q WARN <<<"$out" && ok 'git refs, branches and owner/repo slugs in CHECK are quiet' || nok 'refs' "rc=$rc $out"
out=$(mk T966-prose 's#^CHECK: .*#CHECK: `gh pr view 1 --json state` OPEN, base dev (or feat/y if stacked) in ES/CA#'); rc=$?
[ "$rc" = 0 ] && ! grep -q WARN <<<"$out" && ok 'prose after a backticked CHECK command is quiet' || nok 'prose' "rc=$rc $out"

# ticket-id check: an id two briefs own fails.
printf '# T961 other\n' >"$WORK/briefs/T961-other.md"
out=$(mk T961-mine); rc=$?
[ "$rc" = 1 ] && grep -qx "FAIL $WORK/briefs/T961-mine.md: id T961 double-used (\`ticket-id check T961\`, take a new one with \`ticket-id next --reserve\`)" <<<"$out" \
  && ok 'double-used id fails' || nok 'dup id' "rc=$rc $out"

# A project that has a PO: a brief naming its folder is refused, unless it is the PO's own (T<n>-<p>-<slug>.md); Out of scope is fenced off.
out=$(mk T962-fix "s#^2. Where: .*#2. Where: $WORK/proj/own/src.#"); rc=$?
[ "$rc" = 1 ] && grep -qx "FAIL $WORK/briefs/T962-fix.md: refused: $WORK/proj/own belongs to po-own; relay with \`po-ask own --from owner --copy\`, no briefs for it from here" <<<"$out" \
  && ok 'brief for a PO project is refused' || nok 'po refused' "rc=$rc $out"
out=$(mk T963-own-fix "s#^2. Where: .*#2. Where: $WORK/proj/own/src.#"); rc=$?
[ "$rc" = 0 ] && ok "the PO's own brief passes" || nok 'po own' "rc=$rc $out"
out=$(mk T964-fence "s#^4. Out of scope: .*#4. Out of scope: $WORK/proj/own.#"); rc=$?
[ "$rc" = 0 ] && ok 'PO folder only in Out of scope passes' || nok 'po fenced' "rc=$rc $out"

[ "$bad" = 0 ] && echo "all brief-lint cases pass" || echo "FAILURES"
exit "$bad"
