#!/usr/bin/env bash
# The template renders 2 stills at 96 px in 1:1 and 16:9 through the hero library, and prints SEAM 0.
set -u
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fail=0
for asp in 1:1 16:9; do
  log=$(blender -b --factory-startup -P "$here/../templates/shot.py" -- "$tmp/s_${asp/:/x}_" --stills 1,60 --size 96 --samples 1 --shutter 0 --aspect "$asp" 2>&1)
  echo "$log" | grep -q '^SEAM 0.000000' && echo "ok   $asp seam 0" || { echo "FAIL $asp seam"; echo "$log" | grep -E "Error|Traceback|line [0-9]" | tail -5; fail=1; }
  c=$(ls "$tmp"/s_${asp/:/x}_*.png 2>/dev/null | wc -l)
  [ "$c" = 2 ] && echo "ok   $asp 2 stills" || { echo "FAIL $asp stills $c"; fail=1; }
done
w=$(python3 -c "import struct;f=open('$(ls "$tmp"/s_16x9_*.png | head -1)','rb');f.read(16);print(*struct.unpack('>II',f.read(8)))")
[ "$w" = "170 96" ] && echo "ok   16:9 is 170x96" || { echo "FAIL 16:9 size $w"; fail=1; }
loc=$(blender -b --factory-startup --python-expr "import sys; sys.path.insert(0, '$here/../scripts'); from hero import prims as P; P.reset(); o = P.rounded_box('b', (1, 1, 1), 0.1, loc=(1, 2, 3), rot=(0.5, 0, 0)); print('LOC', tuple(round(v, 3) for v in o.location), round(o.rotation_euler.x, 3))" 2>&1 | grep '^LOC')
[ "$loc" = "LOC (1.0, 2.0, 3.0) 0.5" ] && echo "ok   rounded_box keeps its location and rotation on the object" || { echo "FAIL rounded_box pivot: $loc"; fail=1; }
exit $fail
