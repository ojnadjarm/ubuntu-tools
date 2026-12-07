# Task RAM: per-ticket notes that survive a compaction

Index: per-ticket notes (fact, tried, decided, next, done) the hook hands back after a compaction and warns about at 70 %; `ram note|show|close|gc`, kill switch TASK_RAM=off · triggers: task ram, ram note, notes survive compaction, compaction notes, RAM_TICKET · verified 2026-11-23
A ticket agent notes with `ram` what it would not want to redo after a compaction (findings, dead ends, decisions, next steps);
the hook hands them back. Not for tool output, what the brief or repo already says, or lasting lessons (`memory note`).
Off (`TASK_RAM=off` in config.env) until T1842's verdict.

## Pitfalls
- Note when you learn, drop or decide something; at the 70 % window warning, note the rest.

Pointer: `bin/ram`, `adapters/claude/hooks/task-ram`; design `$AGENT_WORK/research/2026-11-23/T1839/design.md`.
