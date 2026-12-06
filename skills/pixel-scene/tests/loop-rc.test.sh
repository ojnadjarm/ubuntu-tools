#!/bin/bash
# loop.py exits non-zero and prints no LOOP line when the encoder fails (output on /dev/full).
set -u
L="$(cd "$(dirname "$0")/../scripts" && pwd)/loop.py"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
ffmpeg -loglevel error -f lavfi -i testsrc=size=32x32:rate=30 -frames:v 40 -c:v mjpeg "$T/in.avi" || { echo "SKIP no ffmpeg"; exit 0; }
python3 "$L" "$T/in.avi" "$T/ok.mp4" 5 20 5 >"$T/ok.out" 2>&1 || { echo "FAIL good run rc $?"; cat "$T/ok.out"; exit 1; }
ffprobe -v error "$T/ok.mp4" || { echo "FAIL good mp4 unreadable"; exit 1; }
ln -s /dev/full "$T/bad.mp4"
python3 "$L" "$T/in.avi" "$T/bad.mp4" 5 20 5 >"$T/bad.out" 2>&1; rc=$?
[ "$rc" -ne 0 ] || { echo "FAIL rc 0 after encoder failed"; exit 1; }
! grep -q '^LOOP' "$T/bad.out" || { echo "FAIL printed LOOP after encoder failed"; exit 1; }
echo "PASS loop-rc (rc $rc)"
