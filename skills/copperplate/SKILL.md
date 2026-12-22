---
name: copperplate
description: Copperplate engraving and line hatching by code. Use for engraving, copperplate, etching look, line hatching, Escher, Doré, Piranesi, banknote, intaglio, woodcut-like lines, a film in that style.
---

# copperplate

Engine: `scripts/copperplate.py`; the docstrings explain the calls. Python: `~/.local/opt/inkwash/bin/python`.
Fonts: IM FELL English, Roman, Italic and SC.

## A film

`film-scaffold copperplate <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1465/film/`.
In `film.py` each `scene(t, cut, pw, ph)` returns tone, coordinate fields and contours; `frame()` engraves them, rules the border and
sets the caption. `render_all.sh` renders both cuts, 16:9 and 4:5.

## What makes it read as an engraving and not as a filter

1. Lines are iso-lines of **world** coordinates (wall height, floor x, vault arc, depth), so they converge on the vanishing
   point and move with the camera. The LOD inserts lines as a surface nears and fades odd lines as it recedes, so the screen
   spacing stays about 7 px at 1080p.
2. Tone becomes **line width** first (one family up to 70 % cover at T 0.58), then an **oblique** cross family (b = z + 0.55 y,
   not 90 degrees, which gives diamond lozenges rather than a screen-door grid), then dots in the lozenges. Lights break into flicks.
3. Atmospheric fade to **blank paper**: tone x 1/(1 + (t/16)^2). The vanishing point is uncut paper, which the T1465 story uses.
4. Contours are analytic distance lines (door frames, cornices) that fade as the bays crowd (`P/|grad z| < 4 px`); figures,
   plaques and lettering are cairo paths with their own screen-space hatch; per-glyph wall matrices put text in perspective.
5. Print: plate mark bevel, plate tone inside it, a hand-ruled double border, captions engraved in the margin below the plate.
6. A screen-space engraving filter over a 3D render slides over the picture like a shower door; world lines do not.

## What went wrong before

- A zero-width line still drew at 50 % (`clip(w + 0.5 - d)`): use `clip(min(w + 0.5 - d, 2w))`, or blank areas fill with ghost lines.
- Cloudy blotches in the darks came from noise on width and ink density (±10 % at 11-24 px): in near-solid areas a small change in
  the gap reads as dirt. Keep pressure ±3 % at 28 px and ink density ±2.5 % at 90 px.
- A cross family at 90 degrees to the first gave a mechanical grid of white dots in the darks; an oblique family reads as hand work.
- Contours converging on the vanishing point made a black star there: fade contour width with fog and with bay density.
- One affine text matrix for a whole name on a receding wall squeezed and overlapped the near names; one matrix per glyph fixed it.
- Figures as wide "snowman" blobs read as clip art; slim frock-coat silhouettes (head 1/9.5 of the height) read as engraved staffage.
- Overlapping dark figures merge into one blob: stroke a paper-white gap (hpx/50, 1.2-3.5 px) round each, far to near,
  clearing the fill and line sheets under it (`Overlay.figure` in film.py).
- Fading figures out near the camera left half-transparent ghosts over the hatching: let side figures leave the frame, and bring
  walkers in out of the fog at the vanishing point instead of from behind the camera.
- b = z + 0.55 y made moire on long side walls; use b = z + 0.18 y there.
- File size: lines that boil on twos make every frame new. CRF 20 gave 192 MB for 89 s at 16:9; CRF 24 gave 107 MB with
  SSIM 0.983 against the PNGs (CRF 28: 0.978, but the dots in the figures and the fine vault lines smeared).
- Speed: about 1 s a frame single-process at a 1790x887 plate, but only 1.8 frames/s wall with 12 fork workers (numpy is
  memory-bound on this laptop): 2135 frames took 1200 s for 16:9 and 814 s for 4:5. Re-render only the changed ranges
  (`render.py <out> <cut> f0:f1`).
