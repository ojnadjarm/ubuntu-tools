#!/usr/bin/env bash
# Poster (with title), 3 stills, contact sheet, tweet into index.html; run after encode.sh.
set -euo pipefail
cd "$(dirname "$0")"
out=$1
G="colorlevels=romin=0.008:gomin=0.008:bomin=0.008:romax=0.965:gomax=0.965:bomax=0.965"
V169="crop=1600:900:0:112,scale=1920:1080:flags=lanczos"
V45="crop=900:1125:350:0,scale=1080:1350:flags=lanczos"
still() {  # still <frame> <vf> <out.png> [subs.ass at time t]
  local f; f=$(printf frames/final/f_%04d.png "$1")
  if [ $# -ge 5 ]; then
    ffmpeg -v error -y -loop 1 -t 0.05 -i "$f" -vf "setpts=PTS+$5/TB,$2,$G,subtitles=$4" -frames:v 1 -update 1 "$3"
  else
    ffmpeg -v error -y -i "$f" -vf "$2,$G" -frames:v 1 -update 1 "$3"
  fi
}
still 1262 "$V169" "$out/poster.png" subs-16x9.ass 1.5
still 1262 "$V45" "$out/poster-4x5.png" subs-4x5.ass 1.5
still 450 "$V169" "$out/still-1.png"
still 830 "$V169" "$out/still-2.png"
still 1300 "$V169" "$out/still-3.png"
ffmpeg -v error -y -i "$out/what-makes-claude-happy-16x9.mp4" -vf "fps=1,scale=384:-2,tile=8x8" -frames:v 1 "$out/contact-sheet.jpg"
python3 - "$out" <<'EOF'
import html, sys
out = sys.argv[1]
t = open(f"{out}/tweet.txt").read().strip()
p = f"{out}/index.html"
s = open(p).read()
s = s.replace('<div class="tweet" id="tw">TWEET</div>', f'<div class="tweet" id="tw">{html.escape(t)}</div>')
open(p, "w").write(s)
print("tweet chars", len(t))
EOF
ls -la "$out"
