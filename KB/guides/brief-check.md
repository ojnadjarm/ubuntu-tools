# Brief check: what brief-lint sees, and the optional CHECK line

Index: `brief-lint` names four facts of a brief: ticket id used twice, a folder of a project with a PO, a vault name it cannot lease, a CHECK that runs a whole suite; a `CHECK: <command>` line is optional (form: KB/brief.template.md), and when a brief has one `agent-verify` runs it and writes evidence/<ticket>/check.json before handback · triggers: brief, brief lint, CHECK line, verify, handback, done check, evidence, check.json, pass/fail, stop gate · skill: CLI brief-lint, agent-verify · verified 2026-11-17

Not a test runner: the CHECK line names the real test or probe. Brief shape: `~/agents/KB/brief.template.md`.

## Pitfalls
- Only the first `CHECK:` line runs (or the one under `## T<n>` with `--ticket`): chain more with `&&`.
- The CHECK runs in the caller's cwd: use absolute paths (brief-lint does not look at them).
- The Stop gate blocks once only: on the retry a CHECK the agent cannot make green still hands back; report it red.
- The gate takes the ticket from the brief path, not `--ticket`: `agent-verify --ticket X` under another name is not seen.
- A CHECK timeout kills the whole process group (rc 124): backgrounded suites and browsers die too; a child that calls `setsid` escapes.
- `--recheck` runs the stored command in the stored cwd, not the brief's current CHECK; after 7 d a lasting red is no longer re-run.
- Evidence is overwritten per run: the latest verdict wins; only `--recheck` keeps earlier runs in `runs[]`.

Pointer: `~/agents/bin/agent-verify`, `~/agents/adapters/claude/hooks/subagent-stop-gate.py`
