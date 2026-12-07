# Planner survey: the fleet numbers for a backlog wave in one command

Index: `fleet-survey [--since 24h] [--json] [--creative] [--shipped] [--measure]` (wave planners start from --creative --shipped; --measure ≤ 90 s: ci reds alone, hooks/cli p50, tmp residue, dup defs): the planner numbers in one read-only run ≤ 30 s, measurements.txt shape: failures, error clusters top 20, tokens by ticket, doctor non-OK, fleet-ci reds, untested bin/ + skill scripts, stale guides, red check.json, top 5 slow tests, flaky tests with dev/unsure flips (T860), perf.csv CV, fresh-suite score, claims; `--shipped` also Moodle waves and `## T<n>` headings (T859); each section `n/a: <why>` on failure (T554) · triggers: planner, backlog, survey, wave, measurements, fleet numbers, night planner, probes, fleet-survey, flaky, flaky tests, flips, moodle wave · skill: CLI fleet-survey · verified 2026-10-20

Planners run `fleet-survey --creative --shipped` (add `--measure`) once instead of probing by hand: T599/T582/T550
spent ~25 of 73–79 turns gathering this. Not for diagnosing one item: open the source command it names.

## Pitfalls (measured)
- `unsure` flips are unknown, not flaky: only current mtimes are known (T893: 3 flaky, 8 dev, 20 unsure in 24 h). A skill
  test takes its whole skill dir as input, so an unrelated edit there turns a real flake into dev.
- A `*` on a `--shipped` id is a real double use: run `ticket-id check T<n>`.
- The survey's doctor is `--quick`; run `pc doctor --brief` by hand for the full sweep (17-24 s under load).
- `--measure` at load 19-23: pcbench does not fit the 50 s CI budget and shows `rc timeout`.
- A drop belongs to a stack when its brief (above `## Common rules`) names that stack more often; ties, non-T drops and
  drops without a brief never show.
- Wave 1 (T411) prints as `wave ?` (no `wave N` header); wave 2's unticketed items are real (6 never got a brief).
- The test's wall asserts (`--creative --shipped` ≤ 5 s, `--measure` ≤ 15 s) went red once at load ~29: re-run before fixing.

Code and tests: `bin/fleet-survey` (`SECTIONS`), `bin/tests/fleet-survey.test.sh`.
