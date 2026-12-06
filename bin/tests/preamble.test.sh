#!/usr/bin/env bash
# T2378: agent-run and pcbench build the preamble from AGENTS.md at run time; no generated copy is tracked.
# Sandbox only: HOME is a temp dir, agent-run runs --dry-run (no model, no lock, no logs).
# PREAMBLE_TEST_ROOT: the harness tree under test (default this repo); PREAMBLE_ALLOW: the tracked-copy allowlist.
set -uo pipefail
ROOT="${PREAMBLE_TEST_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
# 2026-12-07 T2378: both copies stay tracked until D16 untracks them; this list never grows.
ALLOW="${PREAMBLE_ALLOW-AGENT-PREAMBLE.md bench/TRIAL-PREAMBLE.md}"
fail=0
t() { printf '%-64s' "preamble: $1"; }
ok() { echo OK; }
no() { echo "FAIL — $1"; fail=1; }

SB="$(mktemp -d)"
trap 'rm -rf "$SB"' EXIT
mkdir -p "$SB/agents/bin" "$SB/agents/bench" "$SB/agents/demo"
cp "$ROOT/bin/agent-run" "$ROOT/bin/fleetlib.sh" "$ROOT/bin/env.sh" "$SB/agents/bin/"
printf '# head\n' >"$SB/agents/AGENT-PREAMBLE.head.md"
printf '# Fleet contract fixture\n' >"$SB/agents/AGENTS.md"
printf 'trial head\n' >"$SB/agents/bench/TRIAL-PREAMBLE.head.md"
printf 'do nothing\n' >"$SB/agents/demo/BRIEF.md"
dry() { env -i HOME="$SB" PATH=/usr/bin:/bin bash "$SB/agents/bin/agent-run" --dry-run demo 2>&1; }

t "dry run prints head + AGENTS.md"
out="$(dry)"; [ "$out" = "$(printf '# head\n# Fleet contract fixture')" ] && ok || no "$out"

t "a line added to AGENTS.md appears in the next dry run"
printf 'NEW-RULE-T2378\n' >>"$SB/agents/AGENTS.md"
dry | grep -qx 'NEW-RULE-T2378' && ok || no "$(dry)"

t "dry run starts nothing (no logs, state, REPORT.md)"
[ -z "$(ls -A "$SB/agents/demo" | grep -vx BRIEF.md)" ] && ok || no "$(ls -A "$SB/agents/demo")"

t "missing AGENTS.md: refused, exit 1"
mv "$SB/agents/AGENTS.md" "$SB/agents/AGENTS.off"
out="$(dry)"; rc=$?; mv "$SB/agents/AGENTS.off" "$SB/agents/AGENTS.md"
[ "$rc" = 1 ] && grep -q 'cannot build the preamble' <<<"$out" && ok || no "rc=$rc $out"

t "pcbench trial preamble = head + AGENTS.md + trial head"
got="$(HOME="$SB" python3 - "$ROOT/bin/pcbench" <<'EOF'
import sys
from importlib.machinery import SourceFileLoader
sys.stdout.write(SourceFileLoader("pcbench", sys.argv[1]).load_module().trial_preamble())
EOF
)"
[ "$got" = "$(cat "$SB/agents/AGENT-PREAMBLE.head.md" "$SB/agents/AGENTS.md" "$SB/agents/bench/TRIAL-PREAMBLE.head.md")" ] \
  && ok || no "$got"

t "no tracked generated copy of AGENTS.md (allowlist: ${ALLOW:-none})"
head1="$(head -1 "$ROOT/AGENTS.md")"
copies="$(git -C "$ROOT" grep -lF -- "$head1" 2>/dev/null | grep -vx AGENTS.md | grep -vxF -f <(tr ' ' '\n' <<<"$ALLOW" | grep .))"
[ -z "$copies" ] && ok || no "tracked: $copies (generate at run time, do not commit a copy)"

exit $fail
