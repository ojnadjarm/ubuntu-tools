# Make stained glass with code (a lit cathedral window, light through coloured glass, a narrated stained-glass film)

Index: stained glass with light passing through, made with code (numpy + OpenCV + pycairo): leaded pieces as a label raster (moving pieces re-lead every frame), pot-metal glass per piece (Beer-Lambert, own density, tint, streaks), grisaille trace / matte / stickwork, saddle bars, halation, Chartres lancet builders, church view with ray-marched shafts and floor pools; 82 s narrated stained-glass film on abiogenesis (T1467) · triggers: stained glass, cathedral window, leaded glass, lead came, Chartres, Sainte-Chapelle, rose window, lancet, medallion window, grisaille, light through coloured glass, god rays, church light · skill /stained-glass · verified 2026-11-03
A still or film that must look like a leaded window with light through it (Chartres medallions, rose windows, shafts and
pools in a church): skill `/stained-glass` (look rules, pitfalls, commands). Not for engraving (`/copperplate`), ink wash
(`/ink-wash`), charcoal (`/charcoal`), paper cut-out (`/paper-cutout`) or real 3D (`/code-hero-render`).

## Pitfalls
- Backlight ~1.7 with a 0.8-unit lead and a dark lead ambient keeps the jewel depth; 5.0 washes every colour to pastel.
- Halation greys the leads (0.35-0.53 of the glass beside them): that is a real window's look; iron bars stay the darkest.
- Unlit glass fades to a dim blue mix, never to black (black reads as a hole); motes add as light, not alpha.

Pointer: `~/.claude/skills/stained-glass/SKILL.md`; film `~/agent-work/motion/T1467/film/`.
