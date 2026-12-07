# The owner's CV in English and Spanish

Index: the owner's CV (design C Schematic, 1 A4 page) in English and Spanish: edit both HTML sources, build.sh --lang en|es → ~/drop/cv/, check the PNG for clipped overflow; owner corrections in the skill; skill /cv (T1423) · triggers: cv, curriculum, resume, currículum, curriculum vitae, spanish cv, cv pdf, update my cv · verified 2026-10-28

Ticket: T1423 (design T298–T302) · Last verified: 2026-10-28 (`build.sh --lang en|es --out <scratch>`, 1 page each)

## When to use
Load skill /cv; it holds the owner's corrections. `~/.claude/skills/cv/build.sh --lang en|es [--out <dir>]`.

## Pitfalls (measured)
- `body { overflow: hidden }` on a fixed A4 clips overflowing text and the PDF still reports 1 page: the first Spanish draft
  pushed Education under the frame (T1423); only the PNG showed it. Always look at the PNG.
- Spanish fit came from shorter wording in both columns, not CSS changes.
- Never restore the owner's trashed copy (~/.local/share/Trash/files/cv): his deletes are intentional.
