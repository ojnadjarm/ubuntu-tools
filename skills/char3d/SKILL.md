---
name: char3d
description: Game-ready 3D characters in Blender, by code. Use for 3D character, DarkSaddler 3D, rig a character, turntable, bake textures, LOD, lip sync 3D, foot sliding. Not sprites (/pixel-avatar).
---

# char3d

The bar is his: Diablo IV, Baldur's Gate 3, Elden Ring. Adult anatomy, real materials, nothing that looks like a toy.

```bash
C=~/.claude/skills/char3d/scripts/char3d
$C build SPEC && $C render SPEC --draft --shots closeup --max-frames 12 && $C qa SPEC
gltf_validator -o DIR/<id>.glb
```

- A character is a spec, not code: copy `specs/darksaddler.json`; every knob is in `specs/schema.json`.
- A full build and render takes about two hours of his laptop. Work in `--draft` on one shot, and look at it.
- `qa.json` names what failed. Rebuild only the stage that owns it (`scripts/c3d/stages/`); the state is in `build.json`. Each stage has
  its own test, `tests/<stage>.test.sh`.
- Assets: CC0 or CC-BY only, with a row in `CREDITS.md`.

Before you touch a stage, read its part of `reference/pitfalls.md`. Design: `~/agent-work/research/2026-10-20/T1032/ARCH.md`.
