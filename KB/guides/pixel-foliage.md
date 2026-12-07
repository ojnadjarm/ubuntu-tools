# Pixel-art foliage: trees, shrubs, ferns, grass, glowing flora (day + night, Godot wind atlases)

Index: AAA pixel foliage sprites the T715 way: 12 seeded presets (oak, willow, conifer, blossom, bush, holly, hydrangea, fern, tuft, tallgrass, meadow, glowflora) as rigs of rigid pieces (clusters of big readable 7-9 px leaves, edge leaves that flip, blade/frond/strand chains, falling leaves) moved by travelling gusts in whole-pixel steps with rest holds, baked to day/night/normal/emissive atlases + json + Godot .tscn (no displacement shader, 0 warped px checked); T710/T713 sway-map code kept in legacy/ for pixel-scene (T710, T713, T715) · triggers: foliage, tree, tree sprite, pixel tree, bush, shrub, fern, grass, tuft, flora, canopy, sway, wind, leaves, falling leaves, blossom, willow, conifer, pine, glowing mushrooms, vegetation, leaf detail, natural wind, gust, foliage animation, hot air, heat haze, shimmer, T707, T710, T713, T715 · skill /pixel-foliage · verified 2026-10-20

Not for characters (`/pixel-avatar`) or whole maps and tiles (`/pixel-scene`). `legacy/` (T713 sway maps) stays only for pixel-scene's `foliage_bridge` until it switches to `plants`.

## Pitfalls
- "Hot air": the owner rejected any per-pixel UV displacement or warp shader (T710/T713): move whole pieces by whole pixels; `checks.shape_identity` must print 0 warped px.
- 3-5 px leaf glyphs (~400 per oak) read as texture at x3: 7-9 px leaves with a lit half, a shaded half and a dark lower/right edge, ~200 per oak, painted bottom-up.
- warp_share and rigid_share did not separate old from new; the flip-back share does (0.218 vs 0.023).
- Motion too small reads as still: turbulence in gusts, front 120 px/s, hysteresis 0.6 give 0-1-2-3-2-1-0 swings; shrubs need amp 1.0, limb 0.8.
- A night rim on every internal edge looks like neon: only the closed silhouette, top 55 %, 60 % strength, never trunks.
- Shape inside a 5 px glyph reads as dither: keep it solid, put the shape in the outline.
- Under CanvasModulate a night albedo goes double dark: use the day albedo and let the lights grade it.
- Godot shaders: `TAU` is built in (redefinition error); a parameter named like a uniform fails to compile.
- Tilt-shift `post.gdshader` blurs the top 14 %: keep crowns lower or `dof = 0`.
- Godot movie/still runs fail on relative paths ("Can't save PNG"): pass `$PWD/out/...`.

Pointer: `~/.claude/skills/pixel-foliage/`; design `~/agent-work/research/2026-10-20/T715/`
