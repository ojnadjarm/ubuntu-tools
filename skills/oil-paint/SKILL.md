---
name: oil-paint
description: Impressionist oil paint made 100% with code (numpy + OpenCV + pycairo + a small C compositor, CPU, headless) - bristle brushstrokes with paint load, touch-down heap, edge ridges, bristle grooves and dry-brush tails; strokes seeded on a cairo source in each plane's own pixels (Meier anchoring, no swimming), coarse to fine where the picture needs detail (Hertzmann), oriented by the structure tensor and stopped at edges (Litwinowicz); broken colour with coloured shadows; grey (lead white + ivory black) or colour per stroke; raking gallery light over the impasto on primed linen; boil on twos. Use for "oil painting", "Impressionist", "Monet", "brush strokes", "impasto", "painterly", "Loving Vincent", "Hammershøi", "colour reveal", or a narrated film in that style (T1468).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: oil paint, oil painting, Impressionist, Monet, Renoir, Pissarro, Sisley, Hammershøi, Van Gogh strokes, painterly,
brushstrokes, impasto, alla prima, broken colour, plein air, Loving Vincent, painted animation, grisaille to colour, colour
reveal, black-and-white to colour.

# oil-paint: source picture -> strokes (coarse to fine) -> C compositor -> raking light on linen

Engine: `scripts/oilpaint.py` + `scripts/oilc.c` (compiled to `_oilc.so` by gcc on first import; delete it to rebuild).
Venv `~/.local/opt/inkwash` (numpy, opencv, pycairo; recipe in `/ink-wash`). Fonts (OFL) in `fonts/`: Cormorant Garamond
(roman + italic, variable); `oilpaint.py` sets `FONTCONFIG_FILE` on import, family `op.SERIF`. Not for watercolour/sumi-e
(`/ink-wash`), charcoal (`/charcoal`), engraving (`/copperplate`), stained glass (`/stained-glass`) or real 3D
(`/code-hero-render`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1468/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/oil-paint; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                   # 8 PASS lines, about 2 s
mkdir -p $P/vo $P/audio $P/look && cp ~/agent-work/motion/T1468/film/{film.py,render.py,sheet.py,look.py,gapcheck.py,make_timeline.py,encode.sh,deliver.sh} $P/
# 1. vo/unit.json ({name}word marks) -> /kokoro-narration -> make_timeline.py -> timeline.json
# 2. film.py: <plane>_src() draws each source with cairo (plane px, often at half res); init() builds Layers once
#    (Layer(srcs, scale, origin, rng, bank, radii=[(r, detail_thr, aspect, spacing), ...])); gate(t) paints planes back to front
$PY look.py 3,22.5,28,36,67 look/a && $PY sheet.py look/a.jpg 3 640 look/a_*.png      # look-dev stills, Read the sheet
heavy run --ticket T<n> -- $PY render.py frames all 12        # both cuts from one 1920x1350 gate
python3 audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API (`oilpaint.py`)
| Call | Gives |
|---|---|
| `BrushBank(seed, per=6, length=384)` | 18 bristle masters (3 aspect classes) with pyramids; `.pick(aspect, rng)` variant per stroke |
| `seed_strokes(src, scale, radius, rng, mask, detail, thresh, angle_field, aspect, spacing, bank)` | one layer: x, y, ang, len, wid, var, jit, rank (plane px, random paint order) |
| `concat(*layers)`, `sample(src, scale, x, y)` | join layers coarse first; bilinear colour at stroke centres |
| `broken(col, jit, amount, shadow_tint, light_tint, tints)` | value + warm/cool + chroma jitter, violet shadows, warm lights (`tints=0` for grey work) |
| `grey(col)` | lead white + ivory black: the value only |
| `angle_noise(h, w, rng, base, spread, cells)` | a painter's default direction for flat areas (patches that turn slowly) |
| `Linen(w, h)` | primed linen albedo + weave height, fixed to the frame (each frame painted on the same board) |
| `Frame(linen, bank)`: `.paint(x, y, ang, len, wid, var, c1, c2, op, hs, level)`, `.finish(light, relief, gloss, shine, exposure, vignette)` | strokes in screen px (C, one call per frame); raking light -> uint8 RGB |
| `cairo_surface(w, h)`, `surface_rgb(surf)` | source drawing helpers (un-premultiplied RGB + alpha) |

## The look (what made it read as oil by a master hand)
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

## Pitfalls (measured, T1468)
- Per-stroke numpy compositing cost 35-280 us a stroke (0.9 s for 8k strokes); the C compositor with a per-row span of the
  rotated rectangle does 50k strokes in about 0.3 s.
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

Last verified: 2026-11-03 (T1468).
