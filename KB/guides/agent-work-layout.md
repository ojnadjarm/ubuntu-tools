# Agent work layout: where briefs, research, evidence and archives live (AGENT_WORK)

Index: where agent working papers live outside every repo: $AGENT_WORK (~/agent-work) briefs/, research/<date>/<ticket>/, evidence/, archive/, owner/ (move only); env.sh + lib/agent_work.py resolvers; manifest + rollback for moves (T320) · triggers: agent work, agent-work, AGENT_WORK, briefs, brief folder, research folder, evidence, archive, owner material, working papers, where do I put · verified 2026-10-20

Not for runtime state (`~/agents/log`, `~/agents/<name>/{logs,state,REPORT.md}`): that stays in `~/agents`.
Folders: `briefs/`, `research/<date>/<ticket>/`, `evidence/<ticket>/`, `archive/<origin path>/`, `owner/` (move only, never delete).

## Pitfalls
- Relative symlinks inside a moved tree break: 4 did in T320; run `find "$AGENT_WORK" -xtype l` after a move.
- A path built from `$HOME` breaks in fixture mode when `HOME` is a sandbox: build it from `REAL_HOME` (as `bin/code-review`).
- Every move or delete gets a manifest row first; deletes are staged in `trash/` and purged only on the owner's OK.

Pointer: `~/agents/bin/env.sh` and `lib/agent_work.py` (resolvers: env, then config.env, then `~/agent-work`)
