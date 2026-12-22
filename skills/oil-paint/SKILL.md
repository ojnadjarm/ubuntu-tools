---
name: oil-paint
description: Impressionist oil paint made with code, stills or film. Use for oil painting, Impressionist, Monet, impasto, painterly, Loving Vincent, Hammershøi, grey turning to colour.
---

# oil-paint

Engine: `scripts/oilpaint.py` and `scripts/oilc.c` (delete `_oilc.so` to rebuild); the docstrings explain the calls. Python:
`~/.local/opt/inkwash/bin/python`. Font: `op.SERIF`.

## A film

`film-scaffold oil-paint <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1468/film/`.
In `film.py`, `init()` builds the paint layers once and `gate(t)` paints the planes back to front; both cuts come from one
1920x1350 frame. Filters (Kuwahara, `xphoto.oilPainting`) read as a photo with a filter.

## What makes it read as oil and not as a filter

1. **Strokes are anchored in the world, not the screen.** Each plane's strokes live in its own pixels; the camera projects
   them (two planes at depths 1 and 2 give the doorway real parallax). Nothing swims; a light boil (0.035 W, 0.03 rad, on
   twos) keeps it alive like Loving Vincent.
2. **Coarse to fine where needed** (Hertzmann): radii ~19 / 8.5 / 3.6 plane px; mid and fine only where |src - blur| is high,
   so walls stay broad and faces, letters and edges get small strokes. Edge-aligned strokes stay long; only crossing strokes
   are shortened (Litwinowicz).
3. **The brush, not a stamp**: a flat touch-down (not a round cap), a slight swell, a ragged taper, bristles that run dry at
   their own points, a second colour streaked through some bristles (wet-in-wet), height = heap + edge ridges + grooves,
   blurred W/18 so the light rolls instead of cutting.
4. **Light**: raking light from the upper left, relief 0.9, gloss 0.10, shine 28; grey work at `hs` 0.5-0.7, the colour
   garden and poppy dabs at 1.0-1.2 (Monet's paint is thicker than Hammershøi's).
5. **Colour**: broken colour around the source colour (value 7 %, warm/cool 5.5 %, chroma 25 %) plus violet in shadows and
   warm in lights; poppies as explicit dabs, not seeded from the source. Black is painted with blue in it.
6. **Grey to colour is per stroke**: `c = grey + (colour - grey) * clip((t - rev_i) / 0.45)`, with `rev_i` from the distance
   to the first coloured thing; the same strokes, only the colour is new.

## What went wrong before

- Heights in master px gave cliffs at every stroke edge: an emboss filter ("cobblestones"). Height in units of the half-width
  x 0.14, blurred W/18, and `level` 0.8 (new paint levels the old) read as paint.
- Round caps on both ends read as toothpaste worms; random RGB jitter read as rainbow confetti on a grey wall.
- `broken()` light tints on grey work made white specks like dust; use `tints=0` for black-and-white layers and the card.
- A figure appearing stroke by stroke in view looks like dirt on the canvas; fade figures in off screen.
- A figure plane in the camera path explodes into huge dark strokes; fade it out first. A rank-wise dissolve looked like
  confetti; a uniform opacity fade over 0.5 s reads as a ghost walking into the light.
- Sky drawn only down to the horizon left a black gap where the field curved below it: lay a far-meadow band first.
- A wide view through a doorway needs far more of the back plane than the doorway suggests (the garden ran out by up to
  218 screen px in 231 frames): add a reflected apron layer (own rng) and check with the film's `gapcheck.py`.
- The back plane peeks through gaps between wall strokes as coloured specks: cull it to the doorway's projected rectangle.
- A white flood over impasto reads as bubble wrap: lower `relief` with the flood.
- Depth eased in 1/(z - D) crams a doorway crossing into the end of a long segment: put a key at the doorway (D ~0.86).
- Speed: init 4 s; about 0.5 s a frame single-process at 1920x1350 (60-80k strokes in view at most); 12 workers under
  `heavy`: 1848 frames in 495 s (0.27 s/frame wall).
