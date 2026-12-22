---
name: ink-wash
description: Sumi-e ink and watercolour on rice paper, made with code. Use for sumi-e, ink wash, watercolour, rice paper, ensō, brush stroke, ink bloom, hand-painted look, a narrated film in that style.
---

# ink-wash

Engine: `scripts/ink.py`; the docstrings explain the calls. Contact sheet: `scripts/sheet.py`. Python: `~/.local/opt/inkwash/bin/python`,
shared by the eight painted styles. To make it again: `uv venv ~/.local/opt/inkwash && VIRTUAL_ENV=~/.local/opt/inkwash uv pip install
numpy scipy scikit-image opencv-python-headless pycairo pillow`.

## A film

`film-scaffold ink-wash <name> --plan` prints the seven steps, from narration to delivery. Worked film: `~/agent-work/motion/T1461/film/`.
In `film.py`, `Assets()` makes the paper and the bloom maps once, before the workers start; `frame(t)` paints one frame. Before the long
render look at a 1 fps draft: `$PY render.py look/d1 0:2040:24 12 && $PY sheet.py look/d1 look/d1.jpg 9 213`.

## What makes it read as ink and not as a filter

1. **Everything is a bloom.** A fog is 6 overlapping big blooms, not noise; a watercolour wash is ~80 small blooms of indigo and
   ochre on a jittered grid (pigment by the sign of a Gaussian field). Their overlapping tide lines are what reads as painted.
2. **Water backruns:** inside a second arrival map, scale the existing ink by `1 - 0.78 + 0.7 u^3` and add a rim: pale cauliflowers.
3. **Expansion = stretch + dilute:** `cv2.warpAffine` the ink about the centre and multiply by `1 - k`; ink stays on fixed paper.
4. **Sprites for things that move** (galaxies, dots): render a patch once it stops changing (`_static` cache), place it with a
   sub-pixel `warpAffine`, and multiply every patch by a round window (no squares).
5. **Brush:** 40-64 bristles with jittered even offsets (clumps read as parallel lines), width per bristle ≈ 3.6 × width / n,
   load `L0 - D u^1.5` with per-bristle sines (dry streaks), press blob at the start, `lift` taper. Ensō: 78 px, 64 bristles, dry 1.05.
6. **Pigments:** sumi `k = (2.45, 2.6, 2.8)` (warm black), indigo granulates hard (`1 + 0.9 (0.5 - tooth)`), vermilion for one accent.

## What went wrong before

- Arrival units are cost x px: ≈ 1.3 per px for small blooms, 1.15 for frame-size ones (median over rings). Scale a resized
  arrival map by the resize factor (multiply, not divide): the T1461 draft showed square sprites from that bug.
- A bloom's halo runs to the patch edge: window every sprite or keep `R` under ~0.75 of the patch's edge arrival.
- Polar noise (`atan2` -> remap) leaves a seam at ±π: build radial streaks from a sum of `sin(k θ + φ)`, periodic by construction.
- Summed fog blooms go black fast: c0 0.09-0.15 per big bloom over a 0.3 base reads as a dark wash with structure.
- A single noise-thresholded wash reads as camouflage; the bloom-grid wash reads as watercolour.
- Speed: 1920x1350 open gate, 12 fork workers: 0.21 s/frame wall (whole 85 s film, 2040 frames, 420 s under `heavy`).
  Assets (2 full-frame + ~100 local arrival maps) take 16 s once in the parent. Workers must see frames in increasing time
  (Pool.imap chunks), because the static caches assume time only moves forward.
- `mv-encode --finish film` adds red halation to highlights > 0.8: on paper that is the whole frame. Use `--finish clean`.
- Captions: dark text on paper; the light style only while the fog is dark (end it at the clearing, not after). Unspoken words
  at alpha `&H60`: `&H8C` read as missing on paper. mv-review calls painted holds over 2 s `frozen`; intended holds pass.
