# "What's pending?" — one owner status screen (running, done, waiting on you, queued)

Index: one "what's pending?" screen: running agents + minutes, done since the last ask, waiting on you (owner-todo top 3), queued briefs; same counts lead the dashboard Overview (T395) · triggers: pending, what's pending, status, what is running, waiting on me, queued, done since, left, owner status, what's left · skill: CLI agents-status --owner · verified 2026-10-20

Answer from `agents-status --owner`, not by hand. Not for the persistent-agent timer table (plain `agents-status`) or machine state (`pc status`).

## Pitfalls
- Only the plain text run moves the last-ask stamp; `--since` and `--json` leave it.
- Only dated `- YYYY-MM-DD` lines of history.md count as done (undated sub-bullets made "done today" 277 instead of 37).
- Orbit claims see only Claude subagents; headless runs come from `agent@*.service`.

Pointer: `lib/owner_status.py`
