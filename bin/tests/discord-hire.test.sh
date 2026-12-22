#!/usr/bin/env bash
# T2117 discord-hire: a hire also makes the project's memory domain (card, OWNER, domains.map rows), once, so its
# workers' `memory note --domain <id>` is accepted. Fixture-only (FLEET §5.6): bwrap --unshare-net with the real
# ~/agents and ~/memory read-only, HARNESS_HOME and MEMORY_HOME in a temp dir, fake pc, systemctl and chat.
# T2120: the hire commits its own memory files as `discord-hire:`, so `memory apply` never books them as an edit from outside.
set -uo pipefail
SELF=$(readlink -f "$0"); BIN=$(cd "$(dirname "$SELF")/.." && pwd)
if [ -z "${HIRE_SANDBOXED:-}" ]; then
  REAL_HOME=$(readlink -f "${HARNESS_HOME:-$HOME/agents}"); REAL_MEM=$(readlink -f "$HOME/memory")
  exec bwrap --dev-bind / / --ro-bind "$REAL_HOME" "$REAL_HOME" --ro-bind "$REAL_MEM" "$REAL_MEM" --unshare-net \
    --setenv HIRE_SANDBOXED 1 --setenv REAL_MEM "$REAL_MEM" -- bash "$SELF"
fi
. "$BIN/tests/lib/assert.sh"

WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
H="$WORK/agents"; M="$WORK/memory"; F="$WORK/fake"
mkdir -p "$H" "$M/domains" "$F" "$WORK/liaison"
cp -r "$BIN/../po-template" "$H/po-template"
printf '{"seats": [\n  {"id": "owner", "name": "You", "role": "owner", "parent": null, "wake": null, "match": null}\n]}\n' >"$H/org.json"
printf '{"router": "po-r", "projects": []}\n' >"$WORK/projects.json"
printf '# map\nseat:orchestrator                     orchestrator            owner\n' >"$M/domains.map"
: >"$WORK/enabled"
printf '#!/bin/sh\necho "$3" >>%s\n' "$WORK/enabled" >"$F/pc"
printf '#!/bin/sh\ngrep -qx "$3" %s && echo enabled || { echo disabled; exit 1; }\n' "$WORK/enabled" >"$F/systemctl"
printf '#!/bin/sh\nexit 0\n' >"$F/chat"
chmod +x "$F"/*
export HARNESS_HOME="$H" HARNESS_ENV_LOADED=1 HARNESS_CONFIG=/dev/null AGENT_WORK="$WORK/work" PO_PAPERS="$WORK/work/po" \
  LIAISON_REGISTRY="$WORK/projects.json" LIAISON_PO_HOME="$H" LIAISON_HOME="$WORK/liaison" ORG_FILE="$H/org.json" ORG_LOCAL_FILE="$WORK/org.local.json" \
  PC="$F/pc" SYSTEMCTL="$F/systemctl" CHAT="$F/chat" MEMORY_HOME="$M" PATH="$BIN:$PATH"
unset CHAT_SEAT
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=fixture GIT_AUTHOR_EMAIL=fixture@example.invalid \
  GIT_COMMITTER_NAME=fixture GIT_COMMITTER_EMAIL=fixture@example.invalid
git -C "$M" init -q -b main && git -C "$M" add -A && git -C "$M" commit -q -m seed

ev "sandbox: the real memory store is read-only" "! touch '$REAL_MEM/.t2117' 2>/dev/null"

hire() { "$BIN/discord-hire" "$@" >>"$WORK/out" 2>&1; }
hire new-one "New One" --thread 555 --repo Org/New-One; is "hire exits 0" "$?" 0
ev "card made" "[ -s '$M/domains/new-one/DOMAIN.md' ]"
is "card names the project" "$(head -1 "$M/domains/new-one/DOMAIN.md")" "# new-one: project memory (New One, a Discord project)"
is "OWNER is the manager" "$(cat "$M/domains/new-one/OWNER" 2>/dev/null)" po-new-one
ev "map: manager folder" "grep -qE '^$H/po-new-one[[:space:]]+new-one\$' '$M/domains.map'"
ev "map: seat" "grep -qE '^seat:new-one[[:space:]]+new-one\$' '$M/domains.map'"
ev "seat lands in the local org file, the tracked one untouched" "grep -q '\"id\": \"new-one\"' '$WORK/org.local.json' && ! grep -q new-one '$H/org.json'"
ev "map: clone" "grep -qE '^~/projects/collab/New-One[[:space:]]+new-one\$' '$M/domains.map'"
(cd "$WORK" && memory note --domain new-one "a lesson for the new domain" >/dev/null 2>&1); is "memory note --domain accepted" "$?" 0

before=$(cat "$M/domains.map" "$M/domains/new-one/DOMAIN.md")
hire new-one "New One" --thread 555; is "re-run exits 0" "$?" 0
is "re-run changes nothing" "$(cat "$M/domains.map" "$M/domains/new-one/DOMAIN.md")" "$before"

mkdir -p "$M/domains/kept"; echo "# kept: its own card" >"$M/domains/kept/DOMAIN.md"
hire kept "Kept" --thread 556; is "hire with a card exits 0" "$?" 0
is "existing card left alone" "$(cat "$M/domains/kept/DOMAIN.md")" "# kept: its own card"
ev "no clone row without a repo" "! grep -q 'null' '$M/domains.map'"

hire Bad_Id "Bad" --thread 557; is "refused hire exits 2" "$?" 2
ev "refused hire makes no domain" "[ ! -e '$M/domains/Bad_Id' ] && ! grep -q Bad_Id '$M/domains.map'"

labels() { git -C "$M" log --format='%s' --name-only "$@" | awk 'NF==0{next} /^[a-z-]+: /{s=$1; next} {print s, $0}'; }
row="$WORK/owner-proj                    owner-proj"
echo "$row" >>"$M/domains.map"
hire fleet-two "Fleet Two" --thread 558; is "hire on a dirty map exits 0" "$?" 0
(export HOME="$WORK/home"; mkdir -p "$HOME"; S=$(memory stage) && memory apply "$S" >>"$WORK/out" 2>&1)
ev "hire's card and OWNER committed as discord-hire" \
  "labels | grep -qx 'discord-hire: domains/fleet-two/DOMAIN.md' && labels | grep -qx 'discord-hire: domains/fleet-two/OWNER'"
ev "hire's map rows committed as discord-hire" "git -C '$M' log --format=%s -p --grep '^discord-hire: memory domain fleet-two' -- domains.map | grep -q '^+seat:fleet-two'"
ev "the hire commit leaves his hand edit out" "! git -C '$M' log -p --grep '^discord-hire: ' -- domains.map | grep -qF 'owner-proj'"
ev "a hand edit to the map gets its own commit, as fleet" "git -C '$M' log -p --grep '^fleet: ' -- domains.map | grep -qxF '+$row'"
ev "no owner commit holds the hire's rows or card" "! git -C '$M' log -p --grep '^owner: ' | grep -qE '^\+.*fleet-two'"
ev "the store is clean after apply" "[ -z \"\$(git -C '$M' status --porcelain -- domains.map domains/fleet-two)\" ]"
[ "$bad" = 0 ] || cat "$WORK/out"
exit $bad
