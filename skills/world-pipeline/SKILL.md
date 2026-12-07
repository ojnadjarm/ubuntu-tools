---
name: world-pipeline
description: Build, validate, render and test an AI Avatars game world (Godot agent-world, T714) - world spec tools/worldgen/worlds/<id>.json -> /pixel-scene + /pixel-foliage art -> world.tscn -> MAPSCALE validator -> headless stills -> test suite, every run in the heavy idle CPU slice with nice 19. Use for "world pipeline", "agent-world world", "Magic Forest", "Darkwood", "rebuild a world", "MAPSCALE", "world spec", "world.tscn", "interiors", "ambient audio slots", "T714". Not for one plant (/pixel-foliage), one character (/pixel-avatar) or a standalone map scene outside the game (/pixel-scene).
---

# world-pipeline: one AI Avatars world from spec to checked stills

Guide: `guide world pipeline` (pitfalls with numbers). Repo rules: `~/projects/personal/ai-avatars/CLAUDE.md`. Interiors + audio plan: `~/agent-work/research/2026-10-19/T714/INTERIORS-PLAN.md`.

`~/.claude/skills/world-pipeline/scripts/world.sh --help` lists the verbs; `AIW_P` overrides the project path. Run `--dry all <id> ~/drop/T<n>/` first; in `still`, K = screen px per art px; `tests` is the full suite: once per ticket, not per change. `tests/selftest.sh`: dry-run selftest, no Godot.

## Rules
1. Gate the art skills first: `~/.claude/skills/{pixel-scene,pixel-foliage,pixel-avatar}/tests/selftest.sh`. The skills are read-only for world tickets.
2. Change the generator, never the output: `tools/worldgen/worlds/<id>.py` (spec), `<id>_extras.py` (hooks), `world_foliage.py`; `assets/` is gitignored and rebuilt.
3. `assets/worlds/<id>/world.json` is hand-written prose: back it up before a clean build.
4. Art by code, never image-gen or old AI art pixels.
5. Owner looks at stills in `~/drop/T<n>/` (`/drop-link`); bar = the T704 title.
