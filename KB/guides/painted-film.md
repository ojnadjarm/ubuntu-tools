# Paint a 3D or 4D scene as oil and judge a change on stills (painted-film engine, `film qa`)

Index: paint a scripted 3D/4D scene as oil strokes tied to surfaces from an EEVEE reference (atelier, CLI film) and judge a change on stills with film qa (golden pair, crop, wedge, clay, fml, turntable selftest); the ladder, criteria, stop lines, ledger; stills only (T2019, T2051, T2104) · triggers: painted film, atelier, film qa, golden pair, loupe, wedge, turntable, look key, oil-tight, The Well, fourd, painted 3D, painted 4D, Meier · skill /painted-film · verified 2026-12-01

Not for 2D painted films from cairo sources (`/oil-paint`), nor any video: stills only until the owner says the engine is complete (11-28, 12-01).

## Rules of work
1. The ladder: answer on the smallest thing: unit test, `crop` of a loupe, golden `pair`, `wedge`, `clay`/`fml`; last, one still in `~/drop/<T>/` for his eye.
2. The criterion: every brief says what he sees, judged by whom, on what, pass or fail. A stage is done only by his word; meter numbers are helpers.
3. Stop lines: golden pair over 150 s, a frame over 2x its budget, a reuse ticket finding under half reusable: stop and report.
4. The ledger: one line per job in `~/agents/po-fourd/state/RUNS.md`: ticket, wall min, render min, criterion, pass or fail, his word.
5. Nothing big, no picture, no film content in the repo: goldens `~/agent-work/motion/golden/`, jobs `~/agent-work/motion/<T>/`.

## Pitfalls
- A hall-wide paint worker holds about 9 GB; 3 workers were killed by systemd-oomd: hall-wide `-j 1`, at most `-j 2`, under `heavy`.
- Workers need `OPENBLAS_NUM_THREADS=1` and `cv2.setNumThreads(1)`: BLAS threads tripled CPU-s.
- `pair` with an uncommitted engine and no golden exits: commit first, or pass `--golden`.
- One 1080 frame alone was 60 CPU-s, frame 84 with 4 loupes 560 CPU-s: use crops.
- The `flick` meter overstated what he saw 4 times; what he calls flicker is thin bright edges shimmering.
- Lessons per part: `memory load games`, page `film.md`.

Pointer: `skills/painted-film/` (CLI `bin/film`)
