---
name: need-resolve
description: Clear a stale need-you dashboard alert with `pc need resolve`, any agent. Use for need you, clear alert, mark fixed, resolve push, stale notification.
---

Triggers: needs you, alert, dashboard headline count, high-priority, asking pushes, append-only ledger, rollback.

# need-resolve

`pc need -h` gives the verbs. Resolve only what you fixed, by id (a text matches every open push containing it).
Dry run first, then `--apply`; report the `pc undo` id and read back with `pc need`.
