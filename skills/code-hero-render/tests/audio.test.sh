#!/usr/bin/env bash
# hero-audio: a cue that crosses the loop end wraps to the start (seam step small), length exact, unknown kind fails, the pad does not wobble in mono.
set -u
here=$(cd "$(dirname "$0")" && pwd); bin="$here/../scripts/hero-audio"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fail=0
printf '[{"t":1.9,"kind":"bell","dur":0.8},{"t":0.2,"kind":"pluck"},{"t":0.5,"kind":"tap"},{"t":1.0,"kind":"bloop"},{"t":1.2,"kind":"chirp"},{"t":1.5,"kind":"whoosh"}]' >"$tmp/c.json"
line=$("$bin" "$tmp/a.wav" --seconds 2 --cues "$tmp/c.json" --mood major) || { echo "FAIL run"; exit 1; }
step=$(echo "$line" | grep -o 'seam step [0-9.]*' | awk '{print $3}')
awk "BEGIN{exit !($step < 0.05)}" && echo "ok   seam step $step" || { echo "FAIL seam step $step"; fail=1; }
n=$(python3 -c "import wave;w=wave.open('$tmp/a.wav');print(w.getnframes())")
[ "$n" = 96000 ] && echo "ok   96000 samples" || { echo "FAIL samples $n"; fail=1; }
printf '[{"t":0.1,"kind":"kazoo"}]' >"$tmp/b.json"
"$bin" "$tmp/b.wav" --seconds 1 --cues "$tmp/b.json" >/dev/null 2>&1 && { echo "FAIL unknown kind accepted"; fail=1; } || echo "ok   unknown kind rejected"
"$bin" --help | tr -s ' \n' ' ' | grep -q -- '--cues CUES JSON file' && echo "ok   --cues help names a file" || { echo "FAIL --cues help does not say file"; fail=1; }
"$bin" "$tmp/p.wav" --seconds 5 --root 87.31 --mood major >/dev/null || { echo "FAIL pad run"; fail=1; }
"$here/../scripts/film-modcheck" "$tmp/p.wav" >"$tmp/m.txt" && echo "ok   pad steady in L, R, mono: $(command tail -n 1 "$tmp/m.txt")" || { echo "FAIL pad wobbles: $(command tail -n 1 "$tmp/m.txt")"; fail=1; }
exit $fail
