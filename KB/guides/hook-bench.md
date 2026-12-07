# Time the Claude Code tool-call hooks (p50/p95 per hook)

Index: `hook-bench -n 50 [--max-p95 30]`: replays recent actions.jsonl calls through each PreToolUse/PostToolUse hook of settings.json in a mktemp HOME/HARNESS_HOME/XDG_RUNTIME_DIR sandbox, prints `<hook> <event> n N p50 X ms p95 Y ms` (T1073) · triggers: hook timing, hook latency, slow hooks, hook bench, PreToolUse, PostToolUse, audit-log, sleep-loop-block, image-reread, p50, p95 · skill: CLI hook-bench · verified 2026-10-21

Every PreToolUse/PostToolUse hook runs on each tool call (~3,000 a day, peak 21,431): time it with `hook-bench -n 50`
before and after a change. agents-log records no hook timing.

## Pitfalls (measured)
- `subprocess.run(..., timeout=)` polls in sleeps that double up to 50 ms: every python hook timed at 16.0 or 32.0 ms.
  Time with a `threading.Timer` kill instead.
- A bare `python3 -IS -c pass` costs ~8 ms here: a python hook starts there; gate on bytes before `import json`.

Code and tests: `bin/hook-bench`, `bin/tests/hook-bench.test.sh`; baseline numbers: `~/agent-work/research/2026-10-21/T1058/BACKLOG.md` §15.
