#!/bin/bash
# render.sh fails fast and skips godot when weston dies before its socket appears (stub weston/godot, no GPU).
set -u
R="$(cd "$(dirname "$0")/../scripts" && pwd)/render.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin" "$T/rt" "$T/p"
printf '#!/bin/sh\nexit 1\n' > "$T/bin/weston"
printf '#!/bin/sh\ntouch "%s/godot-ran"\n' "$T" > "$T/bin/godot"
chmod +x "$T/bin/weston" "$T/bin/godot"
s=$(date +%s%N)
PATH="$T/bin:$PATH" XDG_RUNTIME_DIR="$T/rt" "$R" "$T/p" still "$T/o.png" >/dev/null 2>&1; rc=$?
ms=$(( ($(date +%s%N) - s) / 1000000 ))
[ "$rc" -ne 0 ] || { echo "FAIL rc 0 after weston died"; exit 1; }
[ ! -e "$T/godot-ran" ] || { echo "FAIL godot started without weston"; exit 1; }
[ "$ms" -lt 3000 ] || { echo "FAIL took ${ms} ms"; exit 1; }
echo "PASS render-wait (${ms} ms, rc $rc)"
