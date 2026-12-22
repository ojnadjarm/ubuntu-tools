---
name: gamedev
description: Godot 4 and native C++ (SDL3, Vulkan) games, run here without a screen. Use for Godot, GUT tests, a game build or export, a C++ game, shaders, fps, RenderDoc, Tracy, CC0 assets. Not browser games (/explainer-engine).
---

# gamedev

Godot 4.7.2 (`godot`, `godot-mono`) or our C++ template. Bevy only if a project asks. Unreal is not installed: 60-225 GB and
it needs his Epic login. Why this stack: `~/agent-work/research/2026-10-19/T440/STACK.md`.

```bash
S=~/.claude/skills/gamedev/scripts                 # each script answers --help
$S/godot-test.sh <project>                         # the GUT tests that name a file you changed in git
$S/godot-test.sh --dir res://test/<part> <project> # one part
$S/godot-smoke.sh <project>                        # export and run on the real GPU, prints fps
$S/new-cpp-game --build ~/src/<name>               # new C++ project
$S/cpp-ci --stages "configure build run" <project> # only the stages your change needs
game-ci <project>                                  # everything, for a release
```

- Run on the real GPU under headless weston. Xvfb falls back to software without saying so: 8 fps instead of 187.
- The first two seconds are shader compile; do not judge fps on them. He set no fps target: smooth to the eye is the bar.
- The speakers and the TV are his: no sound (`--audio-driver Dummy`), nothing on the TV.
- When you hand over, delete `build/`, `vcpkg_installed/` and `/tmp/godot-smoke.*`: they reach gigabytes.

More: `reference/godot.md` (export, assets, what game-ci expects), `reference/cpp-vulkan.md` (the template, its flags, Tracy),
`reference/pitfalls.md` (silent failures on this machine).
