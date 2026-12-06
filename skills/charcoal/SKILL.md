---
name: charcoal
description: Charcoal and chalk on black paper made 100% with code (numpy + OpenCV + pycairo, CPU, headless) - equalised paper tooth with pressure-vs-tooth deposit (broken pastel edges), LOD chalk hatching along world coordinates, stump smudge and glow, trois-crayons pigments (white chalk, charcoal haze, sanguine), eraser discs, Kentridge erasure ghosts, hand-chalked lettering (Caveat), plus a numpy Schwarzschild ray tracer (Luminet thin disk, redshift, shadow). Use for "charcoal", "chalk", "pastel on black paper", "Kentridge", "chalkboard drawing", "black hole image", or a narrated film in that style (T1466).
---

> Opt-in image model (T1632): create / draw / design / represent = make it yourself by code; an image model only when the requester asks for an AI image; a generated image is a concept, never the delivered asset.

Triggers: charcoal, chalk, pastel, conte, sanguine, red chalk, trois crayons, black paper, chalkboard, blackboard drawing,
smudged drawing, stump, Kentridge, erasure animation, palimpsest, black hole, accretion disk, event horizon, Luminet, lensing.

# charcoal: paper tooth -> pressure fields -> deposit -> trois-crayons composite

Engine: `scripts/charcoal.py` (medium) and `scripts/schwarzschild.py` (black hole image). Venv `~/.local/opt/inkwash` (numpy,
opencv, pycairo; recipe in `/ink-wash`). Font (OFL) in `fonts/`: Caveat (variable, Bold used); `charcoal.py` sets
`FONTCONFIG_FILE` to `fonts/fonts.conf` on import. Not for engraving (`/copperplate`), ink wash (`/ink-wash`), riso
(`/riso-print`), clean-line comics (`/ligne-claire`), paper cut-out (`/paper-cutout`) or real 3D (`/code-hero-render`).

## Steps (a narrated film; worked example `~/agent-work/motion/T1466/film/`)
```bash
PY=~/.local/opt/inkwash/bin/python; S=~/.claude/skills/charcoal; P=~/agent-work/motion/<T>/film
bash $S/tests/smoke.test.sh                                   # 7 PASS lines, about 6 s
mkdir -p $P/vo $P/audio && cp ~/agent-work/motion/T1466/film/{film.py,ticks.py,render.py,look.py,sheet.py,make_timeline.py,encode.sh,deliver.sh} $P/ && cp ~/agent-work/motion/T1466/film/audio/score.py $P/audio/
# 1. vo/unit.json ({name}word marks, '|' = 0.65 s pause) -> /kokoro-narration -> make_timeline.py -> timeline.json
# 2. film.py: elements draw into cairo Sheets (lines, fill, ghost, red), the hole into coverage maps; frame(t) -> {cut: RGB}
$PY render.py look/a "t=1,12.5,24,44" 4 && $PY sheet.py look/a.jpg 2 960 look/a/16x9/*.png   # look-dev stills, Read the sheet
$PY render.py draft 0:<n>:12 12                               # 2 fps draft of the whole film, then a contact sheet
heavy run --ticket T<n> -- $PY render.py frames all 12        # open gate 1920x1350 -> frames/16x9 + frames/4x5 (crop-only)
$PY audio/score.py && ./encode.sh ~/drop/<T> && ./deliver.sh ~/drop/<T>
```

## API
| Call | Gives |
|---|---|
| `Paper(h, w, seed)` | `.tooth` equalised 0..1 (peaks catch chalk first), `.soft`, `.relief`, `.base` mottled black, `.light` raking falloff, `.X .Y` |
| `deposit(P, paper, soft)` | chalk coverage: covers where `tooth > 1 - P`; P = 0 is bare paper, P >= 1.1 fills the valleys |
| `hatch(a, b, cov, s, seg, seed, width, wob)` | stroke pressure along iso-`a` lines (LOD keeps ~s px spacing), broken into tapered strokes along `b` (seg world units) |
| `stump(S, paper, streak)`, `streaks(a, ds)` | smudged chalk pressed into the valleys; smear streaks along iso-`a` |
| `Frame(paper).lay(cov, pigment, a)` / `.photograph(flicker)` | trois-crayons composite (`CHALK`, `CHARCOAL`, `SANGUINE`, `EMBER` on `PAPER`), relief and light -> uint8 RGB |
| `Sheet(w, h).line(pts, w, alpha, wob)` / `.text(s, x, y, size)` | cairo A8 chalk-stick lines with tapered ends; Caveat lettering |
| `chalk_line_pressure(mask, paper, seed)` | a line mask -> pressure with the hand's slow press and lift; reseed per pose for the boil |
| `schwarzschild.Hole(cache, incl, rin, rout).image(X, Y)` | per pixel (M units): disk `r`, azimuth `psi`, image order `n`, `g`, intensity `I`, `shadow`, `sky` direction |

## The look (what made it read as chalk on black paper)
1. **Tooth threshold, not a filter:** coverage = smoothstep(0, soft, P - (1 - tooth)) on an equalised tooth (rank transform), so
   mean coverage tracks pressure and every stroke edge breaks on the paper grain.
2. **Strokes on a smudge:** stumped chalk (`stump`, blur 3.5 px) and a wide glow under the strokes; strokes alone read as
   scratches, smudge alone reads as airbrush.
3. **Hatch along the subject's own coordinates:** the disk is hatched along iso-r of the ray-traced hit point, broken along
   the orbit arc, with a slow 2.5 px wander (`wob`) so lines are not combed; the strokes drift with the orbit (`psi - Ωt`).
4. **Trois crayons:** white chalk for light, charcoal (0.24 grey) for haze, sanguine for anything redshifted or near the hole.
5. **Kentridge:** draw over an erased patch (`G["erase"]` discs blurred 4 px), leave smudged ghosts of past poses (falling
   watch every 0.25 s at 0.7^k; zoom ghosts = the current coverage warped to the previous camera scale), boil lines on twos.
6. **The hole is bare paper:** Luminet's thin disk at 82 degrees from an orbit table u(b, phi) (2400 x 1600, built in under 1 s,
   cached `.npz`); image n hits at phi = atan2(sin a sin i, cos i) + pi/2 + n pi via `cv2.remap`.

## Pitfalls (measured, T1466)
- `smooth(-soft, soft, P - (1 - tooth))` inked about 10 % of the paper at zero pressure (white speckle over the whole sheet):
  the lower edge must be 0.
- A laid-line term (sin y / 5.3 at 0.22) in the tooth made every stroke break into horizontal dashes; 0.07 keeps a hint.
- Hatching at 6.5 px spacing and 0.6 seg read as fingerprints; chalk needs s 9-10 px, seg 1.8-2.6 M, width 1.1, pressure x1.25.
- Dim caption words drawn at alpha 0.42 broke into grain (pressure too low for the tooth); deposit them at full pressure and
  lay the coverage at 0.46.
- A stylised deflection `vy += 2y/r^3 dx * k` gives a total bend of 4k/b: k = 1 is the real weak-field angle; k = 9 swung a
  "passing" ray through the hole and back out.
- Speed: one frame (1920x1350, hole + 6 cairo sheets) is about 2 s with OpenCV's own threads, 10-13 s single-threaded; 12 fork
  workers with `cv2.setNumThreads(1)` gave 1.34 frames/s wall (1746 frames in 1303 s, 14789 s CPU). Without the thread cap the
  workers oversubscribed (load 18) and a draft ran at 0.85 frames/s.
- A nested `( ... ) &` inside a background shell was killed with the shell after 44 frames: run the render as the background
  command itself.
- The hole geometry (`Hole.image`) is cached per camera key in the worker; only the stroke phase changes on static shots.

## Files
- `scripts/charcoal.py`, `scripts/schwarzschild.py`; test `bash tests/smoke.test.sh`; font `fonts/Caveat.ttf` (OFL).
- Worked film: `~/agent-work/motion/T1466/film/` (`film.py` scenes, `ticks.py` shared tick times, `audio/score.py`, `encode.sh`, `deliver.sh`).
- Guide: `guide charcoal`.
