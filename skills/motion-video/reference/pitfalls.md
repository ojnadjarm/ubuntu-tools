# motion-video reference: measured pitfalls (2026-10-19, Iris Xe)

- Remotion: 1080p60 renders ~15 fps; 4K60 via `--scale=2` ~3.4 fps. WebGL/3D comps: concurrency 4-6, never 16 (GPU contention: 2.8x slower). `CameraMotionBlur samples={8}` costs 1.8x, not 8x.
- Motion Canvas: keep the template's `package.json` without `"type": "module"` (`vite.config.ts` then fails: `motionCanvas is not a function`).
- Blender EEVEE 1080p: raytracing + 32 spp ~12 s/frame, off + 16 spp 4-6 s/frame; first frame +15 s shader compile. 16 spp leaves floor noise on glossy planes: 32+ for finals. The `gpu` module is missing in `-b`: check the driver via `/proc/<pid>/maps` (libgallium + libdrm_intel = iris).
- QSV (`h264_qsv`) fails ("MFX session -9"): use VA-API. No AV1 hardware encode (decode only): SVT-AV1.
- Kinetic-type masks need `translateY(135%)`, not 110 %, or the word peeks out.
