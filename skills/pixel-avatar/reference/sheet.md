# The sheet Godot reads

- `<name>.png` albedo RGBA, cell 96x96, pivot (48, 88) = ground point; columns = frames, rows = `anim_dir` in `ANIMS` order x (down, left, right, up).
- `<name>_n.png` OpenGL (y-up) normal map, same grid -> CanvasTexture normal; `<name>_e.png` emissive mask (L); `<name>_g.png` albedo where emissive (additive glow pass).
- `<name>_portrait.png` + `_portrait_n.png`: 4 x 96 strip (talk, blink, open mouth, signature) rendered at 8 deg pitch, x2 supersampled.
- `layout.json`: `{name: {cell, pivot, anims: {anim_dir: {row, frames, step_px?, glow?: {frame: [x, y, strength]}}}}}`.
- Godot canvas shader: `TEXTURE` read in a helper function does not compile and a `sampler2D` argument logs `custom_samplers.has(...)`: inline
  the read with `#define`.
