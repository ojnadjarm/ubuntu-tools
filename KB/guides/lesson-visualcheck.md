# Lesson visual self-check: no duplicate tooltips, no overlaps, no flicker or jitter while dragging (`npm run visualcheck`)

Index: ailearning pre-QA visual self-check: drag each case's main object headless, fail on duplicate labels/tooltips, overlaps, flicker or jitter; `npm run visualcheck [-- NN] [--case beat/id --shots dir]` (T405) · triggers: flicker, tooltip, duplicated tooltips, jitter, labels jump, messy, overlap, visual check, visualcheck, drag, frame capture, pre-QA · skill /make-lesson · verified 2026-10-20
Not for: step counts or leftovers at rest (guide `lesson-declutter`), exercises that never complete (guide `playthrough-gate`).

## Pitfalls
- On a loaded machine run units one at a time: the first full run died at 37 min of heap OOM.
- Frame counts vary 145–343 per case between runs of the same case: thresholds (`THRESH`) count events, not frames.
- Labels the kit hides while a part moves (U04 Fig. 6, `plate/rest.ts`) blink once: under the threshold by design.
- Overlaps at rest are also declutter faults; this check adds the released pose and chrome controls over labels.

Pointer: `~/projects/personal/ailearning/tools/visual/rules.mjs`
