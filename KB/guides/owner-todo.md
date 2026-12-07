# Owner to-do: one "waiting on you" list (owner-only steps)

Index: the owner's one "waiting on you" list: `owner-todo add "<what>" --how "<exact steps>" --src T<nn>`, `list`, `done`, `reopen`, `decide` (batch go/drop reply, T421); append-only ledger ~/agents/state/owner-todo.jsonl; dashboard headline + Machine > To do with Copy/Done (T372); skill /owner-todo · triggers: owner step, owner-only, owner command, needs the owner, waiting on you, to do, todo, he must run, blocked on owner, decide, go TSP, batch reply, go drop · verified 2026-10-20

Not for transient alerts (pushes, `pc need`) or project tickets (TICKETS.md). Agents run `done` only once they verified it; the owner taps Done on the dashboard.

## Batch replies (`decide`)
His answer is comma-separated `<id> go [words]` or `<id> drop` (`no`/`skip` = drop, `yes`/`ok` = go); words carry the item's own option, plain go = its first option.
- go: brief the work the item's how names, then `owner-todo done <id> --note "go: <ticket>"`.
- drop: `owner-todo done <id> --note "dropped by owner"` at once.
- An id not open or a piece that does not parse: do nothing for it, ask back in one line.

## Pitfalls
- `decide` picks items by words: write decision items with `Tell the orchestrator: go …` or `reply '…'` in `--how`; keep `go`/`drop` out of plain-step items.
- Check the step is still open before adding (6 of 13 seed candidates were already done).
- `--how` holds the exact command or clicks; machine values only as `~`, `<lan-ip>`, never a password or token.
- A change to `system.py`/`todo.py` needs `pc units restart agents-dashboard.service --user --apply`; a ledger edit needs nothing.

Pointer: `lib/owner_todo.py`
