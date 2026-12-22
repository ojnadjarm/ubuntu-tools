# One row a day of the fleet's own numbers
Words: metrics, improve loop, baseline

- A keep-or-roll-back compares 2 daily rows: the timer appends one a day, so wait a day or `--append` by hand.
- `idle_psys_w` is only comparable while the owner is away (`pcbench away`): a forced sample with him present read
  7.13 W vs 4.16 W.

Code: `bin/improve-meter`, `bin/tests/improve-meter.test.sh`; design `~/agent-work/research/2026-09-22/T48-self-improvement-plan.md`.
