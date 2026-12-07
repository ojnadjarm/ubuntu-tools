# Daily metrics of the self-improvement loop: improve-meter

Index: daily metrics row of the self-improvement loop: orch context/turn, headless cache_creation/run, doctor wall, pcbench pass, corpus WER, idle watts; --append to $IMPROVE_PAPERS/metrics.tsv; daily 06:45 improve-meter.timer (T48) · triggers: improve-meter, metrics, daily metrics, metrics.tsv, self-improvement, improve loop, baseline, keep or roll back, context per turn, cache_creation, wer, idle watts, pcbench, improve-meter.timer · verified 2026-10-20

## Pitfalls (measured)
- A keep-or-roll-back compares 2 daily rows: the timer appends one a day, so wait a day or `--append` by hand.
- `idle_psys_w` is only comparable while the owner is away (`pcbench away`): a forced sample with him present read
  7.13 W vs 4.16 W.
- `pcbench_pass` reads `bench/LAST.json` as it stands; the meter has no staleness column.
- `doctor_s` runs beside the parsing: ~0.4 s of noise.

Code and tests: `bin/improve-meter`, `bin/tests/improve-meter.test.sh`; design `~/agent-work/research/2026-09-22/T48-self-improvement-plan.md`.
