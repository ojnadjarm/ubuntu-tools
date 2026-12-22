---
name: stained-glass
description: Stained glass with light passing through, made with code. Use for stained glass, cathedral window, leaded glass, Chartres, rose window, light through glass, a narrated film in that style.
---

# stained-glass

Engine: `scripts/stainedglass.py`; Chartres windows: `scripts/lancet.py`. The docstrings explain the calls. Python:
`~/.local/opt/inkwash/bin/python`. Fonts: IM FELL English.

## A film

`film-scaffold stained-glass <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1467/film/`.
In `film.py`, `build_static()` runs once and `scene_<x>(t)` returns the moving pieces and paint; `frame(t)` renders 1920x1350 and crops
both cuts.

## What makes it read as glass and not as a filter

1. **Light is the render**: radiance = backlight x glass transmittance^(thickness). Each piece has its own sheet window (rotated,
   offset sample of one tileable thickness texture), density (exp(0.34 u)) and tint, so the grain breaks at every lead.
2. **Leads are a distance to a label change**, not drawn outlines: animated pieces re-lead themselves, and nothing ever leaks.
   Grime darkens the glass next to the lead (0.48 exp falloff) plus weathering crust from the stipple.
3. **Grisaille** in three layers: trace (opaque, tapered), matte (blurred, stippled) and stickwork scratched out of the matte
   (jewel highlights, diapered grounds). Painted letters use IM FELL with a stroke weight.
4. **Halation**: bright glass bleeds over leads at three scales, blue the most; stone around catches a little coloured spill.
5. **Chartres grammar**: the deep cobalt blue dominates, ruby frames, white pearls, gold mosaic nodes, a block-and-pearl border,
   iron bars following the medallions. Small white and gold pieces are the sparkle; keep big white areas low (`light` 0.5-0.6).
6. **Church view** (`T1467/film/church.py`): a pinhole camera in front of the wall plane; the wall from a cached linear render
   of the whole window, the floor lit by the window radiance projected along the sun direction, shafts ray-marched at quarter
   resolution (28 samples) from a blurred glass map, additive dust motes.

## What went wrong before

- Exposure: sky 5.0 washed every colour to pastel; sky 1.7-1.75 with lead_w 0.8 and a dark lead ambient kept the jewel depth.
- Blue first read as cyan: the cobalt needs G under 0.1 of B in linear (0.026, 0.080, 0.58), plus per-piece density.
- A wedge band with a slanted edge left triangles of no-glass between the pieces: build scene grounds as full cells, then
  clip every scene piece to the medallion field polygon.
- Lancet border pieces vanished on the straight sides when the outline walk skipped its end points (`o[1:-1]`): walk it all.
- Captions drawn twice in the 4:5 cut: the 16:9 crop was a numpy view of the gate; `.copy()` each crop before drawing.
- Church: a cache rectangle showed at the wall edge and black past it; feather (25 units) into procedural masonry with the
  same stone albedo (STONE 0.024), and ramp the spill and shafts in over 2.8 s or the cut opens on haze.
- Dark dots instead of motes: motes must be additive light, not alpha over. Floor went black outside the pools: add a
  0.07 ambient plus a blurred bounce of the pools. Ghost rings in the shafts: blur the shaft glass map (sigma 5 at 1/4 res).
- Unlit glass still has to read as glass: fade a piece to a dim blue mix, never to black (black reads as a hole).
- Speed: about 1.2 s a frame single-process at 1920x1350; 12 workers under `heavy` (load 12-14) rendered 1958 frames, both
  cuts, in 1112 s (0.57 s/frame wall). The church cache (`wall_cache.npz`) is built once; delete it when the window changes.
- Grey leads (0.35-0.53 of the glass beside them) are right: the halation of a real window does that. The iron bars stay the darkest.
