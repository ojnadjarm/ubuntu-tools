# The fleet's numbers in one command, for a planner
Words: survey, fleet numbers, backlog

Planners run `fleet-survey --creative --shipped` (add `--measure`) once instead of probing by hand. Not for diagnosing one item: open the source command it names.

- `unsure` flips are unknown, not flaky: only current mtimes are known. A skill
  test takes its whole skill dir as input, so an unrelated edit there turns a real flake into dev.
- A `*` on a `--shipped` id is a real double use: run `ticket-id check T<n>`.
- The survey's doctor is `--quick`; run `pc doctor --brief` by hand for the full sweep (17-24 s under load).

Code: `bin/fleet-survey` (`SECTIONS`), `bin/tests/fleet-survey.test.sh`.
