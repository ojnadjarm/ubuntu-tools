# Make a risograph print look with code (spot inks, halftone, misregistration, overprint, a narrated riso film)

Index: risograph print look made with code (numpy + pycairo): spot-ink plates, AM halftone per screen angle, grain, paper tooth, ink starvation, misregistration with per-print jitter, Neugebauer overprints (blue over fluorescent pink = purple), Riso ink colours; 88 s narrated riso film on the double slit (T1463) · triggers: risograph, riso, riso zine, spot colour, two-colour print, halftone, misregistration, off register, overprint, fluorescent pink, screen print look, zine, printed animation · skill /riso-print · verified 2026-11-03
A still or film that must look like a risograph print or zine: skill `/riso-print` (look rules, pitfalls, render and encode
commands). Not for ink wash (`/ink-wash`), clean-line comics (`/ligne-claire`) or 3D renders (`/code-hero-render`).

## Pitfalls
- Overprint by Neugebauer primaries with an override: plain multiply of blue and pink gives navy, a riso overprint reads purple.
- Labels ≥ 27 px on a paper knockout; 3-state boil over a fixed paper, content on twos, crf 24 keeps the size down
  (627 MB → ~6 MB per 10 s on the T1463 film).

Pointer: `~/.claude/skills/riso-print/SKILL.md`; film `~/agent-work/motion/T1463/film/`.
