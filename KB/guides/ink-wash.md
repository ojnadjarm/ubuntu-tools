# Paint sumi-e ink and watercolour on rice paper with code (ink blooms, washes, brush strokes, a narrated ink film)

Index: sumi-e ink and watercolour on rice paper made with code: fibre paper, geodesic ink blooms with tide lines and feathered halos, water backruns, bloom-grid watercolour washes, bristle brushes with flying white, Beer-Lambert pigments; 85 s narrated ink film of the Big Bang (T1461) · triggers: sumi-e, ink wash, ink painting, watercolor, watercolour, rice paper, xuan paper, enso, brush stroke, dry brush, flying white, ink bloom, ink drop, bleeding pigment, backrun, wet-in-wet, granulation, hand-painted, ink-wash animation · skill /ink-wash · verified 2026-11-02

Not for 3D renders (`/code-hero-render`), blueprint cutaways (`/cutaway-style`) or pixel art (`/pixel-avatar`).
Engine: skill `/ink-wash` (`scripts/ink.py`, python `~/.local/opt/inkwash/bin/python`); reference film
`~/agent-work/motion/T1461/film/` (render.py, sheet.py, encode.sh, deliver.sh).

## Pitfalls (measured)
- Kokoro mark syntax is `{name}word`: `{point}.` dropped the word from all 10 clips. A one-word sentence
  (`{stars}Stars.`) has no timed word and stops the renderer.
- Single noise fields look digital (fbm fog read as smoke, a thresholded wash as camouflage); overlapping blooms
  (6 for fog, 80 for a wash) read as painted through their tide lines.
- Summed fog blooms at c0 0.28-0.42 turned the page black; 0.09-0.15 each over a 0.3 base keeps structure.
- Resized arrival maps must be multiplied by the resize factor; dividing made sprites fill their square patch.
- Polar-remapped noise seams at ±π; a sum of `sin(k θ + φ)` is periodic.
- Bristles in a few clumps read as 3 parallel lines; even offsets with 1 % jitter read as one stroke.
- `mv-encode --finish film` halation tints a bright paper frame: use `--finish clean`.
- Captions: dark text on paper; light text only while the fog is dark (T1461's light window ran 2 s past the clearing
  and the caption vanished). Unspoken words at alpha `&H60` (`&H8C` read as missing).
- mv-review flags a painted hold over 2 s as `frozen`: intended, not a stall.
- Speed: 0.21 s/frame at 1920x1350 with 12 workers; run full renders under `heavy run`.
