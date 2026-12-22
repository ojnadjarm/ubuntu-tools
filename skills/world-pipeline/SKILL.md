---
name: world-pipeline
description: Build, validate, render and test an AI Avatars game world in Godot. Use for agent-world, Magic Forest, Darkwood, rebuild a world, MAPSCALE, world spec, world.tscn, interiors, ambient audio slots.
---

# world-pipeline: one AI Avatars world, from its spec to checked stills

```bash
W=~/.claude/skills/world-pipeline/scripts/world.sh     # --help lists the verbs; AIW_P=<path> for another project copy
$W --dry all <id> ~/drop/T<n>/                         # what it would do; then without --dry
```

- Change the generator, never the output: `tools/worldgen/worlds/<id>.py` (spec), `<id>_extras.py` (hooks), `world_foliage.py`. `assets/` is
  rebuilt.
- **Except `assets/worlds/<id>/world.json`, written by hand:** copy it before a clean build, or it is lost.
- The art skills (pixel-scene, pixel-foliage, pixel-avatar) are read-only for a world ticket. Art by code, never an image model.
- He judges the stills in `~/drop/T<n>/`; his bar is the T704 title.
- Tests run `res://tests/run_tests.tscn`; `-s tests/run_tests.gd` hangs. Child boots need `-- --offline`, or they fight for port 8975.
- Big trees at 108 frames made 778 MB of atlases: `tools/render/atlas_bytes.py` shows the size.
- Agent paths cut 3 px into walls (Theta* line of sight), and the nav grid has no bridge cells.

Repo rules: `~/projects/personal/ai-avatars/CLAUDE.md`. Interiors and sound plan: `~/agent-work/research/2026-10-19/T714/INTERIORS-PLAN.md`.
