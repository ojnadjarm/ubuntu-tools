---
name: copperplate
description: Copperplate engraving and Escher-like line hatching made 100% with code (numpy + pycairo + OpenCV, CPU, headless) - burin lines as iso-lines of world coordinates with level-of-detail line insertion (even spacing all the way to a vanishing point, correct motion, no shower-door), width swelling with tone, oblique cross-hatching, lozenge dots, flicks in the lights, tapered contours, intaglio print (plate mark, plate tone, laid paper, ink spread), engraved lettering in IM FELL. Use for "engraving", "copperplate", "etching look", "line hatching", "Escher", "Doré", "Piranesi", "banknote / intaglio", "woodcut-like lines", or a narrated film in that style (T1465).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: engraving, copperplate, copper plate, intaglio, burin, etching look, line engraving, cross-hatching, hatching, Escher,
Doré, Piranesi, Dürer, banknote engraving, steel engraving, old print, plate mark, engraved vignette, engraved lettering.

# copperplate: tone + coordinate fields -> burin lines -> press

Engine: `scripts/copperplate.py` (one module). Venv `~/.local/opt/inkwash` (numpy, opencv, pycairo; recipe in `/ink-wash`). Fonts (OFL)
in `fonts/`: IM FELL English Roman and Italic, IM FELL English SC (digitised Fell types, 17th c.). `copperplate.py` sets
`FONTCONFIG_FILE` to `fonts/fonts.conf` on import. Not for riso (`/riso-print`), ink wash (`/ink-wash`), clean-line comics
(`/ligne-claire`), paper cut-out (`/paper-cutout`) or real 3D (`/code-hero-render`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1465/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/copperplate; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                   # 7 PASS lines, about 2 s
mkdir -p $P/vo $P/audio && cp ~/agent-work/motion/T1465/film/{film.py,look.py,render.py,sheet.py,make_timeline.py,render_all.sh,encode.sh,deliver.sh} $P/
# 1. vo/unit.json ({name}word marks) -> /kokoro-narration -> make_timeline.py -> timeline.json
# 2. film.py: each scene(t, cut, pw, ph) returns (T, a, b, contour_ink, ref); frame() engraves, rules the border, sets the caption
$PY look.py 16x9 2,9,26,38 look/a && $PY sheet.py look/a.jpg 2 960 look/a_*.png      # look-dev stills (~1 s each), Read the sheet
heavy run --ticket T<n> -- ./render_all.sh                    # both cuts natively (16:9 and 4:5)
python3 audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API (`copperplate.py`)
| Call | Gives |
|---|---|
| `engrave(T, a, b, burin, s=7.0, ref=)` | ink 0..1: lines along iso-`a` for all tones, oblique cross lines along iso-`b` from T 0.5, lozenge dots from T 0.8, flicks in the lights |
| `family(a, cov, burin, s)` | one line family: LOD from `np.gradient(a)` keeps `s` px spacing, odd lines fade out as they crowd; returns ink, fraction, px spacing |
| `Burin(h, w, pose)` | the hand for one pose: line wobble (0.3 px) and pressure; reseed per pose (on twos) for the boil |
| `Sheet(w, h)` | cairo A8 ink layer: `swell(pts, w)` tapered burin cut, `text(s, x, y, size, family, italic, anchor, matrix)` |
| `Press(W, H, plate)` / `.print(ink, pose)` | laid paper, plate tone, plate mark emboss, ink spread and sheen -> uint8 RGB; paper fixed, ink varies |
| `plate_rect(W, H)`, `wrap_balanced`, `mask`, `noise`, `ROMAN ITALIC CAPS`, `PAPER INK` | layout, captions, helpers |

## The look (what made it read as an engraving)
1. Lines are iso-lines of **world** coordinates (wall height, floor x, vault arc, depth), so they converge on the vanishing
   point and move with the camera. The LOD inserts lines as a surface nears and fades odd lines as it recedes, so the screen
   spacing stays about 7 px at 1080p.
2. Tone becomes **line width** first (one family up to 70 % cover at T 0.58), then an **oblique** cross family (b = z + 0.55 y,
   not 90 degrees, which gives diamond lozenges rather than a screen-door grid), then dots in the lozenges. Lights break into flicks.
3. Atmospheric fade to **blank paper**: tone x 1/(1 + (t/16)^2). The vanishing point is uncut paper, which the T1465 story uses.
4. Contours are analytic distance lines (door frames, cornices) that fade as the bays crowd (`P/|grad z| < 4 px`); figures,
   plaques and lettering are cairo paths with their own screen-space hatch; per-glyph wall matrices put text in perspective.
5. Print: plate mark bevel, plate tone inside it, a hand-ruled double border, captions engraved in the margin below the plate.

## Pitfalls (measured, T1465)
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
