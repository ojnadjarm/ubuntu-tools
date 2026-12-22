# gamedev reference: Godot (engine choice, recipes, asset pipeline, game-ci)

## Engine choice
- **Godot 4.7.2** for everything here: `godot` (GDScript) and `godot-mono` (C#, dotnet 10), pinned in `~/opt/gamedev/`.
- **Unreal Engine 5: not installed** (needs the owner's Epic-linked GitHub; 60-225 GB; Iris Xe runs the editor only at Low). Say so instead of trying.
- Bevy (Rust) per project with `cargo add bevy` if asked; O3DE not installed.

## Recipes
```bash
S=~/.claude/skills/gamedev/scripts
$S/godot-smoke.sh [--seconds 10] [P]                 # export + offscreen run (needs a "Linux" preset); no P = fixture copy in /tmp/godot-smoke.XXXX (71 MB): delete it
$S/godot-smoke.sh --renderdoc ~/agent-work/gamedev/rdc   # Vulkan .rdc capture
godot --headless --path P --import                   # fresh project: import first
godot --headless --path P --script res://test.gd     # no rendering (or --quit-after N)
godot --path P --display-driver wayland --gpu-validation # validation, under weston
renderdoccmd thumb -o x.png file.rdc                 # inspect a capture; qrenderdoc GUI only for the owner
```
- A project needs a quit path: copy the fixture `main.gd` (quits after `SMOKE_SECONDS`, prints FPS).
- Anything that must exit (CI, captures): `--display-driver x11` on weston's Xwayland; Godot 4.7.2's Wayland driver hangs at exit in up to half the runs (T2123, unfixed upstream). X11 costs 11-14 % fps.
- C#: `dotnet build` in the project, then `godot-mono --headless --path P`.

## Assets, tests, shaders
```bash
$S/asset-pipeline.sh --blend a.blend --lods "1 0.25" OUT   # or --glb x.glb; --budget b.json {"lod0": {"tris": N, "texture_px": N, "bytes": N}}
$S/asset-pipeline.sh --validate a.glb b.ktx2              # glTF-Validator + ktx validate
$S/godot-perfgate.sh --csv perf.csv [P]                   # fps gate; 1st call sets the baseline; one CSV per project + machine
$S/godot-test.sh [--all] [--junit out.xml] [P]            # GUT headless, the tests of the files changed in git; --all for the night
$S/shader-check.sh *.vert *.frag                          # GLSL only
$S/cc0-fetch.sh polyhaven|ambientcg|kenney ID OUT         # + OUT/LICENSES.csv
```
- gltfpack: `~/opt/gamedev/gltfpack-1.3/gltfpack` (apt 0.22 has no `-tc`); always `-noq` (Godot 4.7 refuses `KHR_mesh_quantization`). Godot builds its own mesh LODs on import; gltfpack LODs are for HLOD / other engines.
- GUT by hand: `-s addons/gut/gut_cmdln.gd -gdir=res://test -gexit -gjunit_xml_file=F`, after `--import` so `class_name` resolves.
- Shader hot reload at runtime: `ResourceLoader.load(p, "", ResourceLoader.CACHE_MODE_IGNORE)` and reassign. Check `.gdshader` with a `godot-smoke.sh` run.

## game-ci (one-command CI + vertical slice)
```bash
cp -r ~/.claude/skills/gamedev/templates/godot-slice P && P/assets.sh   # CC0 floor/crate/HDRI/sounds
game-ci P                                                              # stages and flags: game-ci --help
```
- Project contract: Linux + Windows presets with `include_filter=""` (else import logs an ERROR); the main scene quits after `SMOKE_SECONDS` printing `SMOKE done` (copy `templates/godot-slice/scripts/main.gd`).
