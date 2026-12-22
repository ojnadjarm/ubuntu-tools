# How the commands chain (flags: each answers `--help`)

```bash
mv-render new remotion|mc <dir>
mv-render remotion <dir> Main <dir>/out/main.mp4 -- --concurrency=6   # remotion flags after --
MV_SIZE=1080x1920 mv-render mc <dir> <dir>/out/main.mp4
MV_FPS=30 MV_SECONDS=5 mv-render blender ~/.claude/skills/motion-video/templates/blender/shot.py <frames-dir> [--draft|--resume]
mv-encode <frames-dir>/frame_%04d.png out.mp4 --fps 30 --preset h264-master
mv-mix --out mix.wav --duration 10 --vo vo.m4a --vo-at 0.6 --music <lib>/music/ambient-loop.ogg --sfx <lib>/sfx/<f>.ogg@0.4@-8
mv-captions vo/cues.json vo caps --offset 0.6        # same offset as mv-mix --vo-at
mv-encode main.mp4 final.mp4 --audio mix.wav --burn caps.ass --subs caps.srt
mv-beats music.ogg --out beats.json && mv-mix ... --cues beats.json --sfx hit.wav@cue:beat12
mv-render blender shot.py <dir> -- --dump-camera camera.json && mv-sfx cues camera.json --out cues.json
mv-quality --search ref.mp4 --preset av1 --target 95  # then mv-encode in.mp4 out.mp4 --preset av1 --crf <found>
mv-assets fetch && mv-assets list                    # CC0 music, SFX, models -> $MV_LIBRARY
mv-lut match ref.png src.mp4 match.cube --strength 0.8 --sheet m.jpg
mv-estimate <project> --budget 6000                  # rc 1 over budget, rc 2 no build history
```

## Project

- Colours and fonts live in `brand.json` only (`src/brand.ts` exports `FONTS`, `PALETTE`).
- `mv-otio out/` needs a film build with `MV_EDIT=1`; retime a shot in Kdenlive, or `melt out/<name>.kdenlive -consumer avformat:cut.mp4`.
- Voice: `vo.unit.json` in the project; its `{marks}` drive scene cuts and `SFX="f@cue:NAME"`.
- Lottie: drop the After Effects JSON in `public/lottie/`, see `LottieCard`.
- Motion Canvas footage inside Remotion: `mv-render mc` into `public/`, then `<OffthreadVideo>`.
- 4K in Remotion: `--scale=2` on the 1080 composition. Draft without motion blur: `--props='{"samples":1}'`.

## Blender `shot.py` settings (environment; defaults in its source)

- Size and speed: `MV_SIZE` `MV_FPS` `MV_SECONDS` `MV_DRAFT` `MV_RESUME` `MV_ENGINE` (CYCLES = CPU stills only) `MV_SAMPLES` `MV_RAYTRACE` `MV_SHUTTER` `MV_DEPTH`
- Camera: `MV_CAMERA`=dolly|orbit|crane|push|handheld `MV_CAMERA_EASE`=linear|ease|expo `MV_LENS` `MV_FSTOP`
- Light: `MV_HDRI`=<file.hdr|polyhaven-slug> `MV_HDRI_ROT` `MV_HDRI_STRENGTH` `MV_GROUND`=catcher `MV_FOG` (0.01-0.03 reads as haze)
- Hero: `MV_LOGO` `MV_LOGO_DEPTH` `MV_BRAND` `MV_RING`=0 `MV_MODEL`=.glb `MV_MODEL_HEIGHT` `MV_MODEL_ANIM`=<clip|first> `MV_MODEL_ANIM_SPEED` `MV_MODEL_ANIM_CUE`
- Title and look: `MV_TITLE` `MV_TITLE_CUE` `MV_CUES` `MV_LOOK`=none|soft|filmic `MV_VIGNETTE`
