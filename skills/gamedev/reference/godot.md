# Godot recipes

```bash
S=~/.claude/skills/gamedev/scripts
$S/godot-smoke.sh [--seconds 10] P                       # export + offscreen run; P needs a "Linux" preset
$S/godot-smoke.sh --renderdoc ~/agent-work/gamedev/rdc P # Vulkan .rdc capture
renderdoccmd thumb -o x.png file.rdc                     # look at a capture
godot --headless --path P --import                       # a fresh project: import first
godot --headless --path P --script res://test.gd         # no rendering (or --quit-after N)
godot --path P --display-driver wayland --gpu-validation # Vulkan validation, under weston
```

- A project needs a way to quit, or a headless run never ends: copy the fixture `main.gd` (quits after `SMOKE_SECONDS`, prints FPS).
- Anything that must exit (CI, captures): `--display-driver x11` on weston's Xwayland. Godot 4.7.2's Wayland driver hangs at
  exit in up to half the runs (T2123, not fixed upstream). X11 costs 11-14 % fps.

## Assets and shaders
```bash
$S/asset-pipeline.sh --blend a.blend --lods "1 0.25" OUT  # or --glb x.glb; --budget b.json {"lod0": {"tris": N, "texture_px": N, "bytes": N}}
$S/asset-pipeline.sh --validate a.glb b.ktx2              # glTF-Validator + ktx validate
$S/shader-check.sh *.vert *.frag                          # GLSL only; a .gdshader is checked by a godot-smoke.sh run
$S/cc0-fetch.sh polyhaven|ambientcg|kenney ID OUT         # also writes OUT/LICENSES.csv
```
- gltfpack: `~/opt/gamedev/gltfpack-1.3/gltfpack` (apt 0.22 has no `-tc`), always with `-noq`: Godot 4.7 aborts the import on
  `KHR_mesh_quantization`. Godot makes its own mesh LODs on import.
- KTX2 normal maps go UASTC: ETC1S bends them 10 degrees, UASTC 3.6.

## game-ci: before a release
`cp -r ~/.claude/skills/gamedev/templates/godot-slice P && P/assets.sh` starts a project that passes it. What it expects:
Linux and Windows presets with `include_filter=""` (else the import logs an ERROR), and a main scene that quits after
`SMOKE_SECONDS` and prints `SMOKE done`. Its Wine run tests logic and export, not the Windows GPU path.
