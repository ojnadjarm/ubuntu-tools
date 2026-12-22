# Render times and what fails on this machine (Iris Xe)

## Remotion and Motion Canvas
- 1080p60 renders about 15 fps, 4K60 about 3.4. WebGL or 3D compositions: concurrency 4 to 6; 16 is 2.8 times slower.
  `CameraMotionBlur samples={8}` costs 1.8 times, not 8.
- Remotion kills its own process group on exit: beside Blender jobs run it under `setsid -w`. `--gl=swangle` keeps Chrome off the GPU
  when Blender has it (titles took 94-111 s against 6.6 s alone).
- Motion Canvas has no command line of its own: `render.mjs` clicks the button. Start Vite as a process group and kill `-pgid`, or
  the caller hangs. Keep `"type": "module"` out of its `package.json`: `vite.config.ts` then fails.
- Moving type behind a mask needs `translateY(135%)`; at 110 % the word peeks out. three.js metalness 0.95 is black without an
  environment map.

## Blender EEVEE
- 1080p: raytracing with 32 samples about 12 s a frame; off with 16 samples 4 to 6 s; the first frame 15 s more. 16 samples leave noise
  on glossy floors: 32 or more for the final. The GPU is the limit, so splitting the frames over processes gains nothing.
- `use_persistent_data` and `use_fast_gi` do nothing with raytracing off; `shadow_step_count` 2 breaks the look; a shadow pool of 16 at
  resolution 1.0 drops shadows; `composite_pre/post` handlers never fire in 5.0.
- An area light never draws shafts in fog: use a spot that lights only the volume.
- The `gpu` module is missing in `-b`; `/proc/<pid>/maps` with libgallium and libdrm_intel means the real GPU.
- Cycles on this GPU is not supported (CPU stills only). DaVinci Resolve does not run here.

## Encoding
- 1080p60 flat graphics: h264-hw/hevc-hw 50-75 fps (drafts), h264-web 34, h264-master 20, av1 11, hevc-10 5.5.
- QSV fails ("MFX session -9"): VA-API works. No AV1 in hardware. `limiter` on nv12 breaks h264_vaapi; `fps` or `select` before
  `hwdownload` fails with "Failed to sync surface".
- Tag masters BT.709: an untagged one caps VMAF at 95 even at CRF 10. x264 from PNGs drops the tags: add
  `-bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1`.
- Gradients or a grade: Blender AgX "Medium High Contrast", `--lut`, a 10-bit master (`hevc-10`, `av1-10`), then an 8-bit h264 to give him.
- `mv-lut match` moves the colour of the whole picture, not of one object. `mv-beats` guesses the downbeats: check by ear.
- `film-grain=N` in libsvtav1 only measures grain that is already there.
