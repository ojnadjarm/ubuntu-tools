# Playthrough gate: every ailearning exercise names its control and can be completed

Index: ailearning exercises: the prompt names a visible control and the declared solution completes each Workbench/Tuning/Practice case; `npm run playthrough [-- NN]`, exit 1 on unnamed/never-completes (T400; 491 s full, nightly report-only T406) · triggers: playthrough, playthrough speed, nightly playthrough, nothing happens, what do I do, exercise completes, prompt names control, never completes, gate, solution path · skill /make-lesson · verified 2026-10-19

Not for guided steps (Your turn) or the watch: `npm run declutter` (guide lesson-declutter).

## Pitfalls
- Tuning levels whose answer sweeps and steps (U07 L1–L5) still read "never": check by hand before calling it a lesson bug.
- A SlotHand part with no balloon (U01 k4 valve) reads `unnamed` even when the prompt says "valve": kind words come from class names.
- Too slow for `ci:core`: it runs report-only nightly in `ailearning-ci-daily` → `~/agents/log/ailearning-playthrough/fails.txt`, never turning CI red.

Pointer: `~/projects/personal/ailearning/tools/playthrough/`
