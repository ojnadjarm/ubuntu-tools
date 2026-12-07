# Game dev toolchain: Godot headless export/run on the iGPU, RenderDoc capture, Tracy profile

Index: Godot 4.7.2 (std + .NET) headless export + offscreen run on the Iris Xe with FPS lines, RenderDoc .rdc capture without UI, Vulkan validation, Tracy capture to CSV, asset/build tools; UE5 verdict (T440); asset pipeline, perf gate, GUT tests, shader checks, CC0 fetch (T454); native C++ SDL3 + Vulkan template with vcpkg (T457); game-ci one-command CI + Godot vertical slice + Wine smoke (T479); cpp-ci C++ Vulkan CI with sanitizers (T542); ASSET_CACHE for gltfpack + Godot import (T850), `gamedev-perf --compare A B` (T857), CLI flags docs (T864) · triggers: game-ci, cpp-ci, asan, ubsan, sanitizer, game ci, vertical slice, movie maker, gameplay capture, wine, windows export, game, godot, game engine, export game, 3d scene, fps, renderdoc, frame capture, tracy, profiler, vulkan, validation layers, unreal, ue5, aaa, gamedev, asset pipeline, lod, ktx2, gltfpack, asset cache, ASSET_CACHE, gamedev-perf, compare, perf compare, --trend, perf trend, perf drift, cpp-report, cpp-ci report, gpu-gate, gpu clock, GAMEDEV_GPU_PIN, perf gate, fps regression, gut, godot tests, shader, spir-v, cc0, poly haven, ambientcg, kenney, c++, cpp, sdl3, vcpkg, vk-bootstrap, cmake, native engine · skill /gamedev · verified 2026-10-20

Skill `/gamedev` holds the recipes; CLI flags: `reference/cpp-vulkan.md` `## CLI flags` and each script's `--help`.
Not for Blender or browser learning games (`/explainer-engine`). UE5 rejected (Epic account, 60-225 GB, iGPU):
`~/agent-work/research/2026-10-19/T440/STACK.md`.

## Pitfalls (measured)
- Offscreen = `weston --backend=headless --renderer=gl` (Iris Xe, 186.5 fps), never Xvfb (no DRI3 → llvmpipe, 8.2 fps).
- RenderDoc 1.46 lacks Wayland WSI: Godot drops to OpenGL3 silently; capture under xwayland. No frame-N flag in
  `renderdoccmd` (use `rd-trigger.so`); `qrenderdoc --python` hung headless.
- Tracy GUI cmake needs libssl-dev, libdbus-1-dev, libcapstone-dev and wayland/xkbcommon/egl/freetype dev packages; its
  GCC `-flto` link fails under `-fuse-ld=mold` (undefined `tracy::OpsList`); default ld works (~20 min at -j12).
- 2 of ~25 Godot smoke runs hung after Wayland init with no fps (cause not found; perfgate retries once).
- Compare perf only on a quiet machine: the same fixture ranged 105-297 fps within 20 min while other agents used the
  GPU; same build within 5 min gave 104.5 / 88.4 (FAIL) / 109.1 fps. Re-run before believing a FAIL. p99 frame time is
  the hitch signal avg fps hides (load 17: avg 45 fps, p99 117 ms vs 26 ms quiet). Godot's perfgate checks load only at
  start: a GPU job starting mid-run still pollutes the row.
- The PL1 throttle bit is the package power budget shared with CPU load, not a GPU fault: only hard reasons count as NOISE (T598).
- Golden images miss sync bugs: the sync-hazard fixture renders identical pixels (ꟻLIP 0.000); syncval catches them.
- Run level games from the project dir: `GAME_MODEL` is relative to the cwd, so elsewhere the game silently draws the
  cube fallback and a replay may still "win"; grep `MESH source=` (T693).
- apt gltfpack 0.22 has no BasisU: use `~/opt/gamedev/gltfpack-1.3`. Godot 4.7 aborts import on `KHR_mesh_quantization`: pass `-noq`.
- Export presets without `include_filter=""` log 2 import ERRORs per `--import`; game-ci's import stage fails on it.
- `godot-mono --import` aborted once on a fresh C# project; rerun clean. The first second of a run is shader compile.
- Godot stdout is block-buffered on a pipe: a hung run leaves an empty log; run it under `stdbuf -oL`.
- Crash handlers `_exit(128+sig)`, never re-raise: `timeout` here is uutils and re-raises the child's SIGSEGV, so apport
  writes 1 MB `/var/crash/_usr_lib_cargo_bin_coreutils_timeout.*.crash` each time (T611).
- `llvm-symbolizer` is not installed: binutils `addr2line` reads clang 21 `-g1` DWARF (frame 0 exact, later frames PC-1).
- vcpkg's static volk has no platform defines: link `volk::volk` and let SDL3 create the surface (no `VK_USE_PLATFORM_*`).
- Golden readback needs `TRANSFER_SRC` usage on the swapchain (vk-bootstrap `set_image_usage_flags`).
- BC textures need `textureCompressionBC` enabled; unweld before MikkTSpace (sphere 2.5k → 6.9k verts).
- VMA's first 32 MiB block per memory type lifts `vram_used_mb` (22 → 86): not a leak.
- `cmake --preset X -B DIR` overrides the preset's binaryDir: CI builds live in `build/ci-*` beside `build/dev`.
- Packaged game headless without weston: `SDL_VIDEO_DRIVER=offscreen` + `VK_DRIVER_FILES=…/lvp_icd.json`. The ubuntu
  base image has no zstd: decompress on the host, `tar -x` in the container from stdin.
- Movie Maker AVI → x264 crf 22 was 24.5 Mbit/s (noisy PBR ground); crf 26 + maxrate 8M gives 7.8 MB per 10 s.
- `GAMEDEV_GPU_PIN=1` raises the GPU min clock via `sudo -n`; under run.sh's sudo shim it runs unpinned.
- One render-done semaphore per swapchain image, not per frame in flight, or validation flags present semaphore reuse.
- MAILBOX under headless weston runs ~1600 fps: use `--frames 3000` for per-second FPS lines.
- Wine smoke tests logic + export only, not the Windows GPU path.
- gcc C++20 module scanning (CMake ≥ 3.28 default) makes ccache refuse every gcc compile: `-DCMAKE_CXX_SCAN_FOR_MODULES=OFF`
  (sanitize stayed 160 CPU s warm until then). Across project copies ccache needs `CCACHE_BASEDIR`, `CCACHE_NOHASHDIR=1`
  and `-fdebug-prefix-map` (T680: 0 → 98 % hits).
- KTX2 normal maps go UASTC (3.59° vs ETC1S 10.19° p95).
- VMA: call `vmaSetCurrentFrameIndex` before reading budgets or it serves a stale estimate that misses swapchain images.
- A test that runs cpp-ci, game-ci or motion-video `build.sh` must export `CREATIVE_CI_LOG=$T/creative-ci.jsonl` or its
  fixture runs land on the real ledger (run.sh's guard fails the suite).
- `gamedev-cli-doc.test.sh` matches flags globally from the `usage:` line only: a flag sharing a name with another CLI's
  documented flag passes unseen.

Code, fixtures, tests: `~/.claude/skills/gamedev/{scripts,templates,tests}/`; one glTF reader: `~/agents/lib/glb.py`.
