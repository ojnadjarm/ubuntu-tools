# Draw a ligne claire comic with code (Hergé clean line, flat colour, panels that ink themselves, a narrated comic film)

Index: ligne claire comic made with code (pycairo + numpy): even ink contours, flat colour, Hergé clouds, flat-band skies, panels that ink then colour themselves, narration boxes, balloons, SFX, a galley built plank by plank, a profile figure; 86 s narrated comic film on the Ship of Theseus (T1462) · triggers: ligne claire, clear line, Hergé, Tintin look, Moebius, bande dessinée, comic strip, comic page, motion comic, panel, gutter, caption box, speech balloon, thought balloon, onomatopoeia, flat colour · skill /ligne-claire · verified 2026-11-03
Not for: 3D renders (`/code-hero-render`), ink wash (`/ink-wash`), blueprint cutaways (`/cutaway-style`).

## Pitfalls
- Freestyle/Line Art on 3D reads as a render with a filter, rough.js-style renderers wobble: vector drawing in pycairo is the medium's own form.
- Multiply-blended flat fills fail where shapes overlap: fill OVER, multiply the paper grain once over the finished frame, in page space.
- Clouds: the upper envelope of the circles gives one clean contour; a polygon of overlapping arcs shows every inner arc.
- A closed Catmull-Rom through a rectangle's corners overshoots: build straight edges explicitly.
- Draw the fore water after every floating hull, or underwater planks show.
- Line-art pass: skip non-ink strokes (wood grain read as smudges) and gate dots with `dots_ok()`.
- Close-ups magnify local-unit dots: size them `2.4 / scale`.
- Sparse panels read as clip art; props and a busy harbour made them read as Hergé.
- `mv-review` flags holds over ~2 s as "frozen": a slow push-in (+3 % over 10 s) on every panel clears it. Panning into a dark panel inked on
  bright paper hit 4 flashes/s: a 1.25 s pan, inking on arrival and a 1 s colour flood gave 3 (the limit).
- A PNG-sequence x264 encode drops `-color_trc`/`-color_primaries`: add `-bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1`.

Pointer: `~/.claude/skills/ligne-claire/`
