---
name: painted-film
description: Painted 3D/4D film engine (atelier, CLI `film`): oil strokes tied to surfaces, coloured from an EEVEE reference. Use for "painted film", "atelier", "film qa", "golden pair", "wedge", "turntable", fourd stills. Stills only: no video until he says the engine is complete.
---

Triggers: painted film, atelier, film qa, film paint, film ref, golden pair, loupe, wedge, crop, strip, clay, turntable,
look key, oil-tight, The Well, fourd hall, painted 3D, painted 4D.

# painted-film: scene -> reference (Blender EEVEE) -> paint (CPU strokes) -> check

Engine `scripts/atelier/` (library), CLI `film` (`~/agents/bin/film`), venv `~/.local/opt/inkwash`, Blender 5.0.1.
A frame is a pure function of (shot, look, t). Strokes are anchored to points of surfaces (4D: to lines through bodies)
and drawn flat on the picture; ornament and thin things (joints, cracks, chains, flames, dust) are marks
(`atelier/marks.py`), never sub-1.5 px geometry. The film's scene, kit and looks live with the film
(`~/projects/personal/fourd/film/`); the engine holds no film content and no picture file. Guide:
`~/agents/KB/guides/painted-film.md`. Lessons: `memory load games` (page `film.md`).

## Owner rules
1. **Stills only. No video, loop or clip of any length until he says the engine is complete** (11-28, 12-01).
2. His eye judges; the harness says where. `film check` prints numbers; none is a gate.
3. A brief carries a criterion: what he sees and says, judged by whom, on what, pass or fail. A job is delivered by its
   CHECK; a stage is done only by his word.

## Selftest
```bash
cd ~/agents/skills/painted-film && OPENBLAS_NUM_THREADS=1 ~/.local/opt/inkwash/bin/python -m unittest discover -s tests  # ~90 s
heavy run --ticket T<n> -- film qa turntable --work ~/agent-work/motion/T<n>/turntable -j 2   # ~33 s, 8 views
```
The turntable is a code-made fixture (`fixtures/turntable.py`: column, arch, hanging chain on one orbit): it runs
Blender and the paint end to end. Read the sheet `<work>/qa/turntable/turntable.jpg`.

## The ladder: the smallest thing that answers
| Rung | Command | Cost | Answers |
|---|---|---|---|
| 1 | a unit test on a code-made scene | seconds | does the code do what it says |
| 2 | `film qa crop SHOT --loupe N` | seconds to a minute | one close-up, painted from the seeds that touch it |
| 3 | `film qa pair SHOT [--set K=V]` | stop at 150 s | golden frames + loupes against the last commit: share changed, box, difference |
| 4 | `film qa wedge SHOT --loupe N --key K --values a,b,c` | one crop a value | one look key at up to 9 values, one sheet |
| 5 | `film qa clay` / `fml` | reference only / 3 drafts | plain shading beside the target; first, middle, last |
| 6 | `film qa strip SHOT --loupe N --n 24` | stop at 180 s | motion on one crop: **only when he lifts rule 1** |
| 7 | a still in `~/drop/<T>/` (`drop-link`) | his time | his word |

Climb one rung only when the one below cannot answer. Stop lines: pair over 150 s or strip over 180 s; a frame over 2x
its budget; E1-style reuse under 50 % of the time: stop and report, do not push on.

## Ledger
One line per job, planned or not: ticket, wall min, render min (heavy's CPU line), criterion, pass or fail, his word.
The lead writes it at each handback (`~/agents/po-fourd/state/RUNS.md`); every check prints `QA <check> <s> s`.

## Machine
- Runs over 30 s: `heavy run --ticket T<n> -- ...` (heavy slice: MemoryHigh 20 G, MemoryMax 26 G). One Blender at a
  time (`pgrep -xc blender`).
- Memory a paint worker: hall-wide about 9 GB; 3 workers were killed by systemd-oomd. Hall-wide `-j 1`, at most `-j 2`;
  the turntable and the tests fit `-j 2`.
- `OPENBLAS_NUM_THREADS=1` and `cv2.setNumThreads(1)` per worker (`film` sets both): BLAS threads tripled CPU-s.

## Pitfalls (measured)
- Goldens live in `~/agent-work/motion/golden/<shot>/<engine commit>/`; `pair` refuses an uncommitted engine without
  `--golden`: commit, then pair.
- The paint reads `refio.display(lit)` plus the look's grade, not Blender's PNG preview: judge the input there.
- A stroke coloured from one texel pops in motion: colour from an area (9 taps); read ident as an area (coplanar parts
  z-fight in the ident pass).
- The `flick` metric's sizes are pixels: 1080 reads about 2x the 960 numbers; compare at one size.
- Faces thinner than a stroke leave bare ground: `face_min_px` and a toned canvas ground.
- EEVEE haze: light the air with a narrow spot shaft; a lamp inside its flame mesh is shaded by it.
