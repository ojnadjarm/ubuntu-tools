# Track every ailearning lesson's stage (not started, in development, in review, approved) on the lesson board

Index: every ailearning lesson in one of 4 stages (not started, dev, review, approved): `content/board.json` + board page at :8472/ailearning/board/ (review mode) + CLI `lesson-board show|set <id> <stage> [--owner]`; skill /make-lesson (T272); units git-ignored until approved, `lesson-board sync` (T281) · triggers: lesson board, local only, gitignore, pushable, lesson status, lesson progress, approved, in review, in development, not started, kanban, U05 approved, how is development going · verified 2026-10-20
Not for: the release switch: `content/homepage.json` `status: drawn` decides what Pages links (guide `learning-site-homepage`).

## Pitfalls
- `lesson-board set <U> approved --owner` only after the owner's word: it also makes the unit's files pushable.
- Review, QA, mocks and the board are local only: `.gitignore` ignores every unit until approved, so a generic test that imports an
  unapproved unit breaks the Pages CI; name it `<slug>*.test.mjs`.
- The board reads `board.json` at build time: `sites publish ailearning` after a change.
- "Chapters done" counts narrated chapters only: play chapters have no clips.
- `new-lesson` patches the input object with a regex: keep the board entry a spread `...board` of a const.
- Node is not on a bare agent PATH: `export PATH=~/.nvm/versions/node/v24.20.0/bin:$PATH`.

Pointer: `~/.claude/skills/make-lesson/scripts/lesson-board.mjs`
