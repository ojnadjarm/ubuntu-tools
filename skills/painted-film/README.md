# painted-film: a 3D scene painted as oil strokes (engine of the `film` command)

Paused: he dropped the film on 2026-12-01 and wanted stills only before that. No skill points here any more; the code stays.
Scene -> reference (Blender EEVEE) -> paint (strokes on the CPU) -> check. `film -h` has the commands, `film qa` compares two stills.
Scenes and looks live with the film, `~/projects/personal/fourd/film/`.

- Try a change on the smallest thing: a unit test, `film qa crop` of one close-up, then `film qa pair`.
- A hall-wide paint worker holds about 9 GB: `-j 1`, under `heavy run`. Set `OPENBLAS_NUM_THREADS=1`.
- `pair` needs a committed engine or `--golden`.
- What he called flicker is thin bright edges shimmering; the `flick` number overstated it.
- A stroke coloured from one texel pops in motion: colour it from an area. Ornament and thin things are marks (`atelier/marks.py`).
- The paint reads `refio.display(lit)` plus the look's grade, not Blender's PNG preview.
- Selftest: `~/.local/opt/inkwash/bin/python -m unittest discover -s tests` (90 s).
