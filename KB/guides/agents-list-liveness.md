# How the dashboard decides an agent is live or finished
Words: agents list, dashboard, agent status, stale, handback, running

Reuse `dash/services/agents.py` and `lib/agent_ends.py` (shared with `orbit-hook`) rather than a new timeout.

- A missing end event is normal (stop, kill, interrupt, context loss): never require a handback to call an agent done.
- The orchestrator stops agents 4-5 s after they hand back: a handback within 60 s before a stopped note wins (F21).
- A workflow journal `failed` row is an end event; ignoring it showed a failed agent as `stale` (F30).
- A `completed` note whose summary says "is waiting on its own background work" is not an end: `agent_ends.fold` skips it; counting it showed a waiting agent `done` for 85 min (F19).
- Take the orchestrator's state from the newest transcript, not the subagents dir: a new session spawned its first agent
  11 h after start and showed the old one `idle` meanwhile (F15).
- `subagents()` reads only the newest session that spawned any: agents of an older session drop out when a new one spawns.

Code: `~/agents/dashboard/dash/services/agents.py`; design `~/agent-work/research/2026-09-23/T66/design.md`
