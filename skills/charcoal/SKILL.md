---
name: charcoal
description: Charcoal and chalk on black paper, made with code, stills or film. Use for charcoal, chalk, pastel on black paper, Kentridge, chalkboard drawing, black hole image, a narrated film in that style.
---

# charcoal

Engine: `scripts/charcoal.py`; a black hole image: `scripts/schwarzschild.py`. The docstrings explain the calls. Python:
`~/.local/opt/inkwash/bin/python`. Font: Caveat.

## A film

`film-scaffold charcoal <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1466/film/`.
In `film.py` the elements draw into `Sheet`s and `frame(t)` returns one picture per cut. Before the long render look at a 2 fps
draft of the whole film: `$PY render.py draft 0:<n>:12 12`, then a contact sheet.

## What makes it read as chalk on black paper and not as a filter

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

## What went wrong before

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
- The hole geometry (`Hole.image`) is cached per camera key in the worker; only the stroke phase changes on static shots.
