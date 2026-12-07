# Planner seeds: which FOLLOWUPS.md lines are shipped, due or still open

Index: `followups [--open] [--json] [FILE]`: each FOLLOWUPS.md seed line as struck / shipped? (later history line re-touches or names its T-id with a shared code word) / due (named date or next nightly passed) / open, last line `N open, M due, K shipped?`; fleet-survey `### followups` shows counts + due rows (T953) · triggers: followups, FOLLOWUPS.md, seeds, planner seeds, shipped lines, due, next nightly, strike · skill: CLI followups · verified 2026-10-20

`shipped?` is a hint: read the named history line before striking; strike only the shipped sentence
(`- ~~<text>~~ (shipped T<n>, checked T<you>)`). Give a seed a date (`due 10-21`) or it is never due.
Not for backlog items: `fleet-survey --shipped`. Status rules, `check:` syntax and helpers: `followups --help`.

## Pitfalls (measured)
- A `check:` with backticks inside breaks: write `le $(cpu '/cpp-hot\.') 250`, never backticks.
- A test skipped as unchanged has no timing row: `le $(cpu X) N` is then an `error`, not a pass at 0 CPU s.
- Dates naming a past event (`live plan 10-20 11:00`) or a range (`6-10 dB`) are not due dates: only dates after the
  origin count, `M-D` needs two digits.

Code and tests: `bin/followups`, `bin/tests/followups.test.sh`.
