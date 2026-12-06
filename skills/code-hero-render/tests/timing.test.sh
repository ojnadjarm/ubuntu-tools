#!/usr/bin/env bash
# Final-pass timings in SKILL.md, recipe.md and the KB guide match the measured 9.3-10.4 s/frame (T1417 9.3, T1415 10.4).
set -u
here=$(cd "$(dirname "$0")" && pwd)
docs=("$here/../SKILL.md" "$here/../reference/recipe.md" "$HOME/agents/KB/guides/code-hero-render.md")
fail=0
for f in "${docs[@]}"; do
  if grep -nE '10-11 s/frame|9\.9[^0-9]|24\.7 min' "$f"; then echo "FAIL stale timing in $f"; fail=1; fi
done
grep -q '9.3-10.4 s/frame' "$here/../SKILL.md" || { echo "FAIL SKILL.md lacks 9.3-10.4 s/frame"; fail=1; }
grep -q '9.3 s/frame (T1417, 150 frames 23.3 min)' "$here/../reference/recipe.md" || { echo "FAIL recipe.md T1417 row"; fail=1; }
[ $fail = 0 ] && echo "PASS timing docs"
exit $fail
