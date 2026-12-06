#!/usr/bin/env bash
# T2393: plan-lint is red on a placeholder, a ticket row without Verify and a plan naming no common-rules file; a complete plan green.
set -uo pipefail
BIN="$HOME/agents/bin"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
. "$HOME/agents/bin/tests/lib/assert.sh"
printf '# rules\n' >"$WORK/COMMON-RULES.md"

GOOD='# Fixture plan
Rules: `COMMON-RULES.md`.

| # | Ticket | Files | Verify |
|---|---|---|---|
| E01 | One | `bin/a` | fixture `a \| b`: red |
| E02 | Two | `bin/b` | real tree: green |'
# mk NAME [sed-expr]: the complete plan, edited by the sed expression, linted; prints the lint output, returns its rc.
mk() { local f="$WORK/$1.md"; printf '%s\n' "$GOOD" | sed "${2:-}" >"$f"; "$BIN/plan-lint" "$f"; }

out=$(mk good); rc=$?
[ "$rc" = 0 ] && [ "$out" = "ok   $WORK/good.md" ] && ok 'complete plan: ok' || nok 'good' "rc=$rc $out"

red() {  # red LABEL NAME SED WANT
  local out rc; out=$(mk "$2" "$3"); rc=$?
  [ "$rc" = 1 ] && grep -qxF "FAIL $WORK/$2.md:$4" <<<"$out" && ok "$1" || nok "$1" "rc=$rc $out"; }
red 'placeholder word fails' placeholder 's/`bin\/b`/TBD/' '7: placeholder "TBD"'
red 'ticket row with an empty Verify cell fails' noverify 's/| real tree: green |/| |/' '7: ticket E02 has no Verify cell'
red 'plan naming no common-rules file fails' norules '/^Rules:/d' '0: no common-rules file named (*RULES*.md)'
red 'ticket table without a Verify column fails' nocol 's/| Verify |/| Check |/' '6: ticket table has no Verify column'
red 'named common-rules file that does not exist fails' missing 's/COMMON-RULES/OTHER-RULES/' '0: common-rules file OTHER-RULES.md not found next to the plan'
exit $bad
