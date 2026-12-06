#!/usr/bin/env bash
# orchestrator-pulse --dry-run prints the turn with the po-status line (POs that need him only) and touches nothing (T2389).
# Fixture only: HARNESS_HOME, PULSE_LOG are temp; tmux, pc, systemctl stubbed, so no key reaches a real session.
set -uo pipefail
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; . "$B/tests/lib/assert.sh"; bad=0
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/stubs" "$T/agents/po-fx/inbox" "$T/agents/po-ok/inbox"
: >"$T/agents/po-fx/BRIEF.md"; : >"$T/agents/po-ok/BRIEF.md"
echo 'ESCALATE: fx needs a decision on X' >"$T/agents/po-fx/REPORT.md"
for s in pc systemctl tmux; do printf '#!/bin/sh\necho "%s $*" >>"%s/argv"\n[ %s = pc ] && echo "[]"\nexit 0\n' "$s" "$T" "$s" >"$T/stubs/$s"; done
chmod +x "$T/stubs/"*
ev 'selftest: tmux is the stub' '[ "$(PATH="$T/stubs:$PATH" command -v tmux)" = "$T/stubs/tmux" ]'
out=$(HARNESS_HOME="$T/agents" PATH="$T/stubs:$PATH" PULSE_LOG="$T/pulse.log" PULSE_SESSION="fx-none-$$" PULSE_ESCALATIONS="$T/esc" \
  "$B/orchestrator-pulse" --dry-run 2>&1)
case "$out" in *"po-status: 2 POs, 1 need you: po-fx escalates") ok 'dry-run turn ends with the po-status line';;
  *) nok 'dry-run turn ends with the po-status line' "$out";; esac
ev 'dry-run typed nothing' '! grep -q send-keys "$T/argv" 2>/dev/null'
ev 'dry-run wrote no log or queue snapshot' '[ ! -e "$T/pulse.log" ] && [ ! -e "$T/pulse-queue.json" ]'
exit $bad
