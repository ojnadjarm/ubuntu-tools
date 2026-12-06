#!/usr/bin/env bash
# TSP-005: agent-run records tokens and a tool histogram per run in logs/index.tsv.
# Sandbox only (AGENTS.md §5.6): HOME is a temp dir, `claude`, `notify-owner`, `pc` and `sudo` are stubs on
# the fleet PATH, so no model call, no push and no live agent folder is touched. A selftest
# proves the stubs are the ones that run before any agent-run is invoked.
set -uo pipefail
BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT="$(cd "$BIN/.." && pwd)"
fail=0
t() { printf '%-56s' "agent-run: $1"; }
ok() { echo OK; }
no() { echo "FAIL — $1"; fail=1; }

SB="$(mktemp -d)"
trap 'rm -rf "$SB"' EXIT
mkdir -p "$SB/agents/bin" "$SB/agents/adapters/claude" "$SB/agents/demo"
cp "$BIN/agent-run" "$BIN/agent-exec" "$BIN/fleetlib.sh" "$BIN/env.sh" "$SB/agents/bin/"
cp -r "$BIN/guards" "$SB/agents/bin/guards"
cp "$ROOT/adapters/claude/run" "$SB/agents/adapters/claude/run"
printf 'preamble\n' >"$SB/agents/AGENT-PREAMBLE.head.md"; : >"$SB/agents/AGENTS.md"
printf 'do nothing\n' >"$SB/agents/demo/BRIEF.md"

cat >"$SB/agents/bin/notify-owner" <<'EOS'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$HOME/notify.log"
EOS

cat >"$SB/agents/bin/claude" <<'EOS'
#!/usr/bin/env bash
# Canned stream stub: no model, no network. Records its flags for the test.
printf '%s\n' "$*" >>"$HOME/claude-args.log"
env | grep '^X_TOKEN=' >>"$HOME/claude-env.log"
[ -e /proc/$$/fd/8 ] && echo fd8 >>"$HOME/fd.log"
[ -e "$HOME/sleep-mode" ] && exec sleep 47471
[ -e "$HOME/fail-mode" ] && exit 3
case "$*" in
  *"stream-json"*)
    cat <<'JSON'
{"type":"system","subtype":"init","session_id":"stub"}
{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash"},{"type":"text","text":"hi"}]}}
{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash"}]}}
{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Read"}]}}
{"type":"result","subtype":"success","session_id":"stub","result":"done","usage":{"input_tokens":1234,"output_tokens":567,"cache_read_input_tokens":89012,"cache_creation_input_tokens":345}}
JSON
    ;;
  *) printf '%s\n' '{"type":"result","result":"done","usage":{"input_tokens":1234,"output_tokens":567,"cache_read_input_tokens":89012}}' ;;
esac
EOS
chmod +x "$SB/agents/bin/notify-owner" "$SB/agents/bin/claude"

# T511: recording pc/sudo shim, first on every sandbox PATH; the real ones are never reachable.
cat >"$SB/agents/bin/live-shim" <<'EOS'
#!/usr/bin/env bash
# Recording shim: logs the call, runs nothing live, prints nothing.
printf '%s %s\n' "${0##*/}" "$*" >>"$SHIM_LOG"
EOS
chmod +x "$SB/agents/bin/live-shim"
ln -s live-shim "$SB/agents/bin/pc"; ln -s live-shim "$SB/agents/bin/sudo"
export SHIM_LOG="$SB/shim.log"
SB_PATH="$SB/agents/bin:/usr/bin:/bin"

run_agent() {  # run_agent [HARNESS_AGENT value]
  env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb SHIM_LOG="$SHIM_LOG" \
      HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" HARNESS_AGENT="${1:-claude}" ${NO_PUSH:+AGENT_RUN_NO_PUSH=1} \
      bash "$SB/agents/bin/agent-run" demo >/dev/null 2>"$SB/stderr.log"
}
idx="$SB/agents/demo/logs/index.tsv"

t "selftest: the sandbox runs the stubs, never the real claude"
sb_claude="$(env -i HOME="$SB" PATH=/usr/bin:/bin bash -c \
  '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; command -v claude')"
{ [ "$sb_claude" = "$SB/agents/bin/claude" ] && grep -q 'Canned stream stub' "$sb_claude"; } \
  && ok || { no "PATH would reach $sb_claude"; echo "aborting"; exit 1; }

t "T511 selftest: pc and sudo resolve to the recording shim"
fleet_hits="$(env -i HOME="$SB" PATH=/usr/bin:/bin SHIM_LOG="$SHIM_LOG" bash -c \
  '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; pc selftest; sudo -n true; command -v pc')"
sb_hits="$(env -i PATH="$SB_PATH" SHIM_LOG="$SHIM_LOG" bash -c 'pc selftest; sudo -n true; command -v pc sudo')"
{ [ "$fleet_hits" = "$SB/agents/bin/pc" ] &&
  [ "$sb_hits" = "$(printf '%s\n' "$SB/agents/bin/pc" "$SB/agents/bin/sudo")" ] &&
  [ "$(cat "$SHIM_LOG")" = "$(printf '%s\n' 'pc selftest' 'sudo -n true' 'pc selftest' 'sudo -n true')" ]; } \
  && ok || { no "fleet=$fleet_hits sb=$sb_hits log=$(cat "$SHIM_LOG" 2>&1)"; echo "aborting"; exit 1; }
: >"$SHIM_LOG"

run_agent claude

t "a fresh index.tsv header carries the five new columns"
[ "$(head -1 "$idx")" = "$(printf 'start\tend\texit\tseconds\tcost_usd\tlog\ttokens_in\ttokens_out\tcache_r\ttool_calls\thistogram')" ] \
  && ok || no "$(head -1 "$idx")"

t "the run row carries tokens, cache reads, tool calls and the histogram"
[ "$(awk -F'\t' 'NR==2{print $7,$8,$9,$10,$11}' "$idx")" = "1234 567 89012 3 Bash=2,Read=1" ] \
  && ok || no "$(awk -F'\t' 'NR==2{print}' "$idx")"

t "the adapter asks for the stream format that carries tool events"
grep -q -- '--output-format stream-json' "$SB/claude-args.log" &&
  grep -q -- '--verbose' "$SB/claude-args.log" && ok || no "$(cat "$SB/claude-args.log")"

t "TSP-013: lean headless flags, contract appended once"
{ grep -q -- '--strict-mcp-config --tools Bash,Read,Edit,Write --settings {"claudeMdExcludes":\["'"$SB"'/CLAUDE.md"\]}' \
    "$SB/claude-args.log" && grep -q -- '--append-system-prompt preamble' "$SB/claude-args.log"; } \
  && ok || no "$(cat "$SB/claude-args.log")"

t "TSP-013: AGENT_TOOLS in agent.env reaches --tools"
printf 'AGENT_TOOLS=Bash,WebFetch\n' >"$SB/agents/demo/agent.env"; : >"$SB/claude-args.log"
run_agent claude; rm -f "$SB/agents/demo/agent.env"; sed -i '$d' "$idx"
grep -q -- '--tools Bash,WebFetch ' "$SB/claude-args.log" && ok || no "$(cat "$SB/claude-args.log")"

t "T74: AGENT_WRAP in agent.env prefixes the claude command"
printf '#!/usr/bin/env bash\necho "wrap $*" >>"$HOME/wrap.log"\n[ "$1" = -- ] && shift\nexec "$@"\n' >"$SB/agents/bin/wrapstub"
chmod +x "$SB/agents/bin/wrapstub"
printf 'AGENT_WRAP="wrapstub --"\n' >"$SB/agents/demo/agent.env"; : >"$SB/claude-args.log"
run_agent claude; rm -f "$SB/agents/demo/agent.env"; sed -i '$d' "$idx"
{ grep -q '^wrap -- claude -p ' "$SB/wrap.log" && [ -s "$SB/claude-args.log" ]; } && ok || no "$(cat "$SB/wrap.log" 2>&1)"

t "T1546-G1: AGENT_ENV_KEEP in agent.env keeps its secret names"
printf 'export X_TOKEN=kept\nAGENT_ENV_KEEP=X_TOKEN\n' >"$SB/agents/demo/agent.env"; : >"$SB/claude-env.log"
run_agent claude; rm -f "$SB/agents/demo/agent.env"; sed -i '$d' "$idx"
grep -qx 'X_TOKEN=kept' "$SB/claude-env.log" && ok || no "$(cat "$SB/claude-env.log")"

t "no new money column: cost_usd stays the only one"
[ "$(head -1 "$idx" | tr '\t' '\n' | grep -ciE 'cost|usd|price|spend')" = 1 ] \
  && ok || no "$(head -1 "$idx")"

t "the stub run pushed nothing to the owner"
[ ! -s "$SB/notify.log" ] && ok || no "$(cat "$SB/notify.log")"

t "a second run appends a second row, header written once"
run_agent claude
[ "$(wc -l <"$idx")" = 3 ] && [ "$(grep -c tokens_in "$idx")" = 1 ] \
  && ok || no "$(cat "$idx")"

t "T480: header already current: no stderr, no .tmp"
run_agent claude
{ [ ! -s "$SB/stderr.log" ] && [ ! -e "$idx.tmp" ] && [ "$(grep -c tokens_in "$idx")" = 1 ]; } \
  && ok || no "$(cat "$SB/stderr.log"; ls "$SB/agents/demo/logs")"

t "the direct (no adapter) path fills the token columns too"
rm -rf "$SB/agents/demo/logs"; run_agent ""
[ "$(awk -F'\t' 'NR==2{print $7,$8,$9}' "$idx")" = "1234 567 89012" ] \
  && ok || no "$(awk -F'\t' 'NR==2{print}' "$idx")"

t "a legacy index.tsv gains the columns in the header only, rows untouched"
rm -rf "$SB/agents/demo/logs"; mkdir -p "$SB/agents/demo/logs"
printf 'start\tend\texit\tseconds\tcost_usd\tlog\n' >"$idx"
old="$(printf '2026-01-01T00:00:00+01:00\t2026-01-01T00:01:00+01:00\t0\t60\t\t/old.log')"
printf '%s\n' "$old" >>"$idx"
run_agent claude
{ [ "$(sed -n 2p "$idx")" = "$old" ] && head -1 "$idx" | grep -q 'histogram' &&
  [ "$(awk -F'\t' 'NR==3{print $7}' "$idx")" = 1234 ] && [ "$(wc -l <"$idx")" = 3 ]; } \
  && ok || no "$(cat "$idx")"

t "T480: old header migrated once, rows untouched, no stderr"
run_agent claude
{ [ "$(sed -n 2p "$idx")" = "$old" ] && [ "$(grep -c tokens_in "$idx")" = 1 ] &&
  [ "$(wc -l <"$idx")" = 4 ] && [ ! -s "$SB/stderr.log" ] && [ ! -e "$idx.tmp" ]; } \
  && ok || no "$(cat "$SB/stderr.log" "$idx")"
sed -i '$d' "$idx"

t "toolsmith-inputs reports the columns from the produced index"
[ "$(PATH="$SB_PATH" TOOLSMITH_ROOT="$SB/agents" HARNESS_HOME=/nonexistent "$BIN/toolsmith-inputs" --since 9999d \
     2>/dev/null | jq -c '[.tokens.columns_present,.tokens.agents.demo.in_per_run,
     .tokens.agents.demo.tool_histogram.Bash]')" = '[true,1234,2]' ] \
  && ok || no "$(PATH="$SB_PATH" TOOLSMITH_ROOT="$SB/agents" HARNESS_HOME=/nonexistent "$BIN/toolsmith-inputs" \
     --since 9999d 2>/dev/null | jq -c .tokens)"

t "F07: the lock fd never reaches the agent (adapter and direct)"
: >"$SB/fd.log"; run_agent claude; run_agent ""
[ ! -s "$SB/fd.log" ] && ok || no "agent saw fd 8 in $(wc -l <"$SB/fd.log") runs"

t "a failed agent pushes once"
touch "$SB/fail-mode"; : >"$SB/notify.log"; run_agent ""
[ "$(grep -c 'agent demo failed (exit 3)' "$SB/notify.log")" = 1 ] && ok || no "$(cat "$SB/notify.log")"

t "T402: AGENT_RUN_NO_PUSH=1 (ci-autofix) skips that push"
: >"$SB/notify.log"; NO_PUSH=1 run_agent ""; rm -f "$SB/fail-mode"
[ "$(tail -1 "$idx" | cut -f3)" = 3 ] && [ ! -s "$SB/notify.log" ] && ok || no "$(cat "$SB/notify.log"; tail -1 "$idx")"

t "F37: SIGTERM to the claude adapter stops the agent CLI"
touch "$SB/sleep-mode"; printf 'x\n' >"$SB/p.md"
env -i HOME="$SB" PATH="$SB_PATH" SHIM_LOG="$SHIM_LOG" PROMPT_FILE="$SB/p.md" MODEL=m \
  RAW_OUT="$SB/raw.json" META_OUT="$SB/meta.json" bash "$SB/agents/adapters/claude/run" >/dev/null 2>&1 &
ap=$!; sleep 1; kill -TERM "$ap"; wait "$ap" 2>/dev/null; sleep 0.3; rm -f "$SB/sleep-mode"
left="$(pgrep -f '[s]leep 47471')"; [ -z "$left" ] && ok || { no "sleep 47471 still running ($left)"; kill $left; }

t "T511: 0 live pc/sudo calls; the shim caught the toolsmith probes"
shim_n="$(wc -l <"$SHIM_LOG")"
{ grep -q '^pc doctor ' "$SHIM_LOG" && grep -q '^pc power ' "$SHIM_LOG" && grep -q '^pc top ' "$SHIM_LOG"; } \
  && { ok; echo "agent-run: 0 live pc/sudo calls ($shim_n recorded by the shim)"; } || no "$(cat "$SHIM_LOG")"

# T1599-M08: the adapter appends `memory load`'s text (synthetic fixture store at the sandbox's ~/memory) after the contract.
cp -r "$BIN/tests/fixtures/memory-carrier/store" "$SB/memory"; ln -s "$BIN/memory" "$SB/agents/bin/memory"
printf '@~/memory/core/CORE.md\n' >"$SB/CLAUDE.md"
mem_of() { (cd "$SB/agents/demo" && env -i HOME="$SB" PATH=/usr/bin:/bin HARNESS_CONFIG=/nonexistent MEMORY_WORKER=1 "$@" "$BIN/memory" load); }
sysp() { : >"$SB/claude-args.log"; run_agent claude; python3 -c 'import sys; a=open(sys.argv[1]).read(); \
  print(a.split("--append-system-prompt ",1)[1].rsplit(" --output-format",1)[0] if "--append-system-prompt " in a else "")' "$SB/claude-args.log"; }

t "T1599 selftest: the sandbox memory store is the fixture"
[ "$(env -i HOME="$SB" PATH=/usr/bin:/bin HARNESS_CONFIG=/nonexistent python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import memory_store; print(memory_store.home())' "$ROOT/lib")" = "$SB/memory" ] \
  && grep -q Pemberton "$SB/memory/core/CORE.md" && ok || { no "store is not the sandbox fixture"; exit 1; }

t "T1599: the system prompt is the contract, then memory load's text"
want="$(printf 'preamble\n\n%s' "$(mem_of)")"
{ [ "$(sysp)" = "$want" ] && grep -q Pemberton <<<"$want"; } && ok || no "$(cat "$SB/claude-args.log")"

t "T1599: MEMORY_DOMAINS in agent.env adds that card"
printf 'export MEMORY_DOMAINS=zebra\n' >"$SB/agents/demo/agent.env"
want="$(printf 'preamble\n\n%s' "$(mem_of MEMORY_DOMAINS=zebra)")"; got="$(sysp)"; rm -f "$SB/agents/demo/agent.env"
{ [ "$got" = "$want" ] && grep -q teal <<<"$got"; } && ok || no "$got"

t "T1599: missing store adds nothing, the run still exits 0"
mv "$SB/memory" "$SB/memory.off"
{ [ "$(sysp)" = preamble ] && [ "$(tail -1 "$idx" | cut -f3)" = 0 ]; } && ok || no "$(cat "$SB/claude-args.log")"

t "T1599: empty store adds nothing, the run still exits 0"
mkdir "$SB/memory"
{ [ "$(sysp)" = preamble ] && [ "$(tail -1 "$idx" | cut -f3)" = 0 ]; } && ok || no "$(cat "$SB/claude-args.log")"
rmdir "$SB/memory"; mv "$SB/memory.off" "$SB/memory"

t "T1599: a failing memory load adds nothing, the run still exits 0"
rm "$SB/agents/bin/memory"; printf '#!/usr/bin/env bash\necho partial\nexit 1\n' >"$SB/agents/bin/memory"; chmod +x "$SB/agents/bin/memory"
{ [ "$(sysp)" = preamble ] && [ "$(tail -1 "$idx" | cut -f3)" = 0 ]; } && ok || no "$(cat "$SB/claude-args.log")"
rm -f "$SB/agents/bin/memory" "$SB/CLAUDE.md"

t "T1599-M09: PRECHECK non-zero skips in under 1 s: 1 line, 0 model calls"
printf 'PRECHECK="test -e %s/nothing-here"\n' "$SB" >"$SB/agents/demo/agent.env"; : >"$SB/claude-args.log"; rows="$(wc -l <"$idx")"
s0=$(date +%s%N)
out="$(env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" HARNESS_AGENT=claude \
       bash "$SB/agents/bin/agent-run" demo 2>&1)"; rc=$?; ms=$(( ($(date +%s%N) - s0) / 1000000 ))
{ [ "$rc" = 0 ] && [ "$out" = "agent-run: demo skipped (PRECHECK: nothing to do)" ] && [ ! -s "$SB/claude-args.log" ] \
  && [ "$(wc -l <"$idx")" = "$rows" ] && [ "$ms" -lt 1000 ]; } && ok || no "rc $rc, $ms ms: $out"

t "T1599-M09: PRECHECK zero runs the agent as before"
printf 'PRECHECK=true\n' >"$SB/agents/demo/agent.env"; run_agent claude; rm -f "$SB/agents/demo/agent.env"
{ [ -s "$SB/claude-args.log" ] && [ "$(wc -l <"$idx")" = $((rows + 1)) ] && [ "$(tail -1 "$idx" | cut -f3)" = 0 ]; } \
  && ok || no "$(tail -1 "$idx")"

# T1754-B: PO run tool deny (P016), the CPU gate only logs (D183), a held lock says so (P179).
run_with() {  # run_with VAR=value... : one agent-run demo with extra environment; stdout+stderr in $SB/with.log
  env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb SHIM_LOG="$SHIM_LOG" HARNESS_CONFIG=/nonexistent \
      HARNESS_HOME="$SB/agents" HARNESS_AGENT=claude "$@" bash "$SB/agents/bin/agent-run" demo >"$SB/with.log" 2>&1
}

t "P016: under PO_RUN the Agent tool leaves --tools, the run still starts"
printf 'AGENT_TOOLS=Bash,Agent,Read\n' >"$SB/agents/demo/agent.env"; : >"$SB/claude-args.log"; rows="$(wc -l <"$idx")"
run_with PO_RUN=fx; rc=$?; rm -f "$SB/agents/demo/agent.env"
{ [ "$rc" = 0 ] && grep -q -- '--tools Bash,Read ' "$SB/claude-args.log" && [ "$(wc -l <"$idx")" = $((rows + 1)) ]; } \
  && ok || no "rc $rc: $(cat "$SB/with.log" "$SB/claude-args.log")"

t "D183: a busy CPU is logged in one line and the run goes on"
cp "$BIN/spawn-gate" "$SB/agents/bin/"
printf 'cpu  1000 0 0 1000 0 0 0 0 0 0\n' >"$SB/stat.a"; printf 'cpu  1950 0 0 1050 0 0 0 0 0 0\n' >"$SB/stat.b"
: >"$SB/claude-args.log"; rows="$(wc -l <"$idx")"
run_with SPAWN_GATE_STAT1="$SB/stat.a" SPAWN_GATE_STAT2="$SB/stat.b"; rc=$?; rm -f "$SB/agents/bin/spawn-gate"
{ [ "$rc" = 0 ] && [ "$(cat "$SB/with.log")" = "agent-run: cpu busy 95 % (limit 90); demo runs anyway (scheduled runs are not gated)" ] \
  && [ -s "$SB/claude-args.log" ] && [ "$(wc -l <"$idx")" = $((rows + 1)) ]; } && ok || no "rc $rc: $(cat "$SB/with.log")"

t "P179: a held lock prints one line naming it, exit 0, no run"
: >"$SB/claude-args.log"; rows="$(wc -l <"$idx")"
flock "$SB/agents/demo/.lock" bash -c "$(declare -f run_with); SB='$SB' SHIM_LOG='$SHIM_LOG' run_with"; rc=$?
{ [ "$rc" = 0 ] && [ "$(cat "$SB/with.log")" = "agent-run: demo did not run: another run of it holds $SB/agents/demo/.lock (its unit or a hand run); nothing started, wait for that run to end" ] \
  && [ ! -s "$SB/claude-args.log" ] && [ "$(wc -l <"$idx")" = "$rows" ]; } && ok || no "rc $rc: $(cat "$SB/with.log")"

[ $fail = 0 ] && echo "agent-run.test.sh: all green" || echo "agent-run.test.sh: FAILURES"
exit $fail
