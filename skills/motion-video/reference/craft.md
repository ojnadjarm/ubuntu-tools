# motion-video reference: tool choice and quality rules

## Which tool
| Job | Tool |
|---|---|
| Promo, kinetic type, UI mockups, data-driven, 4K | Remotion (`--scale=2` for 4K from a 1080 comp) |
| 3D camera moves in a motion comp | Remotion `Camera3D` (`@remotion/three` + `@remotion/motion-blur`) |
| Explainers, diagrams, code walkthroughs | Motion Canvas |
| Real 3D: turntables, lighting, DOF, reflections | Blender EEVEE `shot.py` (Iris Xe via EGL in `-b`) |
| Math and geometry proofs | Manim CE (`manim -qh`) |
| After Effects / LottieFiles assets | `@remotion/lottie` (`LottieCard`) |
Never: DaVinci Resolve (no NVIDIA/AMD GPU), Natron (dormant), Cycles GPU (Iris Xe unsupported; Cycles CPU = stills only).

Encode speed, 1080p60 flat graphics: h264-hw/hevc-hw 50-75 fps (drafts), h264-web 34, h264-master 20, av1 11, hevc/hevc-10 ~5.5.

## Quality rules
- Author at 1920x1080, sizes relative to `width/1920`; lay out with `s = min(width/1200, height/1080)` so every aspect fits.
- 60 fps for UI and kinetic type, 30 fps for Blender; motion blur only where needed (it multiplies render time); `--props='{"samples":1}'` for drafts.
- Easing: springs (`spring({damping: 12-14})`) and `Easing.inOut(cubic)`; never linear on position.
- Colour: Blender AgX "Medium High Contrast"; grade with `--lut` and master 10-bit (`hevc-10`/`av1-10`) when there are gradients or a grade; delivery copies 8-bit h264. No OCIO filter in ffmpeg here, so no ACES.
- Fonts: Inter and JetBrains Mono are system fonts; others via `@remotion/google-fonts`.
- Assets: Poly Haven, ambientCG, Kenney are CC0; an HDRI fixes black chrome. Mixamo needs the owner's Adobe login.
