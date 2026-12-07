# Metal display lettering on the web that reads as real in a still: SDF shading in WebGL2 (also three.js extrude, CSS/SVG, Blender)

Index: metal display letters that read as real in a still: DOM text → SDF → WebGL2 copper/enamel shading under a fixed key light, rendered once (also three.js ExtrudeGeometry per DOM glyph, CSS/SVG, Blender compared) (T335) · triggers: lettering, metal text, copper letters, engraved, enamel, sdf text, msdf, webgl text, three text, TextGeometry, ExtrudeGeometry, title screen, cast letters, game logo · verified 2026-10-20
Not for: frames, bars or icons (`cast-metal-css-svg`), a 3D object the user orbits (plain three.js scene).

## Pitfalls
- Of four techniques (CSS text-shadow + SVG lighting, SDF in WebGL2, three.js `ExtrudeGeometry`, Blender Cycles PNG) the SDF won: closest to
  the references, smallest, text stays live DOM. Use `ExtrudeGeometry` only for real depth or parallax (237 KB gz vs 84–94 KB).
- Light is fixed (owner rule: the material must not depend on the mouse): render once after `document.fonts.ready` and on width change, no
  frame loop. Pointer-relit SVG filters cost 107 % of a core while the pointer moves.
- The EDT of an anti-aliased mask shows stair-step ripples on diagonal chamfers: two separable 3-tap blurs and a 2 px finite-difference step remove them.
- The face reflects what is behind the viewer: dark there = black face, broad warm fill = cream. Keep a dim warm term on `r.z` and the key at a raking angle.
- Copper F0 times an orange env double-tints to red: keep env panels near-white.
- A neon band at `r.y ≈ -0.4` paints a stripe across curved faces; at `r.y ≈ -0.9` it lights only down-facing chamfers.
- Shadow sign: sampling at `q - offset` (y down) puts the shadow down-right for a key at upper-left.
- Hairlines thinner than 2× the bevel break (Bodoni Moda "M"): bevel ≤ 0.06 em with didones; heavy cuts (Playfair Display SC Black, Abril Fatface) for metal.
  Small sizes (< ~30 px) use `raised`: enamel needs strokes ≥ 3× the rim.
- three.js: a 2D `ctx.filter = "drop-shadow(...)"` beats `VSMShadowMap` (dark wedge) and PCF (hard blocks); `bevelOffset: -bevelSize` keeps
  the silhouette equal to the DOM glyph; camera at 1.5× the width (1× shows long side walls).
- Blender: 64 s a heading, and every copy change or language is a re-render.
- Full-page shots with a `position: fixed` WebGL wall show it only in the first viewport: set the viewport to the page height.

Pointer: `~/projects/personal/sinners-day-web/mockups/neon-sin/js/lettering.js`
