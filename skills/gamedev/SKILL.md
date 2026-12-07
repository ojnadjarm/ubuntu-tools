---
name: gamedev
description: Godot 4.7.2 and C++ SDL3/Vulkan games headless here (new-cpp-game, cpp-ci, game-ci). Use for "game", "Godot", "C++ game", "Vulkan", "export a game", "FPS", "RenderDoc", "Tracy", "GUT", "asset pipeline", "CC0 assets". Not for Blender or browser games (explainer-engine).
---

Triggers: 3D scene, frame capture, profile a frame, Vulkan validation, AAA tools, Unreal, LOD, KTX2, perf gate, fps regression, Godot tests, shader validation, SPIR-V, Poly Haven, ambientCG, Kenney, SDL3, Vulkan template, vcpkg, Godot .NET, offscreen GPU run, Intel Iris Xe, Mesa ANV, gltfpack, assimp, Krita, GIMP, Inkscape, Blender to glTF, GLSL, JUnit, licence log, Windows export, gameplay capture, Wine smoke, vertical-slice template, CMake, clang, mold, ccache, weston.

# gamedev: Godot headless loop, captures and profiles

Stack and why: `~/agent-work/research/2026-10-19/T440/STACK.md`. Guide: `guide gamedev-toolchain`.

## Workflow
```bash
S=~/.claude/skills/gamedev/scripts
$S/godot-smoke.sh [--seconds 10] [P]               # export + offscreen run on Iris Xe under headless weston, SMOKE fps lines
game-ci [--out DIR] [--no-wine] P                  # Godot: import, GUT, shaders, perf gate, Linux + Windows export, capture mp4, Wine smoke
$S/new-cpp-game --build ~/src/mygame               # C++ SDL3 + Vulkan template (CMake + vcpkg, clang + mold + ccache)
$S/cpp-ci ~/src/mygame [--stages "configure build golden"]   # C++: build, sanitize, run, perf, profile, tidy, golden (+ opt-in package)
$S/cpp-vk-run.sh --frames 120 build/dev/game       # one validated run, DONE line with avg_fps
```
1. Engine: Godot 4.7.2 (`godot`, `godot-mono`) or the native C++ template. Unreal is not installed (say so); Bevy per project if asked.
2. Real GPU under headless weston, never Xvfb; judge FPS on t >= 2 s (pitfalls.md).
3. No sound, never the TV: Godot `--audio-driver Dummy`, C++ `--frames`/`--replay` (+ `--audio-out F.wav`).
4. At the drop delete `build/`, `vcpkg_installed/` and `/tmp/godot-smoke.*` copies.

## Scripts
Each answers `--help`: `godot-smoke.sh`, `godot-perfgate.sh`, `godot-test.sh`, `game-ci`, `asset-pipeline.sh`, `shader-check.sh`, `shader-stats`, `cc0-fetch.sh`, `new-cpp-game`, `cpp-ci`, `cpp-tidy`, `cpp-vk-run.sh`, `cpp-report`; `rd-trigger.c` is the LD_PRELOAD RenderDoc frame trigger.

## Reference (read the one you need)
- `reference/godot.md`: engine choice, Godot recipes, asset pipeline, game-ci project contract.
- `reference/cpp-vulkan.md`: Tracy, the C++ template's modules and flags.
- `reference/pitfalls.md`: measured pitfalls.
