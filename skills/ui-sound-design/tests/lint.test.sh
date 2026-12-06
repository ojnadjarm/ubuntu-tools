#!/usr/bin/env bash
# lint.mjs: each bad fixture is red on its own rule; the skill's own recipes are green (T2394).
set -u
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); skill=$(dirname "$here"); fail=0
for pair in bad-zero-ramp:gain-no-zero-target bad-gain:volume-max-0.8 bad-context:context-singleton bad-bounds:bounds-per-type; do
  f=${pair%%:*} rule=${pair#*:}
  out=$(node "$skill/lint.mjs" "$here/fixtures/$f.js"); rc=$?
  if [ $rc -eq 1 ] && grep -q "\[$rule\]" <<<"$out"; then echo "ok red $f [$rule]"; else echo "FAIL $f: rc=$rc, no [$rule]: $out"; fail=1; fi
done
out=$(node "$skill/lint.mjs" "$skill"/references/sound-recipes.md "$skill"/references/web-audio-api.md "$skill"/references/tone-js.md "$skill"/assets/sound-preview.html "$skill"/SKILL.md); rc=$?
if [ $rc -eq 0 ]; then echo "ok green recipes: $out"; else echo "FAIL recipes red: $out"; fail=1; fi
exit $fail
