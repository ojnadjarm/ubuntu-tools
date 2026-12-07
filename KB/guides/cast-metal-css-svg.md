# Cast metal (brass, copper) on web text, frames, keys and bars with one SVG lighting filter

Index: cast brass/copper look on web text, frames, keys and bars: one SVG lighting filter family (bevel from alpha, grain, pointer-aimed distant light, patina, wall shadow), CSS `filter: url()` + background-clip text, throttled relight, potrace logo tracing (T332); copper tuning and a WebGL2-lit baked height atlas for one hero ornament (T334) · triggers: metal, brass, copper, webgl metal, normal map, height map, bake, gold text, cast, bevel, emboss, specular, frame, ornament, bezel, patina, metallic lettering, svg filter, lighting filter, potrace, logo trace · verified 2026-10-20

Not for a 3D object you orbit around: use three.js. One hero ornament: a WebGL2-lit baked height atlas looks more real than the filter at equal idle cost.

## Pitfalls
- Hairlines (Bodoni at high opsz) vanish under a strong patina (k 1.6) and bevel depth 4: use k 1, depth ≤ 2.6, the smaller filter below 700 px.
- `text-shadow` on `background-clip: text` paints over the metal face: put glows on a `::before` with `content: attr(data-t)` behind the filtered span.
- `border-image` ignores `border-radius`: square frames only.
- Each relight re-runs every filter on screen (~15 ms on Iris Xe): quantise (6°, 4°), throttle to 80 ms, and never transition
  properties that read the light vars (style recalc 1.1 s in a 4 s sweep); register `--lift`/`--soft` with `@property` instead.
- Copper turns flat salmon with brass's diffuse: low diffuse (×1.1 + 0.04), strong specular; measure bright-pixel hue (target 23, sat 0.46).
- Terms that pay off: streaked specular (× thresholded brushed noise), fingerprint smudges, a grazing edge-band specular (Fresnel rim),
  two coloured speculars following the light, verdigris only where a wide blur says the groove is enclosed, the fill gradient rotated with the pointer.
- Atlas bake: SVG paths in headless Chrome, blur 7 px for height, 22 px for shadow; redraw only on pointer, scroll, resize.
- A WebGL canvas whose shadow pad pokes past the viewport adds horizontal scroll even with `overflow-x: clip`.

Pointer: sinners-day-web `mockups/neon-sin/js/metal.js`; `~/agent-work/research/2026-10-12/T332/`
