# Decide whether an agent is live or finished (dashboard Agents list, one rule per source)

Index: is an agent live or finished: one liveness rule per source, end events, 24 h recent drawer, shared end signals: TaskStop, resumed runs (T66, T89, T90) · triggers: taskstop, stopped, resumed, agent_ends, end signal, agents list, liveness, live agents, finished, stale, running, idle, handback, task-notification, workflow journal, /api/agents, court, roster · verified 2026-10-20

Reuse `dash/services/agents.py` and `lib/agent_ends.py` (shared with `orbit-hook`) rather than a new timeout.

## Pitfalls
- A missing end event is normal (stop, kill, interrupt, context loss): never require a handback to call an agent done.
- The orchestrator stops agents 4-5 s after they hand back: a handback within 60 s before a stopped note wins (F21).
- A workflow journal `failed` row is an end event; ignoring it showed a failed agent as `stale` (F30).
- A `completed` note whose summary says "is waiting on its own background work" is not an end: `agent_ends.fold` skips it; counting it showed a waiting agent `done` for 85 min (F19).
- Never window the feed by bytes: reading the last 1 MiB of `actions.jsonl` lost `done` events in a busy hour (F21).
- An incremental reader on the threaded server must advance its offset under a lock: two polls skipped lines (F24).
- Workflow agents sit one folder deeper than one-offs: glob every depth under `subagents/` (the same miss broke `orbit-hook`, T68).
- Take the orchestrator's state from the newest transcript, not the subagents dir: a new session spawned its first agent
  11 h after start and showed the old one `idle` meanwhile (F15).
- `subagents()` reads only the newest session that spawned any: agents of an older session drop out when a new one spawns.
- Tests use fixture transcripts only (module path constants repointed), never the real `~/.claude/projects`.

Pointer: `~/agents/dashboard/dash/services/agents.py`; design `~/agent-work/research/2026-09-23/T66/design.md`
