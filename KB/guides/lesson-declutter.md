# Lesson declutter: ≤ 7 labelled things per step, checked by `npm run declutter`

Index: every ailearning lesson step ≤ 7 labelled things, chapter end = its result, 0 leftovers/strays/duplicates/overlaps/crossing leaders; `npm run declutter -- <NN>` walks every step headless and exits 1 on a fault; covers the reviewed U01–U07 only (CHECKED in rules.mjs), owner exceptions named (EXCEPTIONS); wired into test:changed, ci, /make-lesson and /explainer-engine; skill /make-lesson (T325, T328) · triggers: declutter, clutter, orphan leader, exempt, CHECKED, crowded, too many elements, too many things, budget, labelled things, working memory, leftovers, stray controls, duplicates, crossing leaders, chapter end, recap, erase working marks, clean up, sheet, lesson, unit, ailearning, lesson brief · verified 2026-10-20
Not for: the homepage or the narrow sheet (desktop widths only: 1366, 1920, 2560); motion while things move (guide `lesson-visualcheck`).

## Pitfalls
- Every lesson brief cites this check. Clean to the budget, never by adding elements: erase working marks at their recap, show slopes and values
  only on the part being explained, hide callouts while things move, remove controls outside their step, names during the explanation and
  numbers after. Sentences and numbers stay word for word (`unit.json` byte-identical).
- The budget is `BUDGET` in `tools/declutter/rules.mjs`, never raised: an owner-approved case is a named entry in `EXCEPTIONS`. `CHECKED`
  holds the units he has reviewed; add one only after his review. `WARN` `small` awaits his ruling: drop it from `WARN` once he rules.
- Blind spots, judged by eye on stills: marks without text (hatching, ghost lines, empty holders, dashed slots), leaders with no dot or
  balloon, boxes not drawn as one 4-segment rectangle, anything under 0.2 opacity. An empty-rectangle rule was dropped: 163 in U02 at 1366, nearly all part outlines.
- It poses steps, it does not play them: flicker during a walk is not covered. Presses and hints are posed only inside Workbench/Tuning/Practice cases.
- Duplicates compare whole label texts only ("1.5" inside a working row is not flagged; open owner decision, T328).
- `covered` sees only the end card and zoom panel, and only labelled things and controls: a part outline under the zoom panel passes.
- Run units one at a time: six in parallel (load 15) took 15–35 min a unit instead of ~4 and caught a balloon mid draw-on.
- Parallel pages read the dials the previous case left: case values differ from a serial run; counts and faults match.

Pointer: `~/projects/personal/ailearning/tools/declutter/rules.mjs`
