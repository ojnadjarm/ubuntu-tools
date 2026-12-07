# File claims: declare, release and expire rows on the parallel-agent board

Index: declare files before editing in parallel: `claims add T<nn> "<paths>"`, `claims done T<nn>`, `claims list`, `claims expire [--apply]` drops unpinned rows > 48 h (floor 24 h, `pin`/`do not move` stay), `claims check` = pc doctor WARN row (T378); skill /claims · triggers: file claims, claim, claims board, FILE-CLAIMS, release claim, stale claim, parallel agents, collide, lock, protected skip · verified 2026-11-17

Claim before editing while other agents run; release when done. Verifiers read `claims diff T<n>`: git diff mixes tickets.
Not for owner to-dos (`owner-todo`) or pushes (`pc need`). Flags and snapshot caps: `claims --help`.

## Pitfalls (measured)
- Hand edits of `FILE-CLAIMS.md` race the CLI: the lock only protects writers that take it.
- T946: 9 of 20 wave 22 verifiers could not isolate a ticket's diff in `git diff` (230 modified + 106 untracked files).
  A path claimed before its snapshot existed shows `no baseline: <path>` in `claims diff`: read it with `git diff`.
- A glob is cut to its directory, so overlap checks over-report rather than miss.

Code and tests: `bin/claims`, `bin/tests/claims.test.py`.
