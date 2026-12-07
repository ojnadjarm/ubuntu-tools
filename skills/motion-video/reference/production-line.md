# motion-video reference: production line (mv-new, build.sh, mv-review, mv-report, mv-otio)

Kinds, review checks and report lanes: `mv-new --help`, `mv-review --help`, `mv-report --help`; `build.sh` env: its header.
- Brand: `brand.json` is the only place colours and fonts live (`src/brand.ts` exports `FONTS`, `PALETTE`).
- `build.sh` writes `out/build.json` and one `creative-ci.jsonl` line, so a red build shows in `pc failures`.
- `mv-otio out/` needs a film build run with `MV_EDIT=1`; retime a shot in Kdenlive, or `melt out/<name>.kdenlive -consumer avformat:cut.mp4`.
- VO: a Kokoro `vo.unit.json` in the project; its `{marks}` drive scene cuts and `SFX="f@cue:NAME"`.
- Lottie: drop After Effects/bodymovin JSON in `public/lottie/`, see `LottieCard`.
- Motion Canvas footage inside Remotion: `mv-render mc` into `public/`, then `<OffthreadVideo>`.
- Reference project: `~/agent-work/motion/T478/reel` (+ `diagram`).
