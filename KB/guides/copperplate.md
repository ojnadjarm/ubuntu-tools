# Copperplate engraving made with code

Index: copperplate engraving made with code (numpy + pycairo + OpenCV): burin lines as iso-lines of world coordinates with LOD line insertion, width from tone, oblique cross-hatching, lozenge dots, flicks, tapered contours, intaglio print (plate mark, plate tone, laid paper), IM FELL lettering; 89 s narrated engraved film on Hilbert's hotel and Cantor's diagonal (T1465) · triggers: engraving, copperplate, intaglio, burin, line hatching, cross-hatching, Escher, Doré, Piranesi, banknote engraving, old print, plate mark · skill /copperplate · verified 2026-11-03

Ticket: T1465 · Last verified: 2026-11-03 (89 s film, `tests/smoke.test.sh` 7/7)

## When to use
Not for riso (`/riso-print`), ink wash (`/ink-wash`), clean-line comics (`/ligne-claire`), paper cut-out (`/paper-cutout`) or real 3D (`/code-hero-render`).

## The path we took
Ostromoukhov's facial engraving (lines along a parametric grid) plus Praun's line insertion by level of detail; rejected
screen-space engraving filters over 3D renders (shower-door lines). Lines are iso-lines of world coordinates, so they move
with the world and stay even to the vanishing point.

## Exact commands
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/copperplate
bash $S/tests/smoke.test.sh                                   # 7 PASS lines, about 2 s
cd ~/agent-work/motion/T1465/film
$PY look.py 16x9 2,9,26,38.8 look/a && $PY sheet.py look/a.jpg 2 960 look/a_*.png   # look-dev stills, ~1 s each
heavy run --ticket T<n> -- ./render_all.sh
```

## Pitfalls (measured)
- The anti-aliased line `clip(w + 0.5 - d)` inks 50 % at zero width (ghost lines on blank paper): use `clip(min(w + 0.5 - d, 2w))`.
- Width noise ±10 % at 11 px read as dirt in the darks; ±3 % at 28 px and ±2.5 % at 90 px are clean.
- Cross lines at 90 degrees gave a mechanical grid of white dots; an oblique family (b = z + 0.55 y) gives lozenges, but on long
  side walls it beats into moire: b = z + 0.18 y there.
- Converging contours made a black star at the vanishing point: scale contour width by fog and bay density, fade tone by 1/(1 + (t/16)^2).
- One affine text matrix on a receding wall squeezed letters together: one matrix per glyph.
- A queue along the line of sight merged into one blob: stroke a paper-white gap (hpx/50, 1.2-3.5 px) round each figure, far to near.
- Lines that boil on twos make every frame new: CRF 24 gave 107 MB for 89 s (SSIM 0.983); CRF 28 smeared the fine lines.
- 12 fork workers gave only 1.8 frames/s (memory-bound numpy): 2135 frames took 1200 s at 16:9.
- Wide figures read as clip art; slim ones, head at 1/9.5 of the height, read as staffage.
- Figures faded out near the camera left ghosts: let them leave the frame, enter from the fog.

## Links
- Code: `~/.claude/skills/copperplate/scripts/copperplate.py`; film `~/agent-work/motion/T1465/film/film.py`
