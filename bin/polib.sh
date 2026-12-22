#!/usr/bin/env bash
# polib.sh — shared helpers for the po-* CLIs (product-owner agents, T1412). Source it, never execute it.
#   po_dir <cli> <p>   print ~/agents/po-<p> (HARNESS_HOME); exit 2 with a message unless it is a PO folder
#   po_list            print every PO name, one per line
#   po_done <p>        print $PO_PAPERS/<p>/done, where finished requests go (T1603)
#   po_pack <p>        print the context pack po-run puts in the run's prompt (T2270)
# shellcheck source=/dev/null
[ -n "${HARNESS_ENV_LOADED:-}" ] && [ -n "${PO_PAPERS:-}" ] || . "$(dirname "${BASH_SOURCE[0]}")/env.sh"
: "${HARNESS_HOME:=$HOME/agents}"

po_dir() {
  local cli="$1" p="${2:-}"
  case "$p" in ''|-*|*[!a-z0-9-]*) echo "$cli: expected a PO name like mooblox, got '$p'" >&2; return 2 ;; esac
  [ -r "$HARNESS_HOME/po-$p/BRIEF.md" ] && [ -d "$HARNESS_HOME/po-$p/inbox" ] ||
    { echo "$cli: no PO '$p' ($HARNESS_HOME/po-$p); known: $(po_list | paste -sd' ' -)" >&2; return 2; }
  printf '%s\n' "$HARNESS_HOME/po-$p"
}

po_list() {
  local d
  for d in "$HARNESS_HOME"/po-*/; do
    [ -r "$d/BRIEF.md" ] && [ -d "$d/inbox" ] && basename "$d" | sed 's/^po-//'
  done
}

po_done() { printf '%s\n' "$PO_PAPERS/$1/done"; }

# po_part <title> <file> [<n>]: one pack section, the file or its last n lines.
po_part() {
  [ -r "$2" ] || return 0
  printf '\n## %s (%s)\n' "$1" "$2"
  if [ -n "${3:-}" ]; then tail -n "$3" "$2"; else cat "$2"; fi
}

po_pack() {
  local d="$HARNESS_HOME/po-$1" mem="${MEMORY_HOME:-$HOME/memory}/domains/$1" f card open
  printf '# Context pack (po-run, %s)\n' "$(date -Is)"
  printf 'Your state at the start of this run, read for you by po-run: no need to open these files again.\n'
  printf '\n## Requests in current/ (oldest first)\n'
  printf '`current/` is read-only in this run: po-run files each request to `done/` after you exit; do not move or edit them.\n'
  for f in "$d"/current/*.md; do [ -e "$f" ] && po_part "request $(basename "$f")" "$f"; done
  for f in "$mem"/inbox/*; do [ -f "$f" ] && po_part "memory inbox note to fold" "$f"; done
  card="$mem/DOMAIN.md"; [ -r "$card" ] || card="$d/state/PROJECT.md"
  po_part card "$card"
  grep -q 'discord-liaison/RULES.md' "$d/BRIEF.md" 2>/dev/null && po_part "Discord rules" "$HARNESS_HOME/discord-liaison/RULES.md"
  po_part BACKLOG "$d/state/BACKLOG.md"
  po_part REPO "$d/state/REPO.md"
  po_part "RUNS, last 20 lines" "$d/state/RUNS.md" 20
  f="${AGENT_WORK:-$HOME/agent-work}/decisions/$1.md"; [ -r "$f" ] || f="$mem/ledger.md"
  po_part "ledger, last 40 lines" "$f" 40
  open=$(timeout 20 po-work "$1" list 2>&1)
  printf '\n## po-work %s list (open work)\n%s\n' "$1" "${open:-(none)}"
}
