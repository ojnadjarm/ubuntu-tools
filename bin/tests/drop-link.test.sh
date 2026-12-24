#!/usr/bin/env bash
# drop-link fixture suite: a temp drop folder served by a loopback http.server; the real ~/drop and :8470 are never touched.
set -uo pipefail
BIN=$(dirname "$(readlink -f "$0")")/..
T=$(mktemp -d); trap 'kill $srv 2>/dev/null; rm -rf "$T"' EXIT
mkdir -p "$T/drop" "$T/src/site"
echo hi > "$T/src/a b.txt"; echo '<p>x</p>' > "$T/src/site/index.html"; echo '<p>y</p>' > "$T/src/page.html"
port=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
python3 -m http.server "$port" --bind 127.0.0.1 -d "$T/drop" >/dev/null 2>&1 & srv=$!
for _ in $(seq 50); do curl -s -o /dev/null "http://127.0.0.1:$port/" && break; sleep 0.1; done
export DROP_DIR=$T/drop DROP_URL=http://127.0.0.1:$port
. "$HOME/agents/bin/tests/lib/assert.sh"

[ "$(readlink -f "$T/drop")" != "$(readlink -f "$HOME/drop")" ] || { echo "selftest: fixture drop is the real ~/drop"; exit 1; }
out=$("$BIN/drop-link" "$T/src/a b.txt" t99); rc=$?
ev "file: exit 0 and URL-encoded link" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/t99/a%20b.txt" ]'
ev "file: hard link, same inode" '[ "$(stat -c %i "$T/src/a b.txt")" = "$(stat -c %i "$T/drop/t99/a b.txt")" ]'
out=$("$BIN/drop-link" "$T/src/site" t99); rc=$?
ev "folder: trailing-slash link answers" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/t99/site/" ]'
out=$("$BIN/drop-link" "$T/drop/t99/site/index.html"); rc=$?
ev "index.html already in drop: folder link, no copy" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/t99/site/" ]'
out=$("$BIN/drop-link" t99/site); rc=$?
ev "a path inside the drop folder, from anywhere: its link" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/t99/site/" ]'
out=$("$BIN/drop-link" "$T/src/page.html" t99 2>/dev/null); rc=$?
ev "other .html: direct page link" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/t99/page.html" ]'
mkdir -p "$T/src/two pics" "$T/drop/new"; echo p > "$T/src/two pics/a.png"; echo d > "$T/drop/new/drop"
out=$(DROP_FILES_URL=$DROP_URL "$BIN/drop-link" "$T/src/two pics" t99); rc=$?
ev "folder without a page: the new Drop page, opened on that folder" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/new/drop?p=t99%2Ftwo%20pics" ]'
"$BIN/drop-link" "$T/src/a b.txt" "../x" >/dev/null 2>&1; rc=$?
ev "sub with .. is refused (exit 2)" '[ $rc = 2 ] && [ ! -e "$T/x" ]'
DROP_URL=http://127.0.0.1:9 "$BIN/drop-link" "$T/src/a b.txt" t99 >/dev/null 2>&1; rc=$?
ev "dead server: exit 1" '[ $rc = 1 ]'
mkdir -p "$T/src/app/node_modules/x" "$T/src/film"; echo a >"$T/src/app/index.html"; echo v >"$T/src/film/comp.MKV"
err=$("$BIN/drop-link" "$T/src/app" t98 2>&1 >/dev/null); rc=$?
ev "node_modules: refused (exit 3), nothing copied, the line says how to pass" '[ $rc = 3 ] && [ ! -e "$T/drop/t98" ] && grep -q "delete it, or pass --allow-intermediates" <<<"$err"'
"$BIN/drop-link" "$T/src/film" t98 >/dev/null 2>&1; rc=$?
ev "lossless intermediate (.mkv): refused (exit 3)" '[ $rc = 3 ] && [ ! -e "$T/drop/t98" ]'
out=$("$BIN/drop-link" --allow-intermediates "$T/src/app" t98); rc=$?
ev "--allow-intermediates: published" '[ $rc = 0 ] && [ "$out" = "$DROP_URL/t98/app/" ]'
exit $bad
