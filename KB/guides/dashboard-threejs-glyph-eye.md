# A three.js page that is alive but idles near 0 % CPU (the dashboard glyph eye)

Index: three.js WebGL page that is alive but idles at ~1 % CPU: vendored subset, render on demand, alive grace, fps/idle measuring (T52–T56); skill /frontend-design · triggers: dashboard, three.js, threejs, webgl, glyph, eye, swarm, animation, render on demand, idle cpu, fps, requestAnimationFrame, reduced motion, esbuild, vendored, measure, playwright · verified 2026-10-20

Ticket: T52–T56 · Last verified: 2026-10-20 (T846 audit)

## When to use
Not for the Dark Eye phone page (60 fps idle by owner rule, ~20 % of a core) or WebGPU/TSL scenes (guide `threejs-tsl-perf`).

## The path we took
- three.js as a vendored tree-shaken subset, `static/next/vendor/three.sub.js` (133 KB gz vs 417 full; build command in its first comment).
- WebGL2, not WebGPU: on the Iris Xe 22.3 vs 24.0 ms GPU time and 133.8 vs 248.8 KB gz (`research/2026-09-23/T53/art-direction.md`).
- Render on demand (`stage.js`, `gl/engine.js`): 60 fps for input, 30 settling, 12 idle life, else 0; an alive grace of 30 s
  after any input eases to idle over 5 s so the downshift is invisible.

## Exact commands
```bash
cd ~/agents/dashboard
python3 tools/perf.py                                             # endpoint timings, raw/gzip bytes
SCREEN=eye W=1920 H=1080 node ~/agent-work/research/2026-09-23/T53/build/next-measure.js          # fps, first KB, idle/hidden CPU
SCREEN=eye W=400 H=860 DPR=2 THROTTLE=4 node ~/agent-work/research/2026-09-23/T53/build/next-measure.js   # phone proxy
node ~/agent-work/research/2026-09-23/T53/build/next-shot.js         # shots at 5 widths
```

## Pitfalls (measured)
- A scene drawn every frame cost 31-45 % of a core; capped at 6 fps: 3.7 %. Idle met: 1.0-1.4 %, grace ~19 %, hidden 0 frames.
- On this Iris Xe cost scales with frame rate only: resolution, bloom and GL calls barely move it (20.1 → 19.6 %). Cut frames, not pixels.
- `next-measure.js` starts its idle window inside the 30 s grace, so `idleCpu` reads grace (59.8 fps). For true idle set `IDLE=70`, use the tail.
- Headless Chrome cannot hide a tab: the script overrides `document.hidden` and fires `visibilitychange`.
- Without GPU flags WebGL is software: `--enable-gpu --ignore-gpu-blocklist --use-angle=vulkan --enable-features=Vulkan`.
- CPU is summed over the browser process tree from `/proc/<pid>/stat`, not the page's JS profile.
- Reduced motion froze the eye staring at the pointer: the still frame must reset gaze and ignore input.
- "1 needs you" vs "Nothing needs you": the digest line was counted as an ask (T54); one negation-aware `system.verdict` feeds all.
- Brand truncated at 400 px: a stacked lockup by container query, never ellipsis.

## Links
- Code: `~/agents/dashboard/static/next/` (`js/stage.js`, `js/gl/`); tests `dashboard/tests/{test_next.py,test_next.js,test_needs.py}`
- Design: `~/agent-work/research/2026-09-22/T52/spec.md`, scripts in `research/2026-09-2{2,3}/T5{2,3,4,6}/build/`
