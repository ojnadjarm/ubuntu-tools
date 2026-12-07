# AI Avatars world pipeline: build, validate and render a Godot game world from a spec

Index: AI Avatars game worlds (Godot agent-world): spec + game block -> /pixel-scene + /pixel-foliage art -> world.tscn -> MAPSCALE validator -> headless stills + suite, all under heavy + nice 19; interiors and ambient audio slots plan (T714) · triggers: world pipeline, agent-world, ai avatars, game world, world spec, world.tscn, build_world, validate_world, mapscale, magic forest, darkwood, interiors, ranger's cabin, grotto, spire, ambient audio, audio slots, rebuild world, T714 · skill /world-pipeline · verified 2026-11-07
Rebuild, check or extend a world of the AI Avatars game (`godot/agent-world`): skill `/world-pipeline` (`world.sh` verbs run
under `heavy run` + `nice`). Not for one plant (`/pixel-foliage`), one character (`/pixel-avatar`) or a scene outside the
game (`/pixel-scene`).

## Pitfalls
- Gate frame time on p99 ≤ 16.7 ms, not fps min: min 77 fps hid a 60 ms frame.
- `assets/worlds/<id>/world.json` is hand-written and not regenerated: back it up before a rebuild.
- Tests run `res://tests/run_tests.tscn`; `-s tests/run_tests.gd` hangs (it extends Node). Child boots use `-- --offline` so
  McpServer does not fight for port 8975.
- Foliage atlases hit 778 MB at 108 frames per big tree; trimmed to 253.5 MB (budget 256 MB, `tools/render/atlas_bytes.py`).
- Agent paths: Theta* line of sight cuts 3 px into walls; the nav grid has no bridge cells.

Pointer: `~/projects/personal/ai-avatars/godot/agent-world/tools/worldgen/`; plan `~/agent-work/research/2026-10-19/T714/`.
