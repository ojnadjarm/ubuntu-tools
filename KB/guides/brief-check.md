# The CHECK line of a brief, `brief-lint` and `agent-verify`
Words: CHECK, brief lint, stop gate, evidence

Not a test runner: the CHECK line names the real test or probe. Brief shape: `~/agents/KB/brief.template.md`.

- Only the first `CHECK:` line runs (or the one under `## T<n>` with `--ticket`): chain more with `&&`.
- The CHECK runs in the caller's cwd: use absolute paths (brief-lint does not look at them).
- The Stop gate blocks once only: on the retry a CHECK the agent cannot make green still hands back; report it red.
- The gate takes the ticket from the brief path, not `--ticket`: `agent-verify --ticket X` under another name is not seen.
Code: `~/agents/bin/agent-verify`, `~/agents/adapters/claude/hooks/subagent-stop-gate.py`
