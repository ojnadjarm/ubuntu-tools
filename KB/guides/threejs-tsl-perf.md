# three.js WebGPU/TSL performance: shader codegen stalls, warm-up, shared materials, on-demand render, MSAA

Index: three.js WebGPU/TSL load and frame perf: shader codegen stalls, warm-up in the exact render context, shared material families, on-demand render, MSAA cost, http vs WebGPU (T69, T70) · triggers: three.js, threejs, webgpu, tsl, shader, compile, compileAsync, stutter, freeze, hitch, warm-up, pipeline, materials, flyweight, msaa, render on demand, slow load, fps, perf, performance · verified 2026-10-20
A three.js `WebGPURenderer`/TSL page loads slowly, freezes on first frames or mid-play, or keeps the GPU busy while nothing
moves; apply these before building a new TSL scene. Not for WebGLRenderer-only apps.

## Pitfalls
- Unique node graphs = unique pipelines: share material families, per-part values via `materialReference('userData.…')`
  (T69: 153 → 76 programs; T70: 213 → 52 builds).
- Warm the exact frame: a fixed light set (off = intensity 0, never removed or re-parented), `compileAsync` in the exact render
  context. Dropping to 4 lights stalled the first frame 0.46–1.65 s; a sync `render()` after `compileAsync` was a 4.4 s task.
- Render on demand: paused frames were redrawn at 144–165 Hz; a frame-digest gate made that 0 GPU work.
- MSAA only on the scene pass: MRT MSAA is 40–55 % of GPU time; canvas MSAA over a full-screen quad is pure resolve cost.
- http kills WebGPU (no secure context): serve over https (`/drop-link`) or localhost; WebGL2 costs 20–30 % more GPU here.
- TSL codegen reruns every visit (r186), only Dawn/ANGLE caches help (second load 7–15× faster): start clips, fonts and WASM
  before warm-up and make Begin clickable at once (ready 4.3 → 2.1 s).
- Under contention sibling agents inflate wall times 5–10×: GPU timestamp queries, A/B in one page.
- Not causes: shadows 0.2–0.3 ms, Rapier 0.04–0.1 ms, ≤ 195 draws, GC ≤ 30 ms per ~3 s. Open: WebGL2 freezes 0.5–1.5 s every
  ~6–7 s on the Iris Xe in both builds.
- The T65/T70 bench scripts import a deleted `node_modules` playwright-core: run a copy with the import swapped to the MCP one.

Pointer: `~/agent-work/research/2026-09-23/T65/perf/` (`fix/results.md`, `verify.md`), T70 `web-precompiled/ARCHITECTURE.md`.
