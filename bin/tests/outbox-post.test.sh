#!/usr/bin/env bash
# T1754-B P044/D481 bin/outbox-post: one Discord reply into a fixture PO's outbox (tmp + rename), refused when it holds a
# home path, host or tailnet name, secret or the owner's name. Fixture only: HARNESS_HOME and the identity are temp values,
# no liaison, no Discord.
set -uo pipefail
BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$BIN/tests/lib/assert.sh"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
export HARNESS_HOME="$W/agents" HARNESS_CONFIG=/nonexistent HARNESS_OWNER_NAME='Ann Example Smithers' \
       HARNESS_OWNER_EMAIL=ann@example.org HARNESS_HOST=boxy HARNESS_TAILNET_FQDN=boxy.tail1234.ts.net
P="$HARNESS_HOME/po-fx"; O="$P/outbox/discord"
mkdir -p "$P/inbox" "$P/state" "$W/clone" "$W/drop/T1"; : >"$P/BRIEF.md"
# TSP-086: a fixture registry maps po-fx to a fixture clone; the liaison's papers (art, jobs) are a fixture too
export LIAISON_REGISTRY="$W/projects.json" LIAISON_PAPERS="$W/papers" PO_PAPERS="$W/po"
printf '{"router": "po-router", "projects": [{"id": "fx", "po": "po-fx", "clone": "%s"}]}\n' "$W/clone" >"$LIAISON_REGISTRY"
png() { printf '\x89PNG\r\n\x1a\n0000' >"$1"; }
post() { "$BIN/outbox-post" "$@"; }

case "$HARNESS_HOME" in "$W"/*) ok 'selftest: HARNESS_HOME is the fixture';; *) nok 'selftest' "$HARNESS_HOME";; esac

f=$(post fx 123 'Listo: el mapa nuevo está en el hilo.'); is 'plain reply: exit 0' "$?" 0
case "$f" in "$O"/*T*Z-123.md) ok 'named <utc>-<thread>.md in outbox/discord';; *) nok 'name' "$f";; esac
is 'file: thread line, then the text' "$(cat "$f")" "$(printf 'thread: 123\nListo: el mapa nuevo está en el hilo.')"
is 'no tmp file left' "$(ls -A "$O" | grep -c '\.tmp$')" 0

png "$P/state/shot.png"
f=$(cd "$P/state" && post fx 123 --image shot.png --image "$P/state/shot.png" 'two shots'); is 'images: exit 0' "$?" 0
is 'images: one absolute image line each, before the text' "$(cat "$f")" \
   "$(printf 'thread: 123\nimage: %s\nimage: %s\ntwo shots' "$P/state/shot.png" "$P/state/shot.png")"
ev 'a second reply to the thread: a second file, not an overwrite' '[ "$(ls "$O"/*-123*.md | wc -l)" = 2 ]'
f=$(printf 'from\nstdin\n' | post fx 7 -); is 'stdin text kept' "$(tail -n +2 "$f")" "$(printf 'from\nstdin')"

# F05: same-second replies sort (the relay's post order) in the order they were written, and none overwrites another
seq_=(); for i in $(seq 20); do seq_+=("$(post fx 55 "r$i")"); [ "$(printf '%s\n' "${seq_[@]##*/}" | cut -c1-16 | uniq -d)" ] && break; done
is 'same-second replies: name order is post order' "$(printf '%s\n' "${seq_[@]}")" "$(printf '%s\n' "${seq_[@]}" | LC_ALL=C sort)"
for i in $(seq 100); do post fx 66 "c$i" >/dev/null & done; wait
is '100 concurrent replies: 100 files' "$(ls "$O" | grep -c -- '-66')" 100

n0=$(ls -A "$O" | wc -l)
held() {   # held <name> <want line> <text>
  local o r; o=$(post fx 123 "$3" 2>&1); r=$?
  is "refused: $1" "$r $o" "3 $2"
}
held 'home path ~/' 'outbox-post: refused (home path): name the file without its folder; nothing was written' 'mira ~/drop/T1/x.png'
held 'home path /home' 'outbox-post: refused (home path): name the file without its folder; nothing was written' 'en /home/someone/x'
held 'host name' 'outbox-post: refused (host or tailnet name): say "the server" instead; nothing was written' 'corre en boxy'
held 'tailnet name' 'outbox-post: refused (host or tailnet name): say "the server" instead; nothing was written' 'https://x.tail1234.ts.net/a'
held 'owner full name (D481)' 'outbox-post: refused (owner name): write it without his name or e-mail; nothing was written' 'firmado: ann example smithers'
held 'owner family name (D481)' 'outbox-post: refused (owner name): write it without his name or e-mail; nothing was written' 'según SMITHERS'
held 'owner e-mail (D481)' 'outbox-post: refused (owner name): write it without his name or e-mail; nothing was written' 'escribe a ann@example.org'
held 'secret' 'outbox-post: refused (secret): drop the token or key; nothing was written' 'key ghp_abcdefghijklmnopqrstuvwxyz0123'
is 'refused: nothing written' "$(ls -A "$O" | wc -l)" "$n0"
post fx 123 'Ann lo revisa' >/dev/null; is 'a first name alone passes' "$?" 0

# T2528: --file attaches a .md/.txt; one absolute `file:` line each, after the image lines, before the text
printf '# Plan\nstep 1\n' >"$P/state/PLAN.md"; printf 'notes\n' >"$W/clone/notes.txt"
f=$(cd "$P/state" && post fx 123 --image shot.png --file PLAN.md --file "$W/clone/notes.txt" 'the plan'); is 'files: exit 0' "$?" 0
is 'files: absolute file lines after the image lines, before the text' "$(cat "$f")" \
   "$(printf 'thread: 123\nimage: %s\nfile: %s\nfile: %s\nthe plan' "$P/state/shot.png" "$P/state/PLAN.md" "$W/clone/notes.txt")"
n0=$(ls -A "$O" | wc -l)
mkdir -p "$W/dir.md"
for bad_ in "$W/missing.md" "$W/shot.png" "$W/dir.md"; do
  post fx 123 --file "$bad_" 'x' >/dev/null 2>&1; is "file refused, exit 2: ${bad_##*/}" "$?" 2
done
printf 'see ~/drop/T1/x.png\n' >"$W/leak.md"
o=$(post fx 123 --file "$W/leak.md" 'clean text' 2>&1); r=$?
is 'file content guarded: exit 3, names the file, not the value' "$r $o" \
   "3 outbox-post: refused (home path) in $W/leak.md: name the file without its folder; nothing was written"
is 'refused files: nothing written' "$(ls -A "$O" | wc -l)" "$n0"

# TSP-086: an attachment the relay would refuse is refused here, exit 3, nothing written
png "$W/clone/c.png"; f=$(post fx 123 --image "$W/clone/c.png" 'from the clone'); is 'image in the clone: exit 0' "$?" 0
mkdir -p "$W/po/fx/T1" "$W/po/other"; png "$W/po/fx/T1/p.png"; png "$W/po/other/p.png"
f=$(post fx 123 --image "$W/po/fx/T1/p.png" 'from its papers'); is 'image in the project papers: exit 0' "$?" 0
n0=$(ls -A "$O" | wc -l)
post fx 123 --image "$W/po/other/p.png" 'x' >/dev/null 2>&1; is "image in another project's papers: exit 3" "$?" 3
png "$W/drop/T1/d.png"
o=$(post fx 123 --image "$W/drop/T1/d.png" 'x' 2>&1); r=$?
is 'image outside the roots: exit 3, names the path and the roots' "$r $o" \
   "3 outbox-post: refused --image $W/drop/T1/d.png: not under $P/ or $W/po/fx/ or $W/clone/; copy it there (e.g. state/shots/) and post again; nothing was written"
printf 'not an image\n' >"$P/state/fake.png"
o=$(post fx 123 --image "$P/state/fake.png" 'x' 2>&1); r=$?
is 'text renamed .png: exit 3' "$r $o" \
   "3 outbox-post: refused --image $P/state/fake.png: not a PNG/JPEG/GIF/WebP/MP4/PDF (max 25 MB) or a ZIP (max 10 MB); nothing was written"
eleven_=(); for i in $(seq 11); do eleven_+=(--image "$P/state/shot.png"); done
o=$(post fx 123 "${eleven_[@]}" 'x' 2>&1); r=$?
is '11 images: exit 3' "$r $o" "3 outbox-post: refused: at most 10 --image; nothing was written"
printf 'notes\n' >"$W/drop/T1/out.md"
o=$(post fx 123 --file "$W/drop/T1/out.md" 'x' 2>&1); r=$?
is '--file outside the roots: exit 3' "$r $o" \
   "3 outbox-post: refused --file: file outside your folder or clone: $W/drop/T1/out.md; nothing was written"
is 'refused attachments: nothing written' "$(ls -A "$O" | wc -l)" "$n0"

post fx abc 'x' >/dev/null 2>&1; is 'thread not a number: exit 2' "$?" 2
post fx 123 '' >/dev/null 2>&1; is 'empty text: exit 2' "$?" 2
post nope 123 'x' >/dev/null 2>&1; is 'unknown PO: exit 2' "$?" 2
exit $bad
