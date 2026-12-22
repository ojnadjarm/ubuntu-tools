---
name: owner-todo
description: The list of steps only he can take. Use for owner step, needs the owner, waiting on you, blocked on owner, he must run, his batch reply "<id> go, <id> drop".
---

# owner-todo

```bash
owner-todo list                                                       # what waits for him now
owner-todo add "<what and why>" --how "<exact command or clicks>" --src T<nn>   # prints the id
owner-todo done <id> --note "<what shows it>"                         # once you have seen that he did it
owner-todo decide                                                     # the open go/drop questions
```

- Check first that the step is still open and that nobody but him can do it: half of the first list was already done.
- `--how` holds what he types or clicks, never a password or token. A question: `Tell the orchestrator: go …`.
- He sees the list on the dashboard, Machine > To do. A push that clears by itself is `pc need`, not this.
- His answer comes as `<id> go [words]` or `<id> drop`, comma-separated; yes/ok is go, no/skip is drop; the words pick the option,
  plain go is the first one.
  - go: start what the item says, then `owner-todo done <id> --note "go: <ticket>"`.
  - drop: `owner-todo done <id> --note "dropped by owner"`.
  - A piece you cannot read, or an id that is not open: ask him in one line, touch nothing.
