#!/usr/bin/env bash
# polib.sh — shared helpers for the po-* CLIs (product-owner agents, T1412). Source it, never execute it.
#   po_dir <cli> <p>   print ~/agents/po-<p> (HARNESS_HOME); exit 2 with a message unless it is a PO folder
#   po_list            print every PO name, one per line
#   po_done <p>        print $PO_PAPERS/<p>/done, where finished requests go (T1603)
#   po_pack <p>        print the context pack po-run puts in the run's prompt (T2270); each file cut at PO_PACK_CAP bytes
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

# po_cut <title> <file> [<n>]: one pack section, the file (its last n lines with n), over PO_PACK_CAP bytes cut at a line
# with a pointer (a tail keeps its newest lines). 8 KB: every capped state file (PROJECT.md 6 KB) fits whole.
po_cut() {
  local cap="${PO_PACK_CAP:-8192}" n
  [ -r "$2" ] || return 0
  n=$({ if [ -n "${3:-}" ]; then tail -n "$3" "$2"; else cat "$2"; fi; } | wc -c)
  printf '\n## %s (%s)\n' "$1" "$2"
  if [ "$n" -le "$cap" ]; then
    if [ -n "${3:-}" ]; then tail -n "$3" "$2"; else cat "$2"; fi
  elif [ -n "${3:-}" ]; then
    printf '[cut: the newest %s of %s bytes below; read %s for the rest]\n' "$cap" "$n" "$2"; tail -n "$3" "$2" | tail -c "$cap" | sed 1d
  else
    head -c "$cap" "$2" | sed '$d'; printf '[cut at %s of %s bytes; read %s for the rest]\n' "$cap" "$n" "$2"
  fi
}

po_pack() {
  local d="$HARNESS_HOME/po-$1" mem="${MEMORY_HOME:-$HOME/memory}/domains/$1" f card ctx open
  printf '# Context pack (po-run, %s)\n' "$(date -Is)"
  printf 'Your state at the start of this run, read for you by po-run: do not read these files again; open one only where\n'
  printf 'the pack says it was cut, or for what it does not hold.\n'
  printf '\n## Requests in current/ (oldest first)\n'
  printf '`current/` is read-only in this run: po-run files each request to `done/` after you exit; do not move or edit them.\n'
  for f in "$d"/current/*.md; do [ -e "$f" ] && po_cut "request $(basename "$f")" "$f"; done
  for f in "$mem"/inbox/*; do [ -f "$f" ] && po_cut "memory inbox note to fold" "$f"; done
  card="$mem/DOMAIN.md"; [ -r "$card" ] || card="$d/state/PROJECT.md"
  po_cut card "$card"
  grep -q 'discord-liaison/RULES.md' "$d/BRIEF.md" 2>/dev/null && po_cut "Discord rules" "$HARNESS_HOME/discord-liaison/RULES.md"
  po_cut BACKLOG "$d/state/BACKLOG.md"
  po_cut REPO "$d/state/REPO.md"
  po_cut "RUNS, last 20 lines" "$d/state/RUNS.md" 20
  f="${AGENT_WORK:-$HOME/agent-work}/decisions/$1.md"; [ -r "$f" ] || f="$mem/ledger.md"
  po_cut "ledger, last 40 lines" "$f" 40
  ctx=$(grep '^context: ' "$d/REPORT.md" 2>/dev/null)
  [ -z "$ctx" ] || printf '\n## context: lines of the last REPORT.md (fix these after any owner chat answer)\n%s\n' "$ctx"
  open=$(timeout 20 po-work "$1" list 2>&1)
  printf '\n## po-work %s list (open work)\n%s\n' "$1" "${open:-(none)}"
}
