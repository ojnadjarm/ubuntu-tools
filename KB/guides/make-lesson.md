# Make a new lesson (sheet / unit) for the ailearning site in U01's shape

Index: a new ailearning lesson in U01's shape: spec + script first (`new-lesson --spec-only`, `--lint`), look gate with a confirmed pick, unit scaffold from the kit starter + U01 route (Your turn, Workbench, Tuning, closing chapter, Practice section, end chooser), ticket sizes, owner UX checklist, test:changed; skill /make-lesson (T102) · triggers: new lesson, next sheet, sheet II, unit, U02, lesson spec, lesson script, scaffold, new-lesson, lesson plan, closing chapter, practice section, end chooser, ailearning, postmortem, rework, checkpoint · verified 2026-10-20
Not for: one fix inside an existing lesson (`/explainer-engine`), the look (`/cutaway-style`), audio (`/kokoro-narration`).

## Pitfalls
- Continuity is a mandate (owner, 2026-09-27): every lesson builds on the previous lesson's central mechanism (U01's neuron, same drawing
  and names); no new metaphor replaces it. T122's toys (fold, wedge stack, crank) were rejected for dropping the neuron.
- Ship with `new-lesson <slug> --ship` (only `unit.json`'s clips): a `cp -r` of the seeded render dir shipped 16 stray starter clips (~1.6 MB each).
- A sandbox copy without `.git` makes hygiene scan every file: exclude `CLAUDE.local.md` and `.local` from the copy.
- A red test you did not cause still goes in your report's first line.
- Under `?mute` there is no Begin card: wait for `window.__d.beats.name`.
- The lint fails the template by design; durations are notes, not faults.
- U01 postmortem (T111): 13 % of agent time and 28 % of owner messages were rework. Causes: tests blind to his hand (synthetic clicks),
  relays that lost the object or the letter, budgets and designs nobody signed off. A pitfall goes into a skill, not only a report.

Pointer: `~/.claude/skills/make-lesson/`
