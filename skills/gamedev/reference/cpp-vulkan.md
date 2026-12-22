# Native C++: SDL3 + Vulkan template, Tracy

```bash
S=~/.claude/skills/gamedev/scripts
cd ~/src/mygame && cmake --build --preset dev    # rebuild; a bare ninja skips the preset's ccache
$S/cpp-vk-run.sh --frames 120 build/dev/game     # one validated run under weston, DONE line with avg_fps
$S/cpp-report ~/src/mygame                       # one HTML page per cpp-ci run
```

- Modules are in `templates/cpp-vulkan/src/`; draws go in `Renderer::record`.
- The first configure builds SDL3 from source (about 2.5 min); later projects reuse the vcpkg binary cache.
- `--capture-every DIR` takes about 150 ms a frame, more than `cpp-vk-run.sh`'s 60 s timeout for 10 s of play: raise
  `--timeout`, then `mv-encode DIR/frame_%05d.png out.mp4 --fps 60`.
- `cmake --preset X -B DIR` overrides the preset's folder: CI builds live in `build/ci-*` beside `build/dev`.

## Flags of the game (`build/dev/game`, which has no --help)
- Run: `--frames N` (0 = until closed), `--validate`, `--no-validate`, `--size WxH`, `--model PATH.glb`, `--hot` (shader reload, Debug only).
- Look: `--camera third|first|x,y,z,yaw,pitch`, `--exposure EV`, `--aa on|off`, `--no-shadows`, `--no-ibl`, `--pause-at N`.
- Record: `--record F.json`, `--replay F.json`, `--capture N OUT.png`, `--capture-every DIR`, `--audio-out F.wav` (no device needed).
- `--crash-test`: fires the crash handler.

## Tracy
```bash
T=~/opt/gamedev/tracy-0.14.1
clang++ -O2 -std=c++20 -fuse-ld=mold -DTRACY_ENABLE -I $T/public app.cpp $T/build-client/libTracyClient.a -lpthread -ldl -o app
./app & tracy-capture -a 127.0.0.1 -o run.tracy -f; tracy-csvexport run.tracy   # zone name,total_ns,counts,mean_ns,...
```
Fixture: `fixture-tracy/hello.cpp`. The client library listens on localhost only.

## Found the hard way
- vcpkg's static volk has no platform defines: link `volk::volk` and let SDL3 create the surface (no `VK_USE_PLATFORM_*`).
- Reading back a frame needs `TRANSFER_SRC` on the swapchain (vk-bootstrap `set_image_usage_flags`).
- One render-done semaphore per swapchain image, not per frame in flight, or validation reports semaphore reuse.
- Golden images do not show sync bugs (the hazard fixture renders identical pixels); sync validation does.
- BC textures need `textureCompressionBC` enabled. Unweld before MikkTSpace (a sphere goes from 2.5k to 6.9k vertices).
- VMA: call `vmaSetCurrentFrameIndex` before reading budgets, or the estimate misses the swapchain images.
- Crash handlers `_exit(128+sig)` and never re-raise: `timeout` here re-raises the signal and apport writes a crash file each time.
- `llvm-symbolizer` is not installed; `addr2line` reads clang's `-g1` (frame 0 exact, later frames PC-1).
- gcc: `-DCMAKE_CXX_SCAN_FOR_MODULES=OFF`, or ccache refuses every compile. Between copies of a project ccache also needs
  `CCACHE_BASEDIR`, `CCACHE_NOHASHDIR=1` and `-fdebug-prefix-map` (0 to 98 % hits).
- A packaged game without weston: `SDL_VIDEO_DRIVER=offscreen` and `VK_DRIVER_FILES=.../lvp_icd.json`. The ubuntu base image has no
  zstd: decompress on the host, `tar -x` in the container from stdin.
