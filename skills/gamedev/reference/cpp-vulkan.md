# gamedev reference: native C++ SDL3 + Vulkan template, cpp-ci, Tracy

S=~/.claude/skills/gamedev/scripts in the commands below.

## Tracy (native C/C++)
```bash
T=~/opt/gamedev/tracy-0.14.1
clang++ -O2 -std=c++20 -fuse-ld=mold -DTRACY_ENABLE -I $T/public app.cpp $T/build-client/libTracyClient.a -lpthread -ldl -o app
./app & tracy-capture -a 127.0.0.1 -o run.tracy -f; tracy-csvexport run.tracy   # zone name,total_ns,counts,mean_ns,...
```
Fixture: `fixture-tracy/hello.cpp`. Client lib is built `TRACY_ONLY_LOCALHOST=ON`. GUI: `tracy` (owner use).

## Template
```bash
$S/new-cpp-game --build ~/src/mygame                 # CMake presets + vcpkg (SDL3, vk-bootstrap, volk, Jolt, miniaudio), clang + mold + ccache
cd ~/src/mygame && cmake --build --preset dev        # rebuild (the preset carries the shared-ccache env)
$S/cpp-vk-run.sh --frames 120 build/dev/game         # validated run under weston, DONE line with avg_fps
$S/cpp-ci ~/src/mygame                               # stages shaders configure build sanitize run perf profile tidy golden, opt-in package: cpp-ci --help
$S/cpp-report ~/src/mygame                           # one HTML review page per cpp-ci run
```
- Modules in `templates/cpp-vulkan/src/`: `gpu_context`, `renderer` (draws in `Renderer::record`), `post` (HDR bloom + AgX + FXAA), `ibl`, `physics` (Jolt), `animation` + `skinned_draw`, `audio` (clips from `assets/make-sfx.sh`), `crash` (CRASH line), `input`/`game`/`camera`. Each feature has a `tests/cpp-*.test.sh`.
- First configure builds SDL3 from source (~2.5 min); later projects reuse the vcpkg binary cache. Delete `build/` and `vcpkg_installed/` at the drop.
- `--capture-every DIR` takes ~150 ms a frame, beyond `cpp-vk-run.sh`'s 60 s default timeout for 10 s of play: raise `--timeout` or run weston yourself, then `mv-encode DIR/frame_%05d.png out.mp4 --fps 60`.
- Trailer replay `templates/cpp-vulkan/input/trailer.json` (32 s, 3 pickups + win) feeds `mv-new --kind trailer --game <dir>`.
- GPU pass budgets live only in `templates/cpp-vulkan/perf-budgets.json`: change a budget there, not in a test (`gamedev-perf --budget` checks a CSV).
- Shader edits: `shader-stats --baseline templates/cpp-vulkan/shaders/stats-baseline.tsv` flags growth, but counts are not ms (post is bandwidth-bound: a texture fetch can cost more than 100 ALU ops): time it after with `gpu-gate.sh`.
- Timing tests source `scripts/gpu-gate.sh` and call `gpu_timed TEST METRIC -- CMD` (rc 3 = skipped busy, lavapipe or low clock; `GAMEDEV_GPU_PIN=1` pins the clock for the run).
- `cpp-tidy` caches per TU in `$BUILD_DIR/.tidy-cache`; `CPP_TIDY_NOCACHE=1` forces a full run.

## CLI flags
Every `--help` flag of these CLIs is named here (`tests/gamedev-cli-doc.test.sh`); meaning: the CLI's `--help`.
- `cpp-ci` (`ccache --print-stats` delta in its build cost): `--out` `--frames` `--sanitize-frames` `--perf-frames` `--perf-max-load` `--capture-frame` `--gpu-tol` `--p99-tol` `--vram-mb` `--profile-frames` `--golden-frame` `--update-golden` `--stages` `--keep` `--target` `--game-args` `--package-max-mb`
- `cpp-tidy`: `-j`
- `cpp-report`: `-h` `--out` `--sheet`
- `cpp-vk-run.sh`: `--frames` `--no-validate` `--no-syncval` `--size` `--x11` `--timeout`
- `new-cpp-game`: `--build`
- `game-ci`: `--out` `--capture-seconds` `--perf-runs` `--perf-max-load` `--perf-wait` `--max-load` `--no-wine` `--keep`
- `asset-pipeline.sh`: `--glb` `--blend` `--lods` `--budget` `--uastc-orm` `--uastc-all` `--etc1s-all` `--min-psnr` `--min-psnr-color` `--min-psnr-orm` `--max-normal-angle` `--validate`
- `gamedev-perf`: `--collect` `--budget` `--skips` `--compare` `--trend` `--json`

## Template flags
`build/dev/game [flags]` (`src/main.cpp parse_args`, no `--help`; `tests/cpp-flags-doc.test.sh` keeps this list equal to the source).
- `--frames N`: run N frames then exit with a DONE line (default 0 = until closed).
- `--validate`: Vulkan validation layers on (default in Debug builds).
- `--no-validate`: validation off, also in Debug builds.
- `--model PATH.glb`: scene model (default `model_lod0.glb`).
- `--capture N OUT.png`: save swapchain frame N.
- `--crash-test`: null-pointer store for the crash handler fixture.
- `--no-shadows`: skip the shadow pass.
- `--no-ibl`: hemisphere sky instead of image-based lighting.
- `--aa on|off`: FXAA inside the tonemap pass (default on; `off` for timing runs).
- `--exposure EV`: tonemap exposure (default 0).
- `--size WxH`: render size (default 1280x720).
- `--record F.json`: record input, one tick per frame.
- `--replay F.json`: replay recorded input deterministically.
- `--capture-every DIR`: dump every frame as PNG.
- `--audio-out F.wav`: render the audio mix in sim time with no device.
- `--hot`: shader hot reload, Debug builds only.
- `--pause-at N`: freeze sim and time at frame N, rendering continues.
- `--camera third|first|x,y,z,yaw,pitch`: camera mode (default third; numeric pose behaves as first).
