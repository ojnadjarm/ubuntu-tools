---
name: ligne-claire
description: Ligne claire comic art (Hergé, E. P. Jacobs, clean Moebius) made 100% with code (pycairo + numpy, CPU, headless) - even ink contours, brush-pen detail strokes, flat colour, Hergé clouds, flat-band skies, panels and gutters, pale-yellow narration boxes, speech and thought balloons, onomatopoeia, page-space paper grain, panels that ink then colour themselves. Use for "ligne claire", "Hergé / Tintin style", "clean line comic", "comic page", "motion comic", "comic panels", "speech balloon", or a narrated film in that style (T1462).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: ligne claire, clear line, Hergé, Tintin look, Moebius, Jacobs, bande dessinée, BD, comic strip, comic page, motion comic,
panel, gutter, caption box, narration box, speech balloon, thought balloon, onomatopoeia, SFX lettering, flat colour, ink then colour.

# ligne-claire: page -> panels -> drawn subjects -> narration boxes -> paper

Kit: `scripts/lc.py` (one module, state only in `lc.MODE`). Subjects: `scripts/art.py` (galley built plank by plank, standing figure
in profile in two modes, flat skies, sea, fore water, quay, Athens, town, amphora, rope, tools). Venv `~/.local/opt/inkwash` (numpy,
opencv, pycairo; recipe in `/ink-wash`). Fonts (OFL) in `fonts/`: Comic Neue (lettering), Bangers (SFX); set
`FONTCONFIG_FILE=<skill>/fonts/fonts.conf` before the first cairo text call. Not for 3D (`/code-hero-render`), ink wash (`/ink-wash`)
or blueprint cutaways (`/cutaway-style`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1462/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/ligne-claire; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                         # 5 PASS lines, about 2 s
mkdir -p $P/vo $P/audio && cp -r $S/scripts/*.py $S/fonts $P/ && cp ~/agent-work/motion/T1462/film/{film.py,render.py,make_timeline.py,encode.sh,deliver.sh,render_all.sh} $P/
# 1. vo/unit.json ({name}word marks) -> /kokoro-narration -> make_timeline.py (AT per clip) -> timeline.json
# 2. film.py: SCENES (one function per panel, panel-local 1000x860), MOVES (camera: panel index or "page"), CUTS (16x9 4 cols, 4x5 3 cols)
$PY render.py look/s1 16x9 "t=2,9,25,46,66" 12 && $PY sheet.py look/s1 look/s1.jpg 3 640   # look-dev stills, Read the sheet
$PY render.py look/d1 16x9 0:2076:12 12 && $PY sheet.py look/d1 look/d1.jpg 12 213           # 2 fps draft of the whole film
heavy run --ticket T<n> -- ./render_all.sh                                                    # both cuts, native, captions drawn in
python3 audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API (`lc.py`)
| Call | Gives |
|---|---|
| `cr(pts, n, closed)` | Catmull-Rom polyline through hand-placed points (the drawing primitive) |
| `shape(ctx, P, col, w)` / `fill` / `stroke` | flat fill + even round-capped contour; `fill` paints paper in line-art mode |
| `brush(ctx, P, w, taper)` | brush-pen detail stroke (thin ends, slight swell): waves, grain, hair, folds |
| `cloud(ctx, x, y, w, h, seed)` | Hergé cloud: upper envelope of round puffs on a flat base, one inner curl |
| `waves(ctx, x0, x1, y0, y1, t)` | drifting horizontal ink ticks on flat water |
| `caption_box(ctx, rows, cx, top, size)` / `wrap` | pale-yellow narration box, upper-case lettering, runs of (word, colour) |
| `balloon(ctx, cx, cy, w, h, tail, rows, thought=)` | speech balloon with tail, or thought balloon with bubbles |
| `sfx(ctx, "TOK!", x, y, size, rot, scale=)` | onomatopoeia: Bangers, yellow fill, heavy ink outline |
| `paper_tile(1024)` | periodic paper grain; multiply it once over the finished frame, in page space |
| `MODE["ink_only"]`, `MODE["reveal"]`, `dots_ok()` | line-art pass and staggered draw-on (each line grows from its start) |

## The look (what made it read as ligne claire)
1. One contour weight (2.4-2.6 px at panel scale), panel borders 4.2 px, detail lines 0.6-0.8 of the contour, all round caps.
2. Flat colour only; skies as 2-4 flat horizontal bands (Moebius dusk: blue, lilac, peach, straw); one crisp flat shadow where a form
   needs it (the wale shadow on the hull at 22 % ink). No gradients, no hatching.
3. Details make it Hergé: a harbour town, amphorae, rope coils, tools on the wall, a far sail. Sparse panels read as clip art.
4. Panels ink themselves (`reveal` 0 -> 1 over 0.75 s, each line delayed 0-0.45 by its start point), then colour floods in over 0.4 s.
5. Narration as comic captions drawn in the frame (both cuts drawn natively, so no libass and no crop).

## Pitfalls (measured, T1462)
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
- Film sound rule as in `/code-hero-render`: T1462 bed sat 27.2 dB (worst line) under the VO, bed above 6 kHz -58.6 dB.

Guide: `guide ligne claire` (`~/agents/KB/guides/ligne-claire.md`). Result: `~/drop/T1462/`.
