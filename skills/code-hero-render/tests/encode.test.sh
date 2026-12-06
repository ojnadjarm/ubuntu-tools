#!/usr/bin/env bash
# hero-encode on 30 synthetic frames: a periodic sequence passes the seam check, a non-periodic one WARNs; poster + size cap.
set -u
here=$(cd "$(dirname "$0")" && pwd); bin="$here/../scripts/hero-encode"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fail=0
for kind in loop pop; do
  per=$([ $kind = loop ] && echo 30 || echo 20)
  mkdir -p "$tmp/$kind"
  ffmpeg -v error -f lavfi -i "color=c=gray:s=320x320:d=1:r=30,format=gray,geq=lum='128+90*sin(2*PI*(X/80+N/$per))*sin(2*PI*Y/120)'" \
    -frames:v 30 -start_number 1 "$tmp/$kind/f_%04d.png"
  line=$("$bin" "$tmp/$kind" "$tmp/out-$kind/$kind.mp4" --max-mb 1 2>&1 | grep '^seam')
  case "$kind:$line" in
    loop:*": ok") echo "ok   periodic frames pass ($line)" ;;
    pop:*WARN*) echo "ok   non-periodic frames WARN" ;;
    *) echo "FAIL $kind: $line"; fail=1 ;;
  esac
  [ -s "$tmp/out-$kind/poster.jpg" ] && [ -s "$tmp/out-$kind/$kind.mp4" ] || { echo "FAIL $kind outputs"; fail=1; }
done
exit $fail
