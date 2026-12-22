# Silent failures on this machine

- Xvfb has no DRI3: Vulkan falls back to llvmpipe, 8 fps against 187 on the Iris Xe. Use `weston --backend=headless --renderer=gl`.
- RenderDoc 1.46 cannot capture on Wayland, and Godot drops to OpenGL3 without a word: capture under `weston --xwayland` with
  `--display-driver x11` (`cpp-vk-run.sh --x11`). It shows lavapipe as Vulkan 1.2, so a 1.3 game captures only on the Iris Xe.
  To capture frame N use `scripts/rd-trigger.c` (LD_PRELOAD); `renderdoccmd` has no flag for it.
- `qrenderdoc --python` hangs without a screen: use `renderdoccmd`.
- `godot-mono --import` can crash once on a fresh C# project; run it again.
- Godot's stdout is block-buffered on a pipe, so a hung run leaves an empty log: run it under `stdbuf -oL`.
- `GAME_MODEL` is relative to the current folder: from elsewhere the game draws a cube instead and a replay may still "win".
  Look for `MESH source=` in the log.
- VMA's 32 MiB blocks lift the template's VRAM from 22 to 86 MB: not a leak.
- A temporary `XDG_CACHE_HOME` rebuilds vcpkg from source (2,280 CPU s): keep the real archives readable with
  `VCPKG_BINARY_SOURCES=clear;files,<archives>,read`.
- `--min-psnr` overrides every KTX2 class (ETC1S colour fails 35 dB): set `--min-psnr-color` instead.
