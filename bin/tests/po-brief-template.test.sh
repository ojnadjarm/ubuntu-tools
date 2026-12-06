#!/usr/bin/env bash
# T2391: each generated po-*/BRIEF.md equals `po-new <p> --render` (the template above "## Project"); read-only.
set -uo pipefail
BIN=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
. "$BIN/tests/lib/assert.sh"
H="${HARNESS_HOME:-$HOME/agents}"; allow="$BIN/tests/po-brief-template-allow.tsv"
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
for f in "$H"/po-*/BRIEF.md; do
  d=$(basename "$(dirname "$f")"); p=${d#po-}
  [ "$d" = po-template ] && continue
  if grep -q "^$d	" "$allow"; then ok "$d allowlisted"; continue; fi
  if HARNESS_HOME="$H" "$BIN/po-new" "$p" --render >"$tmp" 2>&1; then
    cmp -s "$tmp" "$f" && ok "$d equals the template" ||
      nok "$d equals the template" "$(diff "$tmp" "$f" | head -4 | tr '\n' ' ')"
  else nok "$d equals the template" "$(cat "$tmp")"; fi
done
exit $bad
