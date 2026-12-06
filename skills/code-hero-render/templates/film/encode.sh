#!/usr/bin/env bash
# Both cuts from the 1600x1125 open gate: crop + lanczos up, levels, film finish (pass 1), then captions + -16 LUFS audio (pass 2).
# usage: encode.sh <out-dir> [frames N]   (N limits the frame count for a pipeline test)
set -euo pipefail
cd "$(dirname "$0")"
out=$1; n=${2:-}
mkdir -p "$out" work
lim=(); [ -n "$n" ] && lim=(-frames:v "$n")
G="colorlevels=romin=0.008:gomin=0.008:bomin=0.008:romax=0.965:gomax=0.965:bomax=0.965"

# audio: limit peaks, then one linear gain to -16 LUFS (two-pass loudnorm, linear=true)
ffmpeg -v error -y -i audio/mix.wav -af "alimiter=limit=0.70:attack=2:release=60:level=false" work/mix-lim.wav
m=$(ffmpeg -hide_banner -nostats -i work/mix-lim.wav -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
val() { echo "$m" | python3 -c "import json,sys; print(json.load(sys.stdin)['$1'])"; }
ffmpeg -v error -y -i work/mix-lim.wav -af "loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=$(val input_i):measured_TP=$(val input_tp):measured_LRA=$(val input_lra):measured_thresh=$(val input_thresh):offset=$(val target_offset):linear=true" -ar 48000 work/mix-16.wav

for cut in 16x9 4x5; do
  case $cut in
    16x9) vf="crop=1600:900:0:112,scale=1920:1080:flags=lanczos" ;;
    4x5) vf="crop=900:1125:350:0,scale=1080:1350:flags=lanczos" ;;
  esac
  ffmpeg -v error -y -framerate 24 -i frames/final/f_%04d.png "${lim[@]}" -vf "format=rgb48le,$vf,$G" -c:v ffv1 -pix_fmt rgb48le work/$cut.mkv
  mv-encode work/$cut.mkv work/$cut-film.mp4 --preset h264-master --crf 12 --finish film --grain 1.5 >work/$cut-p1.log 2>&1
  mv-encode work/$cut-film.mp4 "$out/what-makes-claude-happy-$cut.mp4" --preset h264-master --burn "subs-$cut.ass" \
    --audio work/mix-16.wav >work/$cut-p2.log 2>&1
  rm -f work/$cut.mkv
  echo "$out/what-makes-claude-happy-$cut.mp4 $(du -m "$out/what-makes-claude-happy-$cut.mp4" | cut -f1) MB"
done
