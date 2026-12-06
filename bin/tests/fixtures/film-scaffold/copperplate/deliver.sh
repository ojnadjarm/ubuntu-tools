#!/usr/bin/env bash
# Fixture deliver: poster per cut and a contact sheet; run after encode.sh.
set -euo pipefail
cd "$(dirname "$0")"
out=$1
cp frames/16x9/f_0024.png "$out/poster.png"
cp frames/4x5/f_0024.png "$out/poster-4x5.png"
ffmpeg -v error -y -i "$out"/*-16x9.mp4 -vf "fps=4,scale=160:-2,tile=4x2" -frames:v 1 "$out/contact-sheet.jpg"
ls "$out"
