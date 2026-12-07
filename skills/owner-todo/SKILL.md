---
name: owner-todo
description: The owner's waiting-on-you list of steps only he can take. Use for owner step, needs the owner, waiting on you, blocked on owner, he must run.
---

Triggers: owner-only, to do for Oscar, owner command, Discord setting, go TSP-…, restore from Trash, dashboard headline, Machine > To do, Copy + Done.

# owner-todo

- Read the state first: add only a step that is still open and only he can take.
- `owner-todo add "<what and why>" --how "<exact command or clicks>" --src T<nn>`; `--how` uses `~` and placeholders,
  never passwords or tokens. Go/drop decisions: phrase `--how` as `Tell the orchestrator: go …` (`owner-todo decide`).
- Cite the printed id in your report; `owner-todo done <id> --note "<what shows it>"` once you verify he did it.
- Pushes that expire (`pc need`) are not to-dos. Reply grammar: `~/agents/KB/guides/owner-todo.md`.
