#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2034,SC2154,SC1007  # ev evals its single-quoted checks; bad comes from lib/assert.sh
# T2399 agent-run STEP: maintenance, moodle-keeper and sentinel-digest finish with no model call when their step exits
# in STEP_OK (maintenance 0/3/4, the others 0), the step's REPORT.md lines kept; any other exit runs the model with the
# exit and the step's output in its prompt. Uses the real agent.env files (T2399_AGENTS=<dir> and T2399_AGENT_RUN=<file> test others).
# Sandbox only (AGENTS.md §5.6): HOME is a temp dir; claude, notify-owner and the three step tools are stubs; the selftest proves it.
set -uo pipefail
BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; SRC="${T2399_AGENTS:-$BIN/..}"
. "$BIN/tests/lib/assert.sh"
SB="$(mktemp -d)"; trap 'rm -rf "$SB"' EXIT
mkdir -p "$SB/agents/bin" "$SB/agents/adapters/claude"
cp "${T2399_AGENT_RUN:-$BIN/agent-run}" "$SB/agents/bin/agent-run"; cp "$BIN/agent-exec" "$BIN/fleetlib.sh" "$BIN/env.sh" "$SB/agents/bin/"
cp -r "$BIN/guards" "$SB/agents/bin/guards"; cp "$BIN/../adapters/claude/run" "$SB/agents/adapters/claude/run"
printf 'preamble\n' >"$SB/agents/AGENT-PREAMBLE.head.md"; : >"$SB/agents/AGENTS.md"
for a in maintenance moodle-keeper sentinel-digest; do
  mkdir -p "$SB/agents/$a"; printf 'brief of %s\n' "$a" >"$SB/agents/$a/BRIEF.md"; cp "$SRC/$a/agent.env" "$SB/agents/$a/"
done
printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"$HOME/notify.log"\n' >"$SB/agents/bin/notify-owner"
cat >"$SB/agents/bin/claude" <<'EOS'
#!/usr/bin/env bash
# model stub: records the call and its prompt, no network
printf '%s\n' "$2" >"$HOME/model-prompt"; echo called >>"$HOME/model.log"
echo "model line" >>REPORT.md
printf '%s\n' '{"type":"result","result":"done","usage":{"input_tokens":1,"output_tokens":1}}'
EOS
# Step stub: records its args, writes one REPORT line when given --report, exits with $HOME/rc.
cat >"$SB/agents/bin/step-stub" <<'EOS'
#!/usr/bin/env bash
echo "${0##*/} $*" >>"$HOME/steps.log"; echo "stub output of ${0##*/}"
[ "${1:-}" = --report ] && echo "report of ${0##*/}" >"$2"
exit "$(cat "$HOME/rc")"
EOS
chmod +x "$SB/agents/bin/"*
for n in maintenance-run moodle-keep sentinel-digest-gather; do ln -s step-stub "$SB/agents/bin/$n"; done
for n in claude maintenance-run moodle-keep sentinel-digest-gather; do
  is "selftest: $n is the sandbox stub" "$(env -i HOME="$SB" PATH=/usr/bin:/bin bash -c ". \$HOME/agents/bin/fleetlib.sh; HARNESS_HOME=\$HOME/agents fleet_path; command -v $n")" "$SB/agents/bin/$n"
done

run() { # <agent> <step exit>
  echo "$2" >"$SB/rc"; rm -f "$SB/model.log" "$SB/steps.log" "$SB/notify.log"
  env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" HARNESS_AGENT= \
    bash "$SB/agents/bin/agent-run" "$1" >/dev/null 2>"$SB/stderr.log"
}
body() { sed '1,/^cost_usd: /d' "$SB/agents/$1/REPORT.md"; }
for c in "maintenance 0 maintenance-run" "maintenance 3 maintenance-run" "maintenance 4 maintenance-run" \
         "moodle-keeper 0 moodle-keep"; do
  set -- $c
  run "$1" "$2"; rc=$?
  ev "$1 step exit $2: no model call, run exit 0, no push" '[ "$rc" = 0 ] && [ ! -e "$SB/model.log" ] && [ ! -e "$SB/notify.log" ]'
  is "$1 step exit $2: the step ran once with --report" "$(cat "$SB/steps.log" 2>/dev/null)" "$3 --report REPORT.md"
  is "$1 step exit $2: REPORT.md keeps the step's line" "$(body "$1" 2>/dev/null)" "report of $3"
  is "$1 step exit $2: an index row, exit 0" "$(tail -1 "$SB/agents/$1/logs/index.tsv" 2>/dev/null | cut -f3)" 0
done
for c in "maintenance 1 maintenance-run" "moodle-keeper 1 moodle-keep"; do
  set -- $c; ag=$1; ex=$2; tool=$3
  run "$1" "$2"
  ev "$1 step exit $2: the model runs" '[ -s "$SB/model.log" ]'
  ev "$1 step exit $2: its prompt has the brief, the exit and the output" \
    'grep -q "^brief of $ag" "$SB/model-prompt" && grep -q "already ran.*exit $ex" "$SB/model-prompt" && grep -q "stub output of $tool" "$SB/model-prompt"'
done
exit $bad
