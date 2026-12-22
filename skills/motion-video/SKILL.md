---
name: motion-video
description: Make and encode videos without a screen. Use for motion video, promo, explainer, trailer, animation, 3D shot, title card, captions, vertical cut, colour grade, encode.
---

# motion-video

```bash
mv-new <name> --kind promo|explainer|3d|film|trailer    # makes ~/agent-work/motion/<name>
cd ~/agent-work/motion/<name> && ./build.sh             # render, mix, captions, grade, encode, review
```

| Job | Tool |
|---|---|
| promo, moving type, interface mockups, 4K | Remotion |
| diagrams, code walkthroughs | Motion Canvas |
| real 3D | Blender EEVEE |
| maths | Manim |

- **A final minute costs his laptop 4 minutes in Remotion at 1080p60, about 18 in 4K, and hours in Blender.** Judge on a still
  or a few `--draft` seconds, render the final once, and after a correction render only the frames that changed.
- Voice comes from `/kokoro-narration`; its `vo/cues.json` drives cuts, sounds (`@cue:NAME`) and captions.
- Long renders go through `heavy run`, so he can keep working.
- Hand over the mp4 only. Delete the frames and run `mv-render clean` on the project.

A finished project to copy from: `~/agent-work/motion/T478/reel`. More: `reference/commands.md` (how the commands chain, the Blender
settings), `reference/pitfalls.md` (render times, what fails on this GPU).
