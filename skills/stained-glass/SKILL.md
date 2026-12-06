---
name: stained-glass
description: Stained glass with light passing through, made 100% with code (numpy + OpenCV + pycairo, CPU, headless) - leaded pieces rasterised to a label map (leads re-form round moving pieces every frame), pot-metal glass per piece (own density, tint, streaks, seeds, texture direction; Beer-Lambert), grisaille trace / matte / stickwork, iron saddle bars, halation over the leads, coloured spill on stone, Chartres lancet builders (border + pearls, diamond mosaic, medallion frames, quarries), and a church view that ray-marches coloured shafts and floor pools from the rendered window. Use for "stained glass", "cathedral window", "leaded glass", "Chartres", "rose window", "light through glass", or a narrated film in that style (T1467).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: stained glass, cathedral window, church window, leaded glass, lead came, Chartres, Sainte-Chapelle, rose window,
lancet, medallion window, grisaille, light through coloured glass, god rays through a window, Tiffany-like glass.

# stained-glass: pieces -> label raster -> glass, lead, paint -> backlight -> halation

Engine: `scripts/stainedglass.py` (one module) + `scripts/lancet.py` (Chartres builders). Venv `~/.local/opt/inkwash`
(numpy, opencv, pycairo, scipy; recipe in `/ink-wash`). Fonts (OFL) in `fonts/`: IM FELL English Roman, Italic, SC;
`stainedglass.py` sets `FONTCONFIG_FILE` on import. Not for engraving (`/copperplate`), ink wash (`/ink-wash`), charcoal
(`/charcoal`), paper cut-out (`/paper-cutout`) or real 3D (`/code-hero-render`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1467/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/stained-glass; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                   # 8 PASS lines, about 4 s
mkdir -p $P/vo $P/audio && cp ~/agent-work/motion/T1467/film/{film.py,church.py,render.py,sheet.py,look.py,lookset.py,make_timeline.py,encode.sh,deliver.sh} $P/
# 1. vo/unit.json ({name}word marks) -> /kokoro-narration -> make_timeline.py -> timeline.json
# 2. film.py: build_static() once, scene_<x>(t) returns moving Pieces + Paint per medallion; frame(t) renders the 1920x1350
#    open gate and crops 16x9 = (0,135,1920,1080) and 4x5 = (420,0,1080,1350), captions drawn per cut (.copy() the slice)
$PY lookset.py 4,24,40,57,74 look/a 16x9 && $PY sheet.py look/a.jpg 2 960 look/a_*.png   # look-dev stills, Read the sheet
heavy run --ticket T<n> -- $PY render.py frames all 12          # both cuts from one render
$PY audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API (`stainedglass.py`, `lancet.py`)
| Call | Gives |
|---|---|
| `Piece(poly, glass, light=1, seed, org, ang, streak)`, `.moved(dx, dy, rot, sc, about, light)` | one cut piece in world units; `glass` a `GLASS` key or linear RGB |
| `Cam(cx, cy, s, w, h)` | world -> px (s px per unit); `.bounds()`, `.grid()` |
| `render(pieces, cam, sky, paint, iron, lead_w=0.8, exposure, stone, halation, spill, return_linear)` | uint8 RGB (or linear): label raster, per-piece glass, leads, grime, paint, bars, backlight `sky(xs, ys)`, halation, stone, ACES |
| `Paint(cam)`: `.line(pts, w, alpha, taper)`, `.fill(poly, alpha, matte)`, `.scratch(pts, w)`, `.text(s, x, y, size, ...)` | grisaille trace, matte wash (blurred, stippled), stickwork cleared out of the matte, painted letters |
| `Iron(cam)`: `.line`, `.arc` | saddle bars and armature rings (opaque; the halation lets bright glass bleed a little over them, as in a real window) |
| `Lancet(x0, x1, ys, yb, bw, mr, my)`: `.border()`, `.mosaic()`, `.frame(cy)`, `.field(cy)`, `.bars(iron)` | Chartres lancet: blocks + pearls, diamond mosaic with gold nodes, ruby + pearl medallion frames, scene disc, ferramenta |
| `ground(clip, size, colours, rng)`, `quarries(clip, d, glass)` | Voronoi-cut ground and plain diamond quarries, clipped to a convex polygon |
| `circle`, `ring_segs`, `wedge`, `lancet`, `voronoi_cells`, `clip_poly`, `inside_convex`, `wobble`, `masonry`, `finish` | shapes and the photo finish |

## The look (what made it read as glass made by a master hand)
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

## Pitfalls (measured, T1467)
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

Last verified: 2026-11-03 (T1467).
