#!/usr/bin/env bash
# hero-render stills with leading-zero frames (030, 08) finds the PNGs blender writes as s_0030/s_0008 (stub blender).
set -u
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin"
cat >"$tmp/bin/blender" <<'S'
#!/usr/bin/env python3
import sys
a = sys.argv[sys.argv.index("--") + 1:]
for f in a[a.index("--stills") + 1].split(","):
    open(f"{a[0]}{int(f):04d}.png", "w").close()
print("SEAM 0.000000")
S
printf '#!/bin/sh\nexit 0\n' >"$tmp/bin/wait-for"
printf '#!/bin/sh\nfor a; do case "$a" in *.png) [ -e "$a" ] || { echo "missing $a" >&2; exit 1; } ;; esac; done\n' >"$tmp/bin/ffmpeg"
chmod +x "$tmp/bin/"*
PATH="$tmp/bin:/usr/bin:/bin" "$here/../scripts/hero-render" "$tmp/shot.py" "$tmp/out" stills 1,030,08 >"$tmp/log" 2>&1 \
  && { echo "ok   stills 1,030,08 sheet finds s_0030 and s_0008"; exit 0; } \
  || { echo "FAIL stills with leading zeros: $(tail -3 "$tmp/log")"; exit 1; }
