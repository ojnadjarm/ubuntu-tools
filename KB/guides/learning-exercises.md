# Exercises as play on a learning unit: Workbench cases, misconception detectors, contrast pairs, hints, solo tuning levels, proven by a scripted e2e (ailearning)

Index: exercises as play on a learning unit (explainer engine Workbench): seeded cases, misconception detectors on the hands and move log, refutations, contrast pairs, hints Look → Narrow → Show me, skip offer, solo tuning levels (you are the tuner; grid search proves each solvable), the payoff beat; node solver over 400 seeds + a scripted whole-lesson e2e; skill /explainer-engine (T84, T87) · triggers: tune, tuning, you are the tuner, solvable, grid search, exercise, exercises, workbench, bench, practice, puzzle, misconception, detector, refutation, contrast pair, hint, show me, skip, race, challenge, tuner, gradient descent, par, e2e, solver, scripted play, seeds, generator, ailearning, neuron · verified 2026-10-20
Not for: the explanation and script (guide `learning-unit-authoring`), the look (`/cutaway-style`).

## Pitfalls
- Owner rules: exercises are play (a value set by hand, a thing built), never option lists, true/false, typed answers or drag-a-word; hints on
  request only (Look → Narrow → Show me); a refutation at most twice; 2 misses on one misconception put a contrast pair next; 3 clean first
  tries offer the skip; nothing moves on a timer; numbers are drawn, never spoken.
- "You are the tuner" (owner: "YOU ALONE should be able to tune it"): the learner tunes, never races a machine; prove each level solvable by grid search.
- Cases come from seeded generators, never hand-typed numbers. A trap can equal the answer for some seeds (e1): test it over all seeds, not one.
- Turning one dial at a time can stall (L1 at total 3: the miss is an L1 norm); the hints carry that.
- `?fast=10` speeds walks and muted lines, not springs: poll for the worked case (≤ 5 s).
- A detent hand's `settled()` is true right after `turn()`: wait for `value() === target && settled()`.
- A scripted play can resolve before its last move (the verdict disables the hands for 0.35 s): skip moves once the case has left play.
- Node ≥ 24 strips types but not TS parameter properties: a test cannot import a module that reaches one; inline what it needs.
- `| tail` after `timeout` hides a failing e2e's exit code: write to a log and read it.
- Stills with `?beat=` skip the watch: call `d.reach(d.tl.duration())` first.
- The end beat leaves the plate usable: `EndBeat(d, label, { hands: [0, 1] })`.

Pointer: `~/projects/personal/ailearning/tests/lib/solve.mjs`
