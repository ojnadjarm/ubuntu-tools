# A three.js page that is alive but idles near 0 % CPU (the dashboard's glyph eye)
Words: three.js, webgl, glyph, eye, animation, render on demand, idle cpu, requestAnimationFrame, reduced motion, vendored

Not for WebGPU or TSL scenes (guide `threejs-tsl-perf`).

- Draw on demand: 60 fps while there is input, 30 while it settles, 12 for idle life, else nothing. After an input it stays lively for 30 s and
  eases down over 5 s, so nobody sees the step. A scene drawn every frame cost 31-45 % of a core; this one idles at 1 %.
- On this Iris Xe the cost follows the number of frames only: fewer pixels, less bloom or fewer GL calls barely move it.
- three.js is a cut-down copy in `static/next/vendor/three.sub.js` (a third of the size; the build command is its first comment). WebGL2, because
  WebGPU was no faster here and twice as heavy to load.
- Reduced motion: the still frame resets the gaze and ignores input, or the eye stares at the pointer.
- Headless: without `--enable-gpu --ignore-gpu-blocklist --use-angle=vulkan --enable-features=Vulkan` WebGL runs in software. A tab cannot be hidden:
  override `document.hidden` and fire `visibilitychange`. Count CPU over the whole browser process tree, and wait out the 30 s before
  calling it idle.

Code: `dashboard/static/next/js/stage.js`, `js/gl/`. Measuring: `~/agent-work/research/2026-09-23/T53/build/next-measure.js`.
