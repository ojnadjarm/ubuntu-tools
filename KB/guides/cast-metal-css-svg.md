# Brass and copper that look real on a web page: SVG filter or WebGL
Words: metal, brass, copper, gold, engraved, lettering, metal text, bevel, svg filter

Not for a 3D object you orbit around: use three.js. One hero ornament: a WebGL2-lit baked height atlas looks more real than the filter at equal idle cost.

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

## Letters
- Best of four ways: the text as a distance field shaded in WebGL2 (closest to the references, smallest, the text stays live DOM). three.js
  `ExtrudeGeometry` only for real depth or parallax; with it `bevelOffset: -bevelSize` keeps the letter's outline.
- The light is fixed (his rule: the material must not depend on the mouse): draw once after `document.fonts.ready` and on width change.
- The distance field of an anti-aliased mask ripples on diagonal chamfers: two separable 3-tap blurs and a 2 px difference step remove it.
- The face mirrors what is behind the viewer: dark there is a black face, a broad warm fill is cream. Keep a dim warm term and a raking key;
  environment panels near white, or copper goes red.
- Hairlines thinner than twice the bevel break: bevel at most 0.06 em with thin serifs, heavy cuts for metal, `raised` below 30 px.

Code: `~/projects/personal/sinners-day-web/mockups/neon-sin/js/lettering.js`; sinners-day-web `mockups/neon-sin/js/metal.js`; `~/agent-work/research/2026-10-12/T332/`
