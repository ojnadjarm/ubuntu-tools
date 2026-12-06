# Paint a 3D or 4D scene as oil and judge a change on stills (painted-film engine, `film qa`)

Index: paint a scripted 3D/4D scene as oil strokes tied to surfaces from an EEVEE reference (atelier, CLI film) and judge a change on stills with film qa (golden pair, crop, wedge, clay, fml, turntable selftest); the ladder, criteria, stop lines, ledger; stills only (T2019, T2051, T2104) · triggers: painted film, atelier, film qa, golden pair, loupe, wedge, turntable, look key, oil-tight, The Well, fourd, painted 3D, painted 4D, Meier · skill /painted-film · verified 2026-12-01

Ticket: T2104 (plan T2051 F2) · Last verified: 2026-12-01 by the engine suite and `film qa turntable` (32.5 s, 8 views)

## When to use
A painted still of a scripted 3D/4D scene (The Well, fourd), a change to the engine or a look, and how to judge it fast.
Not for 2D painted films from cairo sources (`/oil-paint`), nor for any video: stills only until the owner says the
engine is complete (11-28, 12-01).

## The path we took
- Strokes tied to points of surfaces (4D: lines through bodies), drawn flat on the picture, coloured from a plain EEVEE
  reference (Meier 1996). Stages: `ref` (Blender: lit, depth, normal, ident EXR) -> `paint` (CPU workers, C
  compositor) -> `check` (numbers only). Each stage caches by key; a frame is a pure function of (shot, look, t).
- Bodies, banks and seed places are built once per (shot, look) and kept on disk (E1); per frame only cut, move, cull.
- Ornament and thin things are marks (`atelier/marks.py`, S2): joints, carving, cracks, stains, chains, lamps, flames,
  dust. Lit edges are marks too.
- D1 deleted what nothing judged: the albedo pass, the 13 gates, two encode presets, joint marks, tints, gloss.
- `film qa` (Q1) judges on fixed frames and close-ups; his eye is the last gate.

| Part | Where |
|---|---|
| engine | `~/agents/skills/painted-film/scripts/atelier/` (cli, qa, paint, anchor, marks, ref, refio, scene, four, medium/oil) |
| look | `looks/oil-tight.json` (every key is read by code) |
| fixture | `fixtures/turntable.py` |
| a shot | folder with `shot.json` (`scene`, `fps`, `size`, `work`, `qa.golden`, `qa.loupes`) and its scene module |

## Rules of work
1. **The ladder**: answer on the smallest thing. Unit test on a code-made scene, then `crop` of a loupe, then the golden
   `pair`, then a `wedge` sheet, then `clay`/`fml`; `strip` (motion) only once he lifts the no-video rule; last, one
   still in `~/drop/<T>/` for his eye.
2. **The criterion**: every brief says what he sees and says, judged by whom, on what, pass or fail. A job is
   delivered by its CHECK; a stage is done only by his word. Meter numbers are helpers, never the goal.
3. **Stop lines**: golden pair over 150 s, strip over 180 s, a frame over 2x its budget, a reuse ticket finding under
   half the time reusable: stop and report.
4. **The ledger**: one line per job in `~/agents/po-fourd/state/RUNS.md`: ticket, wall min, render min, criterion, pass
   or fail, his word.

## Exact commands
```bash
E=~/agents/skills/painted-film; PY=~/.local/opt/inkwash/bin/python
cd $E && OPENBLAS_NUM_THREADS=1 $PY -m unittest discover -s tests        # the suite, about 90 s
heavy run --ticket T<n> -- film qa turntable --work ~/agent-work/motion/T<n>/turntable -j 2   # selftest
heavy run --ticket T<n> -- film qa pair SHOT -j 1                        # golden frames + loupes vs last commit
heavy run --ticket T<n> -- film qa pair SHOT --set mark.width=3.5 -j 1   # one key changed
film qa crop SHOT --loupe tower_edge -j 1                                 # one close-up
film qa wedge SHOT --loupe tower_edge --key broken --values 0.3,0.6,0.9 -j 1
film qa clay SHOT; film qa fml SHOT -j 1
film paint SHOT --frames 84 --draft -j 1                                  # a draft still (960x540)
```
Output: `<work>/qa/<check>/` (sheets as .jpg); goldens `~/agent-work/motion/golden/<shot>/<engine commit>/`; job
frames `~/agent-work/motion/<T>/`; delivery `~/drop/<T>/`. Nothing big, no picture, no film content in the repo.

## Pitfalls (measured)
- Memory: a hall-wide paint worker holds about 9 GB; 3 workers were killed by systemd-oomd (T2100). The heavy slice caps
  at MemoryHigh 20 G / MemoryMax 26 G (T2097): hall-wide `-j 1`, at most `-j 2`.
- Workers: `OPENBLAS_NUM_THREADS=1` and `cv2.setNumThreads(1)`; BLAS threads tripled CPU-s (T2034). A forked pool from a
  threaded parent hung the suite; pools are `spawn` (T2096).
- `pair` with an uncommitted engine and no golden exits: commit first, or pass `--golden`.
- One 1080 frame alone was 60 CPU-s; 960x540 frame 84 with 4 loupes 560 CPU-s on hall-wide (T2100). Use crops.
- The `flick` meter's sizes are pixels (1080 reads about 2x 960) and it overstated what he saw 4 times (T2051 §3.2).
- What he calls flicker is thin bright edges shimmering: edges are anchored marks; marks clamp to their corner and to
  sight (T2100).
- The paint reads `refio.display(lit)` + the look's grade, not Blender's PNG preview (T2058).
- Lessons per part: `memory load games`, page `film.md` (engine lessons, measuring flicker, his verdicts).

## Links
- Code: `~/agents/skills/painted-film/` (skill `/painted-film`), CLI `~/agents/bin/film`
- Tests: `tests/` (unittest discover; `test_qa.py` holds the turntable tests)
- Design: `~/agent-work/research/2026-11-27/T2019/` (ARCHITECTURE, RULES), `~/agent-work/research/2026-11-28/T2051/NOTES.md`
  (post-mortem, tickets), `~/agent-work/research/2026-12-01/T2096/NOTES.md` (D1), `.../T2100/NOTES.md` (S2)
