# Make an Impressionist oil painting with code (visible brushstrokes, impasto, a grey-to-colour reveal, a narrated oil-paint film)

Index: Impressionist oil paint made with code (numpy + OpenCV + pycairo + a small C compositor): bristle strokes with paint load, heap, ridges, grooves and dry-brush tails, seeded on cairo sources in each plane's own pixels (no swimming), coarse to fine, structure-tensor angles, broken colour with violet shadows, grey (lead white + ivory black) or colour per stroke, raking light on impasto over linen, boil on twos, two-plane doorway camera; 77 s narrated film on Mary's room (T1468) · triggers: oil paint, Impressionist, Monet, Hammershøi, Van Gogh, brushstrokes, impasto, painterly, broken colour, Loving Vincent, painted animation, grey to colour, colour reveal · skill /oil-paint · verified 2026-11-03

Not for watercolour or sumi-e (`/ink-wash`), charcoal (`/charcoal`), engraving (`/copperplate`), stained glass (`/stained-glass`) or real 3D (`/code-hero-render`). Filters (Kuwahara, `xphoto.oilPainting`) read as "photo with a filter".

## Pitfalls
- Heights in master px gave cliffs at every stroke edge ("cobblestones"): height in half-width units x 0.14, blurred W/18, `level` 0.8.
- Round caps read as toothpaste worms; random RGB jitter as rainbow confetti; `broken()` tints on grey work as white dust: `tints=0` for grey layers.
- A figure dissolved stroke by stroke looked like confetti; a uniform 0.5 s opacity fade reads as a ghost. Figures appear off screen.
- A doorway view needs far more back plane than it suggests (gaps up to 218 px): a reflected apron layer, own rng, took it to 0 (`gapcheck.py`).
- The back plane peeks through wall-stroke gaps: cull its strokes to the doorway's projected rectangle (+ half a stroke) while the wall is drawn.
- White flood + impasto = bubble wrap: relief x 0.9 x (1 - 0.75 flood).
- Depth eased in 1/(z - D) whips through a doorway in 0.75 s: add a key at the doorway so each plane gets its own ease.
- About 0.5 s a frame at 1920x1350; 1848 frames under `heavy` x12 took 495 s and 8.3 GB of PNGs: delete them after the encode.

Pointer: `~/.claude/skills/oil-paint/scripts/{oilpaint.py,oilc.c}`; film `~/agent-work/motion/T1468/film/`
