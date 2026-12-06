#!/usr/bin/env bash
# T2376: every always-loaded text file has a row in KB/text-budget.tsv and is no larger than it; rows only go down.
# shellcheck disable=SC2016,SC2088  # ev evals its single-quoted checks; "~/" is a TSV path, not a tilde
# Usage: text-budget.test.sh                    fixture cases, then the live tree
#        text-budget.test.sh AGENTS HOME TSV    the check alone on that tree (exit 1 when red)
set -uo pipefail

# loaded A H — always-loaded files, as TSV paths (relative to A, or ~/ for H).
loaded() {
  (cd "$1" && {
    for f in AGENTS.md ORCHESTRATOR.md AGENT-PREAMBLE.md bench/TRIAL-PREAMBLE.md */BRIEF.md; do [ -f "$f" ] && echo "$f"; done
    find . \( -name .git -o -name node_modules -o -name state -o -path ./bin/tests/fixtures \) -prune -o \
      -type f \( -name CLAUDE.md -o -name CLAUDE.local.md \) -print | sed 's|^\./||'
  })
  for f in "$2"/CLAUDE.md "$2"/.claude/agents/*.md; do [ -f "$f" ] && echo "~/${f#"$2"/}"; done
}

# budget A H TSV — prints one line per file over its row or without a row; exit 1 if any.
budget() {
  local p f size max pat lim r=0
  while read -r p; do
    case "$p" in "~/"*) f="$2/${p#\~/}";; *) f="$1/$p";; esac
    size=$(stat -c %s "$f"); max=
    while IFS=$'\t' read -r pat lim _; do
      case "$pat" in ''|'#'*) continue;; esac
      # shellcheck disable=SC2254  # a row may be a glob
      case "$p" in $pat) max=$lim; break;; esac
    done <"$3"
    if [ -z "$max" ]; then echo "missing row: $p ($size B)"; r=1
    elif [ "$size" -gt "$max" ]; then echo "over budget: $p $size B > $max B"; r=1; fi
  done < <(loaded "$1" "$2" | sort -u)
  return $r
}

if [ $# = 3 ]; then budget "$@"; exit; fi

. "$HOME/agents/bin/tests/lib/assert.sh"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
A="$W/agents"; H="$W/home"
mkdir -p "$A/bench" "$A/po-x/state" "$A/bin/tests/fixtures" "$A/dash" "$A/y" "$H/.claude/agents"
printf 'rules\n' >"$A/AGENTS.md"; printf 'brief\n' >"$A/po-x/BRIEF.md"; printf 'cwd\n' >"$A/dash/CLAUDE.md"
printf 'a\n' >"$A/y/CLAUDE.local.md"; printf 'imp\n' >"$H/CLAUDE.md"; printf 'agent\n' >"$H/.claude/agents/w.md"
printf 'not loaded\n' | tee "$A/po-x/state/CLAUDE.md" "$A/bin/tests/fixtures/CLAUDE.md" >/dev/null
T="$W/budget.tsv"
printf '# path\tmax_bytes\nAGENTS.md\t6\npo-x/BRIEF.md\t6\ndash/CLAUDE.md\t4\ny/*\t2\n~/CLAUDE.md\t4\n~/.claude/agents/w.md\t6\n' >"$T"

o=$(budget "$A" "$H" "$T"); r=$?
ev "fixture at its rows: green (state/ and fixtures/ need no row)" '[ "$r" = 0 ] && [ -z "$o" ]'
printf 'x' >>"$A/AGENTS.md"
o=$(budget "$A" "$H" "$T"); r=$?
ev "fixture 1 B over its row: red" '[ "$r" = 1 ] && [ "$o" = "over budget: AGENTS.md 7 B > 6 B" ]'
printf 'rules\n' >"$A/AGENTS.md"; printf 'xx\n' >"$H/.claude/agents/w.md"
o=$(budget "$A" "$H" "$T"); r=$?
ev "fixture under its row: green" '[ "$r" = 0 ]'
grep -v '^po-x/BRIEF.md' "$T" >"$T.1"
o=$(budget "$A" "$H" "$T.1"); r=$?
ev "missing row for a loaded file: red" '[ "$r" = 1 ] && [ "$o" = "missing row: po-x/BRIEF.md (6 B)" ]'

o=$(budget "$HOME/agents" "$HOME" "$HOME/agents/KB/text-budget.tsv"); r=$?
ev "live tree within KB/text-budget.tsv${o:+: ${o//$'\n'/; }}" '[ "$r" = 0 ]'
exit $bad
