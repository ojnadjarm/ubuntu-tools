#!/usr/bin/env bash
# T2391: each tracked po-*/BRIEF.md equals `po-new <p> --render` (the template above "## Project"); read-only.
set -uo pipefail
BIN=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
. "$BIN/tests/lib/assert.sh"
H="${HARNESS_HOME:-$HOME/agents}"
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
for f in $(git -C "$H" ls-files 'po-*/BRIEF.md' | sed "s|^|$H/|"); do
  d=$(basename "$(dirname "$f")"); p=${d#po-}
  if HARNESS_HOME="$H" "$BIN/po-new" "$p" --render >"$tmp" 2>&1; then
    cmp -s "$tmp" "$f" && ok "$d equals the template" ||
      nok "$d equals the template" "$(diff "$tmp" "$f" | head -4 | tr '\n' ' ')"
  else nok "$d equals the template" "$(cat "$tmp")"; fi
done
exit $bad
