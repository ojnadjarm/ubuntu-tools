#!/usr/bin/env bash
# T2387 agent-run cuts REPORT.md to 5 lines: over 5, the whole text goes to REPORT.full.md and REPORT.md keeps 4 lines
# (ESCALATE:/cause:/context: lines first) and a pointer; 5 or fewer stay whole. T2387_AGENT_RUN=<file> tests another agent-run.
# Sandbox only (AGENTS.md §5.6): HOME is a temp dir, `claude` and `notify-owner` are stubs; the selftest proves it.
set -uo pipefail
BIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$BIN/tests/lib/assert.sh"

SB="$(mktemp -d)"; trap 'rm -rf "$SB"' EXIT
mkdir -p "$SB/agents/bin" "$SB/agents/demo"
cp "${T2387_AGENT_RUN:-$BIN/agent-run}" "$SB/agents/bin/agent-run"; cp "$BIN/fleetlib.sh" "$BIN/env.sh" "$SB/agents/bin/"
printf 'preamble\n' >"$SB/agents/AGENT-PREAMBLE.head.md"; : >"$SB/agents/AGENTS.md"
printf 'do nothing\n' >"$SB/agents/demo/BRIEF.md"
printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"$HOME/notify.log"\n' >"$SB/agents/bin/notify-owner"
# Stub model: appends $HOME/report-lines to REPORT.md in its cwd, as an agent does.
cat >"$SB/agents/bin/claude" <<'EOS'
#!/usr/bin/env bash
# report stub: no model, no network
cat "$HOME/report-lines" >>REPORT.md
printf '%s\n' '{"type":"result","result":"done","usage":{"input_tokens":1,"output_tokens":1}}'
EOS
chmod +x "$SB/agents/bin/notify-owner" "$SB/agents/bin/claude"
R="$SB/agents/demo/REPORT.md"; F="$SB/agents/demo/REPORT.full.md"
run() { env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" HARNESS_AGENT= \
  bash "$SB/agents/bin/agent-run" demo >/dev/null 2>"$SB/stderr.log"; }
body() { sed '1,/^cost_usd: /d' "$R"; }

sb_claude="$(env -i HOME="$SB" PATH=/usr/bin:/bin bash -c '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; command -v claude')"
[ "$sb_claude" = "$SB/agents/bin/claude" ] && grep -q 'report stub' "$sb_claude" ||
  { echo "FAIL selftest: PATH would reach $sb_claude"; exit 1; }
ok 'selftest: claude is the report stub'

printf 'did one\ndid two\n\nfound three\nfound four\nnext five\nnext six\nESCALATE: seven\nnext eight\nnext nine\n' >"$SB/report-lines"
run; is 'a 9-line report: exit 0' "$?" 0
is 'a 9-line report is cut to 5 lines, ESCALATE kept, a pointer last' "$(body | paste -sd'|')" \
  'did one|did two|found three|ESCALATE: seven|(5 more lines in REPORT.full.md)'
ev 'the whole report stays in REPORT.full.md' 'cmp -s "$F" "$SB/report-lines"'
ev 'the run header stays on REPORT.md' 'head -1 "$R" | grep -qx "# demo — last run"'

printf 'cause: contention\nl2\nl3\nl4\nl5\n' >"$SB/report-lines"
run; is 'a 5-line report stays whole' "$(body | paste -sd'|')" 'cause: contention|l2|l3|l4|l5'
ev 'no stale REPORT.full.md after a short report' '[ ! -e "$F" ]'
ev 'no push to the owner' '[ ! -s "$SB/notify.log" ]'
exit $bad
