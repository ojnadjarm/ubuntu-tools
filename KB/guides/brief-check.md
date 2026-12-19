# Brief check: lint a brief for its CHECK line, run the CHECK before handback

Index: every brief carries `CHECK: <command>`; `brief-lint` checks the CHECK and warns on a time limit, Memory:, Secrets:, tier; shape KB/brief.template.md (T1754), `agent-verify` runs the CHECK and writes evidence/<ticket>/check.json before handback (T381) · triggers: brief, brief lint, CHECK line, verify, handback, done check, evidence, check.json, pass/fail, stop gate, --backlog, backlog lint, planner backlog, time box, time limit · skill: CLI brief-lint, agent-verify · verified 2026-11-17

Not a test runner: the CHECK line names the real test or probe. Brief shape: `~/agents/KB/brief.template.md`.

## Pitfalls
- Only the first `CHECK:` line runs (or the one under `## T<n>` with `--ticket`): chain more with `&&`.
- The CHECK runs in the caller's cwd: use absolute paths (brief-lint warns on a relative one; git refs, `-R`/`--head` values and prose after a backticked command are not paths).
- The Stop gate blocks once only: on the retry a CHECK the agent cannot make green still hands back; report it red.
- The gate takes the ticket from the brief path, not `--ticket`: `agent-verify --ticket X` under another name is not seen.
- A CHECK timeout kills the whole process group (rc 124): backgrounded suites and browsers die too; a child that calls `setsid` escapes.
- `--recheck` runs the stored command in the stored cwd, not the brief's current CHECK; after 7 d a lasting red is no longer re-run.
- Evidence is overwritten per run: the latest verdict wins; only `--recheck` keeps earlier runs in `runs[]`.
- The gate has its own SubagentStop group: inside the orbit-hook group a re-run of `adapters/claude/install` would drop it.

Pointer: `~/agents/bin/agent-verify`, `~/agents/adapters/claude/hooks/subagent-stop-gate.py`
