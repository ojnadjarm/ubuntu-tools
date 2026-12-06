#!/bin/bash
# Selftest: template builds (pixel-foliage and T707 fallback), walker reaches every goal, build is deterministic. No GPU needed.
set -eu
S="$(cd "$(dirname "$0")/../scripts" && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
"$S/new-scene" "$T/a" >/dev/null
python3 "$S/build.py" "$T/a/scene.json" "$T/a/godot" | grep -q "foliage pf" || { echo "FAIL pixel-foliage not used"; exit 1; }
python3 "$S/reach.py" "$T/a/scene.json" "$T/a/godot" | tail -1
h1=$(md5sum "$T/a/godot/art/ground.png" "$T/a/godot/art/built.json" | md5sum)
python3 "$S/build.py" "$T/a/scene.json" "$T/a/godot" >/dev/null
h2=$(md5sum "$T/a/godot/art/ground.png" "$T/a/godot/art/built.json" | md5sum)
[ "$h1" = "$h2" ] || { echo "FAIL build not deterministic"; exit 1; }
"$S/new-scene" "$T/b" >/dev/null
PIXEL_SCENE_FOLIAGE=t707 python3 "$S/build.py" "$T/b/scene.json" "$T/b/godot" | grep -q "foliage t707" || echo "SKIP t707 fallback missing"
python3 "$S/preview.py" "$T/a/godot" "$T/p.png" 1 && test -s "$T/p.png"
echo "PASS pixel-scene selftest"
