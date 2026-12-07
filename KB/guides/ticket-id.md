# Next ticket number: allocate a free T-id and find ids used twice

Index: `ticket-id next [-n N] [--reserve slug]` free T-ids above every brief/history/evidence/research/backlog id (lock + O_EXCL stubs for parallel planners), `check T716` lists every use and exits 1 on a double use, `dups` (fleet-survey --shipped marks `T716*`), `release` unused stubs; skips typo jumps > 100 (T741) · triggers: ticket number, ticket id, next id, next ticket, T-number, new brief, reserve, collision, double use, duplicate id, release id, planner, wave · verified 2026-11-10
Take every brief or backlog id from `ticket-id next`, never by hand. Not for which wave item shipped (`fleet-survey --shipped`).

## Pitfalls
- Plain `next` takes no lock: two planners at once get the same id. Parallel planners use `--reserve`.
- Unused `--reserve` stubs push `next` up until `release`d; a stub with any line under its header is a real brief and stays.
- Two briefs of one id with different first slug words are two owners, even for one job (`gamelyn-x` and
  `tiny-epic-gamelyn-x`): rename or add a `#k (from …BACKLOG.md)` header. A report alone counts as a brief.

Pointer: `bin/ticket-id`, `bin/tests/ticket-id.test.sh`.
