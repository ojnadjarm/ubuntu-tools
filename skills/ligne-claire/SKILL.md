---
name: ligne-claire
description: Ligne claire comic art made with code. Use for ligne claire, Hergé, Tintin style, clean line comic, comic page, motion comic, comic panels, speech balloon, a narrated film in that style.
---

# ligne-claire

Kit: `scripts/lc.py`; ready subjects (ship, figure, sea, harbour, tools): `scripts/art.py`. The docstrings explain the calls. Python:
`~/.local/opt/inkwash/bin/python`. Set `FONTCONFIG_FILE=<skill>/fonts/fonts.conf` before the first text call, or the lettering
font is missing: Comic Neue, and Bangers for sounds.

## A film

`film-scaffold ligne-claire <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1462/film/`.
In `film.py`: SCENES has one function per panel (1000x860), MOVES the camera, CUTS the page (four columns in 16:9, three in 4:5). Before
the long render look at a 2 fps draft: `$PY render.py look/d1 16x9 0:2076:12 12 && $PY sheet.py look/d1 look/d1.jpg 12 213`.

## What makes it read as ligne claire and not as a filter

1. One contour weight (2.4-2.6 px at panel scale), panel borders 4.2 px, detail lines 0.6-0.8 of the contour, all round caps.
2. Flat colour only; skies as 2-4 flat horizontal bands (Moebius dusk: blue, lilac, peach, straw); one crisp flat shadow where a form
   needs it (the wale shadow on the hull at 22 % ink). No gradients, no hatching.
3. Details make it Hergé: a harbour town, amphorae, rope coils, tools on the wall, a far sail. Sparse panels read as clip art.
4. Panels ink themselves (`reveal` 0 -> 1 over 0.75 s, each line delayed 0-0.45 by its start point), then colour floods in over 0.4 s.
5. Narration as comic captions drawn in the frame (both cuts drawn natively, so no libass and no crop).
6. Draw it as vectors: line art over a 3D model reads as a render with a filter, and wobbly-line libraries as a sketch.

## What went wrong before

- Multiply-blended fills fail on overlaps (a white cloud on blue sky stayed blue): fill OVER, multiply the paper grain once at the end.
- Clouds built from overlapping circle arcs as one polygon showed the inner arcs; the upper envelope of the circles is one clean line.
- A closed Catmull-Rom through a rectangle's corners overshoots: the square sail bulged above its yard. Build straight edges explicitly.
- Sea drawn behind a hull leaves the underwater planks visible: draw `art.fore` (water in front) after every floating hull.
- In the line-art pass, coloured strokes (wood grain, eye rim) read as brown smudges; `stroke`/`brush` skip non-INK colours there.
  Filled dots (trenails, oar ports) popped in before the lines: gate them with `lc.dots_ok()`.
- Trenail dots in local units grow with a 2.75x close-up into blobs: radius `2.4 / s`.
- Speed (12 fork workers, `heavy`): a 1000x860 panel view 0.05 s/frame wall; the whole-page view (12 panels) about 0.15 s/frame.
- 16:9 at zoom 1 shows 460 px of the neighbouring panels: keep future panels blank (border only) so nothing is spoiled.
- `mv-review` "frozen" on 2-4 s panel holds: push every panel view in 3 % over 10 s. A fast pan into a dark panel inked on bright
  paper counted 4 flashes/s: pan 1.25 s, ink on arrival, colour flood 1 s there (3/s). Tag colour with the `h264_metadata` bsf.
