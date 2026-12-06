#!/usr/bin/env bash
# hero-render runs blender through `heavy run` when heavy exists, else under nice with a stderr note (stub blender).
set -u
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/nobin"
cat >"$tmp/bin/blender" <<'S'
#!/bin/sh
echo "blender $*" >>"$CALLS"; echo "SEAM 0.000000"
S
cat >"$tmp/bin/heavy" <<'S'
#!/bin/sh
echo "heavy $*" >>"$CALLS"; while [ "$1" != -- ]; do shift; done; shift; exec "$@"
S
printf '#!/bin/sh\nexit 0\n' >"$tmp/bin/wait-for"
chmod +x "$tmp/bin/"*
cp "$tmp/bin/blender" "$tmp/bin/wait-for" "$tmp/nobin/"
fail=0
export CALLS="$tmp/calls"
PATH="$tmp/bin:/usr/bin:/bin" HERO_TICKET=T9 "$here/../scripts/hero-render" "$tmp/shot.py" "$tmp/out" final >/dev/null 2>"$tmp/err1"
grep -q '^heavy run --ticket T9 -- blender -b' "$CALLS" && echo "ok   blender runs through heavy run" || { echo "FAIL no heavy run: $(cat "$CALLS" "$tmp/err1")"; fail=1; }
: >"$CALLS"
PATH="$tmp/nobin:/usr/bin:/bin" "$here/../scripts/hero-render" "$tmp/shot.py" "$tmp/out2" final >/dev/null 2>"$tmp/err2"
grep -q '^blender -b' "$CALLS" && grep -q 'no heavy, nice only' "$tmp/err2" && echo "ok   no heavy: nice, said on stderr" || { echo "FAIL fallback: $(cat "$CALLS" "$tmp/err2")"; fail=1; }
exit $fail
