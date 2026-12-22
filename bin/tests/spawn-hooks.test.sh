#!/usr/bin/env bash
# T1754-A: the spawn hooks (adapters/claude/hooks spawn-context, agent-spawn-gate), their fragment
# wiring, and merge-settings.py keeping effortLevel. Stub harness/memory and temp dirs only: no real store,
# transcript or settings.json is read or written (the selftest proves the stubs answer).
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$here/lib/assert.sh"
AG="$(dirname "$(dirname "$here")")"; HK="$AG/adapters/claude/hooks"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export XDG_RUNTIME_DIR="$T/run" HOME="$T/home"; mkdir -p "$XDG_RUNTIME_DIR" "$HOME" "$T/bin"

cat >"$T/bin/harness" <<'EOF'
#!/usr/bin/env bash
[ -n "${STUB_HARNESS_FAIL:-}" ] && exit 1
echo "Machine now: STUB"; echo "Worker rules: stub"
EOF
cat >"$T/bin/memory" <<'EOF'
#!/usr/bin/env bash
echo "$MEMORY_WORKER $*" >"$STUB_MEM_LOG"
printf '# memory: core\nCORE CARD\n\n'
for d in "${@:2}"; do printf '# memory: %s\n%s card\n' "$d" "$d"; [ -n "${STUB_MEM_BIG:-}" ] && head -c 12000 /dev/zero | tr '\0' x; echo; done
EOF
chmod +x "$T/bin/harness" "$T/bin/memory"
export SPAWN_CONTEXT_BIN="$T/bin" STUB_MEM_LOG="$T/mem.log"

TP="$T/parent.jsonl"
agent_row() { python3 -c 'import json,sys; print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use",
  "name": "Agent", "id": sys.argv[1], "input": {"description": "fixture", "prompt": sys.argv[2], "subagent_type": "worker"}}]}}))' "$@"; }
ran() { python3 -c 'import json,sys; print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": sys.argv[1]}]},
  "toolUseResult": {"isAsync": True, "status": "async_launched", "agentId": sys.argv[2], "description": "fixture", "prompt": sys.argv[3]}}))' "$@"; }
launch() { agent_row "$1" "$3"; ran "$1" "$2" "$3"; }  # <tool id> <agent id> <prompt>: a background launch
sas() { printf '{"hook_event_name":"SubagentStart","agent_id":"%s","agent_type":"worker","transcript_path":"%s","cwd":"%s"}' "$1" "$TP" "$T"; }
ctx() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hookSpecificOutput"]["additionalContext"])' "$T/out"; }
spawn() { : >"$STUB_MEM_LOG"; echo "$1" | "$HK/spawn-context" >"$T/out"; echo $?; }

# Selftest: the hook reads the stub harness, not the real one.
launch tu0 a0 "do a thing" >"$TP"
is "selftest: exit 0" "$(spawn "$(sas a0)")" 0
ev "selftest: the stub harness answers" 'ctx | grep -q "Machine now: STUB"'
[ "$bad" = 0 ] || { echo "selftest failed: no case runs"; exit 1; }

# 1. spawn-context
ev "context: no Memory: line gives the worker context only" '[ "$(ctx)" = "$(printf "Machine now: STUB\nWorker rules: stub")" ] && [ ! -s "$STUB_MEM_LOG" ]'
launch tu1 a1 "$(printf 'Fix it.\nMemory: memory load alpha; memory load beta\n')" >>"$TP"
spawn "$(sas a1)" >/dev/null
ev "context: inline Memory: line loads its cards as a worker" 'grep -qx "1 load alpha beta" "$STUB_MEM_LOG" && ctx | grep -qx "alpha card" && ctx | grep -qx "beta card"'
ev "context: the core card is not printed again" '! ctx | grep -q "CORE CARD"'
printf 'Goal\nMemory: memory load gamma\n' >"$T/brief.md"
launch tu2 a2 "Your brief is the file $T/brief.md. Read it whole." >>"$TP"
spawn "$(sas a2)" >/dev/null
ev "context: a brief file named in the prompt gives its Memory: cards" 'ctx | grep -q "Machine now: STUB" && ctx | grep -qx "gamma card"'
launch tu3 a3 "Memory: memory load delta" >>"$TP"
STUB_MEM_BIG=1 spawn "$(sas a3)" >/dev/null
ev "context: over 10,000 characters, the machine line plus one memory load line" \
  'ctx | grep -q "Machine now: STUB" && ctx | grep -q "run \`memory load delta\`" && [ "$(ctx | wc -c)" -lt 10000 ]'
is "context: no agent_id is 0 B" "$(spawn '{"hook_event_name":"SubagentStart"}')$(wc -c <"$T/out")" "00"
launch tu4 a4 "x" >>"$TP"
is "context: a failing harness is 0 B, exit 0" "$(STUB_HARNESS_FAIL=1 spawn "$(sas a4)")$(wc -c <"$T/out")" "00"
mkdir -p "$T/parent/subagents"; launch tu5 a5 "Memory: memory load epsilon" >"$T/parent/subagents/agent-aplanner.jsonl"
spawn "$(sas a5)" >/dev/null
ev "context: a nested spawn finds its brief in the spawning sub-agent's transcript" 'ctx | grep -qx "epsilon card"'
{ agent_row tu6 "Memory: memory load zeta"; agent_row tu7 "Memory: memory load eta"; ran tu7 a7 "Memory: memory load eta"; ran tu6 a6 "Memory: memory load zeta"; } >>"$TP"
spawn "$(sas a7)" >/dev/null; seven=$(ctx); spawn "$(sas a6)" >/dev/null; six=$(ctx)
ev "context: two launches at once each get their own card, whatever the order" 'grep -qx "eta card" <<<"$seven" && grep -qx "zeta card" <<<"$six"'
agent_row tu8 "Memory: memory load theta" >>"$TP"
spawn "$(sas a8)" >/dev/null
ev "context: a foreground launch, no result yet, is the one open call" 'ctx | grep -qx "theta card"'
agent_row tu9 "Memory: memory load iota" >>"$TP"
spawn "$(sas a9)" >/dev/null
ev "context: two open calls: no card rather than another agent's" '! ctx | grep -q " card"'
is "context: bad JSON is 0 B, exit 0" "$(spawn 'nope')$(wc -c <"$T/out")" "00"

# 2. agent-spawn-gate lints the brief the prompt names (T2383)
deny() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["hookSpecificOutput"]; assert d["permissionDecision"]=="deny"; print(d["permissionDecisionReason"])' "$T/out"; }
mkdir -p "$T/briefs"; : >"$T/briefs/T9-x.md"; : >"$T/notes.md"
lint() { printf '#!/usr/bin/env bash\necho "$*" >"%s/lint.log"\n%s\n' "$T" "$1" >"$T/lint"; chmod +x "$T/lint"; }
lpre() { rm -f "$T/lint.log"; python3 -c 'import json,sys; print(json.dumps({"tool_name": "Agent",
  "tool_input": {"description": sys.argv[1], "prompt": sys.argv[2]}}))' "$1" "$2" \
  | BRIEF_LINT_BIN="$T/lint" "$HK/agent-spawn-gate" >"$T/out"; echo $?; }
lint 'echo "FAIL $1: missing claim, report"; exit 1'
is "lint: a red brief exits 0" "$(lpre "T9 x" "Your brief: $T/briefs/T9-x.md, read it.")" 0
ev "lint: a red brief is denied with its FAIL line and the way out" \
  'deny | grep -qF "brief-lint: FAIL $T/briefs/T9-x.md: missing claim, report" && deny | grep -q "brief.template.md"'
lint 'echo "WARN $1: sets a time limit"; exit 0'; lpre "T9" "Brief $T/briefs/T9-x.md" >/dev/null
ev "lint: a WARN-only brief is allowed" '[ ! -s "$T/out" ] && [ -e "$T/lint.log" ]'
lint 'echo "FAIL x"; exit 1'; lpre "T9" "Fix the typo in README, no brief." >/dev/null
ev "lint: no brief path is allowed without calling brief-lint" '[ ! -s "$T/out" ] && [ ! -e "$T/lint.log" ]'
lpre "T9" "Read $T/notes.md and $T/briefs/absent.md" >/dev/null
ev "lint: a .md outside briefs/ or a missing brief is not linted" '[ ! -s "$T/out" ] && [ ! -e "$T/lint.log" ]'
lint 'echo boom; exit 2'; lpre "T9" "Brief $T/briefs/T9-x.md" >/dev/null
ev "lint: a broken brief-lint allows" '[ ! -s "$T/out" ]'
lint 'sleep 5; exit 1'; s=$(date +%s%N); lpre "T9" "Brief $T/briefs/T9-x.md" >/dev/null; ms=$(( ($(date +%s%N) - s) / 1000000 ))
ev "lint: a slow brief-lint allows in under 1.5 s (${ms} ms)" '[ ! -s "$T/out" ] && [ "$ms" -lt 1500 ]'

# 3. fragment wiring and merge-settings.py
cat >"$T/settings.json" <<'EOF'
{"permissions": {"allow": ["Bash"], "deny": ["Bash(x)"]}, "model": "opus", "effortLevel": "medium", "autoMode": {"on": true},
 "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "keep-me"}]}]}}
EOF
python3 "$AG/adapters/claude/merge-settings.py" install "$T/settings.json" "$AG/adapters/claude/settings.fragment.json" '$HOME/agents' >/dev/null
ev "fragment: SubagentStart spawn-context, PreToolUse Agent hooks wired, no retired one" 'python3 - "$T/settings.json" <<'"'"'EOF'"'"'
import json, sys
h = json.load(open(sys.argv[1]))["hooks"]
cmds = lambda ev, m=None: [x["command"] for g in h[ev] if m is None or g.get("matcher") == m for x in g["hooks"]]
assert "$HOME/agents/adapters/claude/hooks/spawn-context" in cmds("SubagentStart")
assert cmds("PreToolUse", "Agent") == ["$HOME/agents/adapters/claude/hooks/agent-spawn-gate"]
assert not [c for ev in h for c in cmds(ev) if __import__("os").path.realpath(__import__("os").path.expandvars(c.split()[0])).endswith("hooks/retired")]
assert h["Stop"][0]["hooks"][0]["command"] == "keep-me"
EOF'
python3 -c 'import json,sys; f=json.load(open(sys.argv[1])); f.update(effortLevel="high", model="fable", autoMode={"on": False}); json.dump(f, open(sys.argv[2], "w"))' \
  "$AG/adapters/claude/settings.fragment.json" "$T/frag.json"
python3 "$AG/adapters/claude/merge-settings.py" install "$T/settings.json" "$T/frag.json" '$HOME/agents' >/dev/null
ev "merge: effortLevel medium, model, autoMode and allow rules survive a fragment that says otherwise" 'python3 -c "
import json,sys; s=json.load(open(sys.argv[1]))
assert s[\"effortLevel\"]==\"medium\" and s[\"model\"]==\"opus\" and s[\"autoMode\"]=={\"on\": True} and s[\"permissions\"][\"allow\"]==[\"Bash\"]" "$T/settings.json"'
is "merge: a second merge is no change" \
  "$(python3 "$AG/adapters/claude/merge-settings.py" install "$T/settings.json" "$AG/adapters/claude/settings.fragment.json" '$HOME/agents')" "no changes"

exit $bad
