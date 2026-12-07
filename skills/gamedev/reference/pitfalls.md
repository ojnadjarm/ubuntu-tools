# gamedev reference: measured pitfalls

`tests/gamedev-docs.test.sh` keeps the names real.

- Xvfb has no DRI3: Vulkan falls back to llvmpipe, 8 vs 187 fps on Iris Xe; use `weston --backend=headless --renderer=gl`. (T440)
- RenderDoc 1.46 has no Wayland WSI: Godot silently drops to OpenGL3; capture under `weston --xwayland` + `--display-driver x11` (`cpp-vk-run.sh --x11`). It shows lavapipe as Vulkan 1.2, so 1.3 games capture only on the Iris Xe. (T440, T673)
- `qrenderdoc --python` hangs headless (only the xcb Qt plugin exists): use `renderdoccmd`. (T673)
- The first second of every run is pipeline compile (1-90 fps): judge FPS on t >= 2. (T440)
- `godot-mono --import` can core-dump once on a fresh C# project; rerun. (T440)
- Tracy GUI: GCC LTO + `-fuse-ld=mold` fails to link; build it with the default linker. (T440)
- `vkconfig`, `hotspot`, KTX tools are not in Ubuntu 26.04 apt: use `VK_INSTANCE_LAYERS`, `VK_LOADER_DEBUG=all` and `perf report`. (T440)
- VMA's 32 MiB blocks raise template VRAM 22 -> 86 MB: keep them (real games fill blocks); gate with `scripts/cpp-ci --vram-mb`. (T610)
- A temp `XDG_CACHE_HOME` rebuilds vcpkg from source (2280 CPU s): keep the real archives readable, `VCPKG_BINARY_SOURCES=clear;files,<archives>,read`. (T692, T698)
- A timing gate's `skip … GPU clock` line is not a pass (the clock swings 550-1300 MHz under load): quote ms only from a quiet rerun. (T674, T688)
- `--min-psnr` overrides every KTX2 class (ETC1S colour fails 35 dB): set `--min-psnr-color` instead. (T577, T584)
- A bare `ninja -C build/dev` skips the preset's ccache env; build with `cmake --build --preset dev`. (T718)
