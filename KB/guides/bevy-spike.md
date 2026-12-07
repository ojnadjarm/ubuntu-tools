# Bevy (Rust) spike: port a scene, warm pipelines behind a dark screen, cross-build a Windows .exe

Index: Bevy 0.19 port: dark Warm beat until pipelines ready, mingw Windows cross-build, headless weston runs, wine with WGPU_BACKEND=vulkan (T70) · triggers: bevy, rust, cargo, wgpu, ecs, windows, exe, cross, mingw, wine, pipeline, warm, stutter, wasm, weston · verified 2026-10-20

Not the pick for the Atelier game: T70 chose Godot (Bevy is pre-1.0, no editor, few assets). A one-off record, no skill.

## Pitfalls
- System rustc (1.93.1, `/usr/bin`) is too old for Bevy 0.19: put `~/.cargo/bin` first in PATH.
- Wine picks DX12 and dies (`Device(Lost)`): force `WGPU_BACKEND=vulkan`; under Xvfb winit asserts, weston `--xwayland` works. Neither backend has run on real Windows.
- Stutter: pipelines compile async (pop-in); a dark Warm beat until `PipelineCache::waiting_pipelines()` is empty gave 0 late compiles in 7 runs.
- Default ambient light washes the dark studio: `GlobalAmbientLight::NONE`.
- Bevy passes `cache: None` to wgpu: Warm 1.5-3.6 s first launch, 0.6-1.9 s second (driver cache only). DX12 uses FXC unless `dxcompiler.dll` ships.
- GPU cost is not lower than the web build (23 ms at 900p, 35 ms at 1080p on Iris Xe vs ~20 ms WebGPU); idle renders every vsync: cap it.
- Intel ANV drew speckle pixels where lavapipe was clean.
- Subagents may not write `report.md`: the spike's findings live in `architecture.md`.
- `target/` (7.4 GB) is gone: every command starts with a cold build (Windows cross-build 18.6 min); crates are cached, `--offline` works.
- Web: 12 MB wasm, sync pipeline compile, no WebGL2 compute: not viable.

Pointer: `~/agent-work/research/2026-09-24/T70/bevy/architecture.md`
