---
name: need-resolve
description: Clear a stale "need you" dashboard alert. Use for "need you", "clear alert", "mark fixed", "resolve push", "stale notification". `pc need`, then `pc need resolve <id> --fixed "<what>" --apply` (ledgered, `pc undo`); any agent, no owner approval.
---

Triggers: needs you, alert, dashboard headline count, high-priority, asking pushes, append-only ledger, rollback.

# need-resolve

`pc need -h` gives the verbs. Resolve only what you fixed, by id (a text matches every open push containing it).
Dry run first, then `--apply`; report the `pc undo` id and read back with `pc need`.
