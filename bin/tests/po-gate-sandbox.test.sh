#!/usr/bin/env bash
# T2301 po-gate's bwrap (unit mode): writes only each PO's inbox and its state folder; keys, BRIEF, state, bin and the
# rest of /home are read-only or hidden. Fixture-only: temp HARNESS_HOME and keys, no listener, no network.
set -uo pipefail
BIN=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
. "$BIN/tests/lib/assert.sh"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export HARNESS_HOME="$WORK/agents" PO_GATE_KEYS="$WORK/cfg/po-gate/keys.json" PO_GATE_STATE="$WORK/state"
mkdir -p "$HARNESS_HOME/po-a/inbox" "$HARNESS_HOME/po-a/state"; echo brief >"$HARNESS_HOME/po-a/BRIEF.md"
# The sandbox's bwrap argv, with the server swapped for a probe that tries each write and lists what got through.
out=$(python3 - "$BIN/po-gate" <<'PY'
import importlib.machinery, importlib.util, os, subprocess, sys
l = importlib.machinery.SourceFileLoader("gate", sys.argv[1]); g = importlib.util.module_from_spec(importlib.util.spec_from_loader("gate", l)); l.exec_module(g)
cap = []
os.execv = lambda p, a: cap.append(a)
g.sandbox()
a = cap[0][:cap[0].index("/usr/bin/python3")]
H, home = os.environ["HARNESS_HOME"], os.path.expanduser("~")
for name, t in [("brief", f"{H}/po-a/BRIEF.md"), ("state", f"{H}/po-a/state/x"), ("inbox", f"{H}/po-a/inbox/x"),
                ("tmp", f"{H}/po-a/.inbox-tmp/x"), ("gatestate", os.environ["PO_GATE_STATE"] + "/x"),
                ("keys", os.environ["PO_GATE_KEYS"]), ("bin", g.BIN + "/x"), ("home", f"{home}/.po-gate-probe")]:
    if subprocess.run(a + ["/bin/sh", "-c", f'echo >>"{t}"'], capture_output=True).returncode == 0:
        print(name)
if subprocess.run(a + ["/bin/sh", "-c", f'ls "{home}/.ssh" "{home}/.config/pc-harness/config.env"'], capture_output=True).returncode == 0:
    print("seen")
PY
)
is 'sandbox writes only inbox, .inbox-tmp and its state' "$(echo $out)" 'inbox tmp gatestate'
ev 'nothing reached the real home' '[ ! -e "$HOME/.po-gate-probe" ]'
exit $bad
