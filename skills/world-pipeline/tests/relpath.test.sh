#!/bin/bash
# world.sh still/all write a relative OUT/OUTDIR in the caller's cwd, not inside AIW_P (stub heavy/godot/run.sh).
set -u
W="$(cd "$(dirname "$0")/.." && pwd)/scripts/world.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin" "$T/p/tools/worldgen/worlds" "$T/p/tools/render" "$T/c"
echo '{"game": {"spawn": {"player": [1, 2]}}}' > "$T/p/tools/worldgen/worlds/w.json"
echo 'pass' > "$T/p/tools/worldgen/build_world.py"
printf '#!/bin/sh\nwhile [ "$1" != -- ]; do shift; done; shift; exec "$@"\n' > "$T/bin/heavy"
printf '#!/bin/sh\nexit 0\n' > "$T/bin/godot"
printf '#!/bin/sh\nmkdir -p "$(dirname "$3")"; echo x > "$3"\n' > "$T/p/tools/render/run.sh"
chmod +x "$T/bin/heavy" "$T/bin/godot"
w() { (cd "$T/c" && PATH="$T/bin:$PATH" AIW_P="$T/p" "$W" "$@" >/dev/null 2>&1); }
w still w 1,2 3 s.png || { echo "FAIL still rc"; exit 1; }
[ -s "$T/c/s.png" ] && [ ! -e "$T/p/s.png" ] || { echo "FAIL still output not in caller cwd"; exit 1; }
w all w rel || { echo "FAIL all rc"; exit 1; }
[ -s "$T/c/rel/w-spawn.png" ] && [ ! -e "$T/p/rel" ] || { echo "FAIL all output not in caller cwd"; exit 1; }
echo "PASS world-relpath"
