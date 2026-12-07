# Make a high-end motion video headlessly (Remotion, Motion Canvas, Blender EEVEE, ffmpeg presets)

Index: high-end motion video headless: Remotion (product/kinetic type, 4K), Motion Canvas (explainers), Blender EEVEE (3D), Manim; mv-render + mv-encode presets (H.264/HEVC/AV1/VA-API), loudnorm audio (T439); 3D camera + motion blur, LUT + 10-bit masters, CC0 SFX/music, ducked mix, captions, aspect variants (T453); mv-new production line, brand tokens, build.sh, mv-review QA, Lottie (T478); mv-new --kind film end-to-end Blender piece (T619); mv-report one-page review with LUFS/flash/VMAF lanes (T641); <project>/.builds history + mv-report prev/Δ CPU columns (T855); recorded Blender plates for 5 tests, MV_BLENDER_FULL, make.sh/heavy-T856 (T856); flags table in commands.md (T863) · triggers: plates, recorded plates, plate tests, STALE fixture, nan diff, MV_BLENDER_FULL, .builds, build history, prev delta, cpu delta, mv-report, review page, cut report, loudness curve, motion video, film kind, end-to-end film, cut on downbeats, mv-new, mv-review, production line, demo reel, brand tokens, lottie, contact sheet, video qa, black frames, frozen frames, loudness check, motion graphics, animation video, promo, title card, kinetic type, explainer video, product video, render clip, 3d shot, blender, eevee, remotion, motion canvas, manim, encode, av1, hevc, vaapi, 4k60, ffmpeg preset, captions, subtitles, ducking, voice-over mix, sfx, music bed, lut, color grade, 10-bit, vertical video, 9:16, aspect variants, three.js, motion blur, remotion concurrency, vmaf, crf search, encode quality, psnr, ssim · skill /motion-video · verified 2026-10-20
Not for: interactive web lessons (`/explainer-engine`), narration alone (`/kokoro-narration`).

## Pitfalls
- Stack: Remotion for product/marketing motion and 4K, Motion Canvas for explainer beats, Blender EEVEE for 3D, Manim for maths; all end in
  `mv-encode`. Resolve (no NVIDIA/AMD GPU) and Natron (dormant) are ruled out.
- `mv-beats`, `mv-quality`, `mv-diff`, `mv-sfx` are not on PATH: call them from `~/.claude/skills/motion-video/scripts/`.
- `mv-new T478/reel` is relative to `~/agent-work/motion/`: only `/` or `.` prefixes are paths.
- Renders never start in the CI window (00:50-01:50); load from other agents halves every number. Test gates count CPU s, not wall.
- Blender is GPU-bound on the Iris Xe: parallel frame chunks gain nothing, do not split. EEVEE 1080p 16 spp ~3-6 s/frame.
- Blender: `use_persistent_data` and `use_fast_gi` do nothing with raytracing off; `shadow_step_count` 2 breaks the look; a shadow pool of
  16 at shadow resolution 1.0 drops shadows; `composite_pre/post` handlers never fire in 5.0.
- Fog: an area key never draws shafts (use the volume-only spot). PNG bytes differ run to run (date metadata): compare raw pixels.
- Compare an animated glTF hero with the static one at the clip's peak: rest pose differs from clip frame 1.
- Cycles 4 spp drafts are noisy and fail Sobel blur checks: keep EEVEE there.
- Motion Canvas has no headless CLI (`render.mjs` clicks `#render`): spawn Vite as a process group and kill `-pgid`, or the caller hangs.
  `"type": "module"` breaks its `vite.config.ts`.
- Remotion kills its own process group on exit: beside background Blender jobs run it under `setsid -w`, and `--gl=swangle` keeps Chrome off
  the Iris Xe (titles 94-111 s vs 6.6 s alone). WebGL concurrency 16 is slower than 4. Its first render downloads Chrome Headless Shell.
- Encoders: QSV fails ("MFX session -9"), VA-API h264/hevc works, no AV1 hardware encode. `limiter` on nv12 makes h264_vaapi fail;
  `fps`/`select` before `hwdownload` of decoder surfaces fails "Failed to sync surface".
- Tag masters BT.709: an untagged 601 master caps VMAF at 95.0 even at CRF 10.
- `mv-lut match` moves global colour (Oklab mean + covariance), not per object; clipped highlights stay clipped.
- `mv-beats` downbeats are a low-end heuristic: check by ear.
- Film grain: libsvtav1 rejects `fgs-table` and `film-grain=N` only estimates grain already in the pixels.
- x264 `--finish clean` dither survives only on a 1 s clip (6-frame clips flatten it).
- `.builds` history: two `mv_finish` in one UTC second write one file; a `--chain` re-run's build.json holds only the chain steps (rows show
  `gone`); a failed copy into `.builds` is silent. Recorded plate timings assert against themselves (T948).
- Trailer: `--capture-every` writes PNG synchronously (1080p 1.5-4.6 fps under load); never double-`nice` the game.
- Tests: fixtures in mktemp dirs (an `rm -rf $HERE/fixtures` deleted another ticket's logo); export `OMP_NUM_THREADS=1` (`import numpy` costs ~1.1 CPU s);
  `times | ...` runs in a subshell and reads 0, redirect `times >file`.
- Review pages: the Playwright MCP blocks `file://` and its tabs belong to other agents: screenshot with playwright-core from a node script.
- Kinetic-type masks: `translateY(110%)` let 6 px peek out; use 135 %. three.js metalness 0.95 renders black without an env map.
- Never `pkill -f <pattern>` from a shell whose command line holds the pattern: it kills the shell. Kill by PID.

Pointer: `~/.claude/skills/motion-video/SKILL.md`
