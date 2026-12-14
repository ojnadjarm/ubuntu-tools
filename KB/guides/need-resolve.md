# Clear a stale "need you" item on the dashboard (resolve a push)

Index: clear a stale dashboard "need you" alert: `pc need` lists open high/asking pushes, `pc need resolve <id> --fixed "<note>" --apply` appends to an append-only resolved ledger, `pc undo` reopens; any agent resolves the moment it fixes the cause (T264); skill /need-resolve · triggers: need you, needs you, alert, clear alert, mark fixed, resolve, resolved, ack, stale push, notification, notify.log, headline count, dashboard verdict · verified 2026-10-20

Not for `pc status` FAILs: those clear when the state itself is fixed. A failed agent run (kind `agent`, key: name + end time) resolves like a push once its cause is fixed; its next failed run shows again (T2591).

## Pitfalls
- Any agent resolves an alert the moment it fixes the cause, no owner approval.
- A text pattern resolves every open push it matches (both CI pushes matched "ailearning daily ci"): use the id.
- A failed agent run's open push hides its agent row; resolving the push brings the row back until the next good run.
- A PO pick ask resolves itself on his tap (`po-picks`); a typed reply in the PO's chat or DM has no link to the push: resolve it by hand.
- A resolve needs no restart; a change to `system.py` needs `pc units restart agents-dashboard.service --user --apply`.

Pointer: `bin/pc-need`, `dashboard/dash/services/system.py` (`push_key`, `resolved`, `verdict`)
