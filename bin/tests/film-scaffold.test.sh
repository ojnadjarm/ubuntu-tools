#!/usr/bin/env bash
# T2398: film-scaffold --plan prints 7 steps for each of the 8 code-art styles, each worked film exists; refusals run nothing.
set -uo pipefail
FS=${FILM_SCAFFOLD:-$HOME/agents/bin/film-scaffold}
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
. "$HOME/agents/bin/tests/lib/assert.sh"
STYLES="charcoal copperplate ink-wash ligne-claire oil-paint paper-cutout riso-print stained-glass"
for s in $STYLES; do
  p=$("$FS" "$s" x --plan 2>&1)
  is "$s: 7 numbered steps" "$(grep -cE '^[1-7]\. ' <<<"$p")" 7
  is "$s: steps in order" "$(grep -oE '^[1-7]\. +[a-z]+' <<<"$p" | awk '{print $2}' | tr '\n' ' ')" \
    "copy narrate timeline render score encode deliver "
  w=$(grep -oE "$HOME/agent-work/motion/T[0-9]+/film" <<<"$p" | head -1)
  ev "$s: worked film $w has film.py, render and encode" "[ -f '$w/film.py' ] && [ -f '$w/render.py' ] && [ -x '$w/encode.sh' ]"
  ev "$s: engine smoke test exists" "[ -f '$HOME/.claude/skills/$s/tests/smoke.test.sh' ]"
done
"$FS" nope x --plan >/dev/null 2>&1; is "unknown style refused (rc 2)" "$?" 2
mkdir -p "$WORK/f"; : >"$WORK/f/film.py"
out=$("$FS" copperplate x --dir "$WORK/f" --step 1 2>&1); rc=$?
ev "step 1 refuses a dir that holds film.py, before any smoke test" "[ $rc != 0 ] && grep -q 'already holds film.py' <<<\"\$out\" && ! grep -q PASS <<<\"\$out\""
out=$("$FS" copperplate x --dir "$WORK/g" --step 4 2>&1); rc=$?
ev "step 4 without --ticket refused" "[ $rc != 0 ] && grep -q 'needs --ticket' <<<\"\$out\""
exit $bad
