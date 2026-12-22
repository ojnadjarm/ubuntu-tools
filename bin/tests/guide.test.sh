#!/usr/bin/env bash
# Fixtures for ~/agents/bin/guide: list, ranking over guides, runbooks and skills, no match, --new.
set -uo pipefail
G="$HOME/agents/bin/guide"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export GUIDES_DIR="$WORK/guides" SKILLS_DIR="$WORK/skills"
mkdir -p "$GUIDES_DIR" "$WORK/runbooks" "$SKILLS_DIR"
. "$HOME/agents/bin/tests/lib/assert.sh"
page() { printf '%b' "$2" >"$WORK/$1.md"; }
skill() { mkdir -p "$SKILLS_DIR/$1"; printf -- '---\nname: %s\ndescription: %b\n---\n%s\n' "$1" "$2" "${3-}" >"$SKILLS_DIR/$1/SKILL.md"; }

page guides/wait-jobs '# Be told when a job ends\nWords: sleep loop, poll\n\nFor a long build.\n\n- zebra in the body\n'
page guides/tts-words '# Narration with word timings, skill /speak\nWords: kokoro, tts\n'
page guides/old-style '# Office\n\nIndex: add a teammate · triggers: org page, staff · verified 2026-10-20\n'
page guides/TEMPLATE '# T\n'
page runbooks/disk-full '# The disk is full\n\nFree it with pc disk.\n'
skill web 'Drive a web page, poll it for text.' 'body kokoro'
skill folded '>\n  Export a game\n  for Windows builds.\nlicense: MIT'
skill lanes 'research lanes'
skill gd 'use await for signals'
printf 'name: nofront\ndescription: kokoro\n' >"$SKILLS_DIR/nofront.md"
first() { "$G" "$@" 2>/dev/null | sed -n 1p; }

eq "no args lists guides and runbooks, not the template" "disk-full old-style tts-words wait-jobs" "$("$G" | cut -d' ' -f1 | sort | paste -sd' ')"
eq "the list shows titles" 1 "$("$G" | grep -c '^wait-jobs — Be told when a job ends$')"
out=$("$G" how to poll a sleep loop)
eq "the guide outranks a weaker skill; the score is shown" "guide 3/3" "$(sed -n 1p <<<"$out" | awk '{print $1, $2}')"
eq "a weak one-word match under a strong hit is cut" 0 "$(grep -c "$SKILLS_DIR/web" <<<"$out")"
eq "the first paragraph is searched" 1 "$("$G" long build | grep -c wait-jobs)"
"$G" zebra >/dev/null 2>&1; eq "the rest of a guide is not; no match exits 1" 1 $?
eq "a runbook is found" 1 "$(first disk full | grep -c '/runbooks/disk-full.md')"
eq "an Index line with triggers is still read" 1 "$(first staff | grep -c old-style)"
eq "skill found by its description" 1 "$("$G" drive web page | grep -c "$SKILLS_DIR/web")"
eq "skill bodies are ignored" 1 "$("$G" kokoro | grep -c '^guide\|^skill')"
eq "folded description is searched" "skill 2/2" "$(first windows builds | cut -d' ' -f1,2)"
eq "folded description stops at the next key" 0 "$("$G" mit license 2>/dev/null | grep -c folded)"
eq "stem: narrated finds narration" "guide 1/1" "$(first narrated | cut -d' ' -f1,2)"
eq "a guide names its skill" 1 "$("$G" narration | grep -c '→ invoke /speak')"
eq "a skill line says invoke" 1 "$("$G" windows | grep -c '→ invoke /folded')"
eq "matches start at a word: wait does not hit await" 0 "$("$G" wait | grep -c '/gd ')"
"$G" lan >/dev/null 2>&1; eq "a short word needs the whole word: lan misses lanes" 1 $?
eq "an inflection still hits: lane finds lanes" 1 "$("$G" lane | grep -c '^skill ')"
"$G" --new new-thing >/dev/null; eq "--new copies the template" "# T" "$(cat "$GUIDES_DIR/new-thing.md")"
"$G" --new new-thing 2>/dev/null; eq "--new refuses to overwrite" 2 $?
"$G" --new Bad_Slug 2>/dev/null; eq "--new rejects a bad slug" 2 $?
"$G" new kokoro >/dev/null 2>&1; eq "new <word> searches, no stub" "0 absent" "$? $([ -e "$GUIDES_DIR/kokoro.md" ] && echo made || echo absent)"
"$G" --bogus 2>/dev/null; eq "unknown option exits 2" 2 $?

page guides/ci-guard '# Busy while a job runs\nWords: CI_UNITS\n'
page guides/pin '# GAMEDEV_GPU_PIN raises the clock\n'
page guides/cv '# The CV in two languages\n'
page guides/h5 '# Go to the cv folder\n'
eq "an underscore name is one term" 1 "$(first CI_UNITS | grep -c '/ci-guard\.md')"
eq "its parts still hit" 1 "$(first gpu | grep -c '/pin\.md')"
eq "a two-letter word hits a file name, not the text" "1 0" "$("$G" cv | grep -c '/cv\.md') $("$G" cv | grep -c '/h5\.md')"
[ "$bad" = 0 ] && echo "all guide fixtures pass"
exit $bad
