#!/usr/bin/env bash
# T2390: KB/guides/INDEX.md equals `guide index --write` output from each guide's "Index:" line; a changed guide is red until regenerated.
set -uo pipefail
G="$HOME/agents/bin/guide"
. "$HOME/agents/bin/tests/lib/assert.sh"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
export GUIDES_DIR="$W/guides" SKILLS_DIR="$W/skills"
mkdir -p "$GUIDES_DIR" "$SKILLS_DIR"
printf '# T\n' >"$GUIDES_DIR/TEMPLATE.md"
printf '# Wait jobs\n\nIndex: wait on a job · triggers: poll · verified 2026-09-24\n\nTicket: T1\n' >"$GUIDES_DIR/wait-jobs.md"
printf '# TTS\n\nIndex: narration with word timings; skill /speak · triggers: tts · verified 2026-09-24\n' >"$GUIDES_DIR/tts-words.md"

"$G" index --write; eq "index --write exits 0" 0 $?
eq "one row per guide, sorted by slug" "- tts-words — narration with word timings; skill /speak · triggers: tts · verified 2026-09-24
- wait-jobs — wait on a job · triggers: poll · verified 2026-09-24" "$(grep '^- ' "$GUIDES_DIR/INDEX.md")"
"$G" index --check 2>/dev/null; eq "index --check is green right after --write" 0 $?
eq "the generated index is searchable" 1 "$("$G" poll | grep -c wait-jobs)"

sed -i 's/^Index: wait on a job/Index: wait on a background job/' "$GUIDES_DIR/wait-jobs.md"
"$G" index --check 2>/dev/null; eq "a changed guide title: index --check red" 1 $?
"$G" index --write; "$G" index --check 2>/dev/null; eq "regenerated: green" 0 $?

printf '# Bare\n\nTicket: T2\n' >"$GUIDES_DIR/bare.md"
"$G" index --write 2>/dev/null; eq "a guide without an Index: line: --write exits 1" 1 $?
eq "guide index alone is still a search" "nothing for" "$("$G" index 2>&1 >/dev/null | grep -o 'nothing for')"

unset GUIDES_DIR SKILLS_DIR
"$G" index --check >/dev/null 2>&1; eq "live: KB/guides/INDEX.md equals guide index --write" 0 $?

exit $bad
