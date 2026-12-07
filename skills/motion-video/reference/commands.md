# motion-video commands: chains no `--help` prints; flags: `<cli> --help`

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

Flag names per CLI (meaning: its `--help`; `tests/mv-flags-doc.test.sh` holds this list complete):
- `mv-render`: --concurrency --width --height --draft --resume --all
- `mv-encode`: --preset --crf --fps --audio --loudnorm --target --lut --burn --subs --finish --grain --x265-preset --codec-args
- `mv-mix`: --out --duration --vo --vo-at --music --music-db --cues --sfx --duck --duck-on --game --target --fit
- `mv-review`: --out --cols --target --black --freeze --brng --scopes --pse --no-pse
- `mv-report`: --min-vmaf --target
- `mv-quality`: --json --min-vmaf --sheet --subsample --search --preset --target --crf
- `mv-diff`: --json --out --ssim --audio-db --floor --gap --per-range --cols
- `mv-beats`: --out --every --downbeats --meter --snap
- `mv-captions`: --offset --size --words --accent
- `mv-sfx`: --out --dur --seed --pan --pitch --room --fps --clip
- `mv-lut`: --strength --sheet
- `mv-estimate`: --seconds --fps --size --draft --budget --json
- `mv-layout`: --aspect --window
- `mv-new`: --kind --brand --game

Blender `shot.py` knobs (defaults in its source):
- Size and speed: `MV_SIZE` `MV_FPS` `MV_SECONDS` `MV_DRAFT` `MV_RESUME` `MV_ENGINE` (CYCLES = CPU stills only) `MV_SAMPLES` `MV_RAYTRACE` `MV_SHUTTER` `MV_DEPTH`
- Camera: `MV_CAMERA`=dolly|orbit|crane|push|handheld `MV_CAMERA_EASE`=linear|ease|expo `MV_LENS` `MV_FSTOP`
- Light: `MV_HDRI`=<file.hdr|polyhaven-slug> `MV_HDRI_ROT` `MV_HDRI_STRENGTH` `MV_GROUND`=catcher `MV_FOG` (0.01-0.03 reads as haze)
- Hero: `MV_LOGO` `MV_LOGO_DEPTH` `MV_BRAND` `MV_RING`=0 `MV_MODEL`=.glb `MV_MODEL_HEIGHT` `MV_MODEL_ANIM`=<clip|first> `MV_MODEL_ANIM_SPEED` `MV_MODEL_ANIM_CUE`
- Title and look: `MV_TITLE` `MV_TITLE_CUE` `MV_CUES` `MV_LOOK`=none|soft|filmic `MV_VIGNETTE`

Other knobs: `MV_PLATE_JOBS` (Blender plates at once; they share one GPU), `MV_LAYOUT`=0, `MV_MASTER`=1, `MV_EDIT`=1, `MV_DUCK_ON` (film `build.sh`); `MV_VAAPI_DEVICE`, `MV_X265_PRESET`, `MV_VMAF`, `MV_VMAF_THREADS`, `MV_VMAF_SUBSAMPLE`, `MV_BEATS_VENV`, `MV_OTIO_VENV`, `MV_LIBRARY`, `MV_CHROME`.
