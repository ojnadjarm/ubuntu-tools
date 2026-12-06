#!/usr/bin/env bash
# hero-render names the log when blender fails, with or without an Error line in it (stub blender), or when shot.py raises (real blender).
set -u
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin"
printf '#!/bin/sh\necho "$BLOG"; exit 3\n' >"$tmp/bin/blender"
printf '#!/bin/sh\nexit 0\n' >"$tmp/bin/wait-for"
chmod +x "$tmp/bin/"*
fail=0
for msg in "plain output" "Error: boom"; do
  BLOG=$msg PATH="$tmp/bin:/usr/bin:/bin" "$here/../scripts/hero-render" "$tmp/shot.py" "$tmp/out" final >/dev/null 2>"$tmp/err"
  rc=$?
  [ "$rc" = 1 ] && grep -q "blender failed, log $tmp/out/frames/final.log" "$tmp/err" \
    && echo "ok   log '$msg': rc 1 and log path printed" || { echo "FAIL log '$msg': rc $rc, $(cat "$tmp/err")"; fail=1; }
done
if [ -x /usr/bin/blender ]; then
  rm -f "$tmp/bin/blender"
  printf 'raise RuntimeError("shot boom")\n' >"$tmp/bad.py"
  PATH="$tmp/bin:/usr/bin:/bin" "$here/../scripts/hero-render" "$tmp/bad.py" "$tmp/out3" final >/dev/null 2>"$tmp/err"
  rc=$?
  [ "$rc" = 1 ] && grep -q "blender failed, log $tmp/out3/frames/final.log" "$tmp/err" \
    && echo "ok   raising shot.py: rc 1 and log path printed" || { echo "FAIL raising shot.py: rc $rc, $(cat "$tmp/err")"; fail=1; }
else echo "skip raising shot.py: no /usr/bin/blender"; fi
exit $fail
