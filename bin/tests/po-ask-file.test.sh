#!/usr/bin/env bash
# T2242 po-ask --file: zip (PK magic, <= 10 MB) and .md/.txt (UTF-8, no NUL, <= 1 MB) copied into state/files/.
# Fixture-only (FLEET §5.6): bwrap --unshare-net, HARNESS_HOME in a temp dir; the selftest proves the real agents tree
# is read-only in the sandbox.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${PO_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --unshare-net --setenv PO_SANDBOXED 1 \
    --setenv REAL_HOME "$REAL_HOME" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export HARNESS_ENV_LOADED=1 HARNESS_HOME="$WORK/agents" AGENT_WORK="$WORK/agent-work" HARNESS_CONFIG=/dev/null PO_PAPERS="$WORK/agent-work/po"
P="$HARNESS_HOME/po-fx"; mkdir -p "$P/inbox"; echo brief >"$P/BRIEF.md"
export PATH="$BIN:$PATH"
D="$WORK/src"; mkdir -p "$D"

printf 'PK\x03\x04rest' >"$D/a b;\$(x).zip"; printf '# notes\nhéllo\n' >"$D/notes.md"; printf 'plain\n' >"$D/readme.TXT"
f=$(po-ask fx --from liaison --file "$D/a b;\$(x).zip" --file "$D/notes.md" --file "$D/readme.TXT" "three files")
files=$(sed -n 's/^files: //p' "$f"); read -r f1 f2 f3 <<<"$files"
ev 'po-ask --file: three files listed under files:' '[ -n "$f3" ] && [ "$(wc -w <<<"$files")" = 3 ]'
ev 'po-ask --file: each copied into state/files/ byte for byte' 'cmp -s "$f1" "$D/a b;\$(x).zip" && cmp -s "$f2" "$D/notes.md" && cmp -s "$f3" "$D/readme.TXT"'
ev 'po-ask --file: copies sit directly in state/files/ with a safe name' 'for c in $f1 $f2 $f3; do [ "$(dirname "$c")" = "$P/state/files" ] && [[ "$(basename "$c")" =~ ^[A-Za-z0-9._-]+$ ]] || exit 1; done'
ev 'po-ask --file: the copy keeps the extension' '[ "${f1%.zip}" != "$f1" ] && [ "${f2%.md}" != "$f2" ] && [ "${f3%.txt}" != "$f3" ]'

n=$(ls "$P/inbox" | wc -l)
printf 'not a zip' >"$D/fake.zip"
printf 'PK\x03\x04' >"$D/big.zip"; truncate -s $((10*1024*1024+1)) "$D/big.zip"
head -c $((1024*1024+1)) /dev/zero | tr '\0' a >"$D/big.txt"
printf 'a\0b\n' >"$D/nul.md"; printf 'bad \xff\xfe utf8\n' >"$D/bad.txt"
printf 'PK\x03\x04' >"$D/other.pdf"
po-ask fx --file "$D/fake.zip" "x" >/dev/null 2>&1; is 'po-ask --file: a .zip without PK magic exits 2' "$?" 2
po-ask fx --file "$D/big.zip" "x" >/dev/null 2>&1; is 'po-ask --file: a zip over 10 MB exits 2' "$?" 2
po-ask fx --file "$D/big.txt" "x" >/dev/null 2>&1; is 'po-ask --file: a text file over 1 MB exits 2' "$?" 2
po-ask fx --file "$D/nul.md" "x" >/dev/null 2>&1; is 'po-ask --file: a text file with a NUL exits 2' "$?" 2
po-ask fx --file "$D/bad.txt" "x" >/dev/null 2>&1; is 'po-ask --file: invalid UTF-8 exits 2' "$?" 2
po-ask fx --file "$D/none.zip" "x" >/dev/null 2>&1; is 'po-ask --file: a missing file exits 2' "$?" 2
po-ask fx --file "$D/other.pdf" "x" >/dev/null 2>&1; is 'po-ask --file: another type exits 2' "$?" 2
po-ask fx --file "$D/notes.md" --file "$D/fake.zip" "x" >/dev/null 2>&1; is 'po-ask --file: one bad file of several exits 2' "$?" 2
is 'po-ask --file: a refused file files nothing' "$(ls "$P/inbox" | wc -l)" "$n"
is 'po-ask --file: a refused file copies nothing' "$(ls "$P/state/files" | wc -l)" 3

touch "$REAL_HOME/.po-test-probe" 2>/dev/null && rm "$REAL_HOME/.po-test-probe"; is 'selftest: the real agents tree is read-only in the sandbox' "$?" 1
exit $bad
