---
name: world-pipeline
description: Build, validate, render and test an AI Avatars game world (Godot agent-world, T714) - world spec tools/worldgen/worlds/<id>.json -> /pixel-scene + /pixel-foliage art -> world.tscn -> MAPSCALE validator -> headless stills -> test suite, every run in the heavy idle CPU slice with nice 19. Use for "world pipeline", "agent-world world", "Magic Forest", "Darkwood", "rebuild a world", "MAPSCALE", "world spec", "world.tscn", "interiors", "ambient audio slots", "T714". Not for one plant (/pixel-foliage), one character (/pixel-avatar) or a standalone map scene outside the game (/pixel-scene).
---

# world-pipeline: one AI Avatars world from spec to checked stills

Origin: T714 (rounds 1-3). Guide: `guide world pipeline` (pitfalls with numbers). Repo rules: `~/projects/personal/ai-avatars/CLAUDE.md`. Interiors + audio plan: `~/agent-work/research/2026-10-19/T714/INTERIORS-PLAN.md`.

## Workflow
```bash
W=~/.claude/skills/world-pipeline/scripts/world.sh     # AIW_P overrides the project path
$W --dry all magic_forest ~/drop/T<n>/                 # print the plan first
$W --ticket T<n> build darkwood                        # build_world.py spec -> assets/worlds/darkwood
$W --ticket T<n> validate darkwood                     # MAPSCALE pass|fail
$W --ticket T<n> still darkwood 2230,870 2 ~/drop/T<n>/pool.png   # k = screen px per art px
$W --ticket T<n> tests                                 # full suite: once per ticket, not per change
bash ~/.claude/skills/world-pipeline/tests/selftest.sh # dry-run selftest, no Godot
```
Each verb runs `heavy run --ticket T<n> -- nice -n 19 <cmd>` from the project dir (plain `nice -n 19` when heavy is missing, said on stderr).

## Rules
1. Gate the art skills first: `~/.claude/skills/{pixel-scene,pixel-foliage,pixel-avatar}/tests/selftest.sh`. The skills are read-only for world tickets.
2. Change the generator, never the output: `tools/worldgen/worlds/<id>.py` (spec), `<id>_extras.py` (hooks), `world_foliage.py`; `assets/` is gitignored and rebuilt.
3. `assets/worlds/<id>/world.json` is hand-written prose: back it up before a clean build.
4. Headless only, `--audio-driver Dummy`; art by code, never image-gen or old AI art pixels.
5. Owner looks at stills in `~/drop/T<n>/` (`/drop-link`); bar = the T704 title.
