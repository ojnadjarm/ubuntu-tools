---
name: motion-video
description: Headless motion videos (Remotion, Motion Canvas, Blender EEVEE, Manim, ffmpeg encodes). Use for "motion video", "animation video", "promo", "explainer video", "render a clip", "3D shot", "encode", "captions", "vertical video", "color grade", "film", "trailer".
---

Triggers: title card, kinetic type, product video, AV1, 4K60, voice-over mix, H.264, HEVC, VP9-alpha, VA-API drafts, loudnorm, 3D camera moves, motion blur, LUT grades, 10-bit masters, CC0 music/SFX library, ducking, burned or sidecar captions, 16:9/9:16/1:1 variants, diagrams, code.

# motion-video: pick the tool, render headless, encode with a preset

```bash
mv-new <name> --kind promo|explainer|3d|film|trailer   # -> ~/agent-work/motion/<name>
cd ~/agent-work/motion/<name> && ./build.sh            # renders, mix, captions, LUT, encode, mv-review; exit 1 on a FAIL
mv-report out/
```
1. Pick the tool by job: Remotion promo/kinetic type, Motion Canvas explainers, Blender EEVEE real 3D, Manim math.
2. VO: `/kokoro-narration` -> `vo/cues.json` drives cuts, SFX `@cue:NAME` and captions.
3. Drafts with `--draft`. Drop mp4 only; delete PNG frames, `mv-render clean` the project.

Reference (read the one you need):
- `reference/commands.md`: command chains, flag names, every `MV_*` knob.
- `reference/production-line.md`: brand, build.sh, mv-otio, Lottie, VO cues.
- `reference/craft.md`: which tool, encode speeds, quality rules.
- `reference/pitfalls.md`: measured render times and failures.
