# Game capture video: frame-exact gameplay plates from a browser game, cut with Moodle screens, VO and captions

Index: gameplay/demo video of a browser game: frame-exact 1080p60 plates via mooblox capture.mjs --shots (rig, keys, each, writes+teardown), RENAME of fixture names, Moodle stills, Kokoro VO, Remotion split screen Moodle → game, −16 LUFS mix (T1404, T1408) · triggers: gameplay video, game capture, capture plates, trailer, demo video, mooblox video, showcase, split screen, moodle screenshots, frame-exact, 60 fps capture, headless capture, three.js recording, webgl recording · skill /motion-video · verified 2026-10-27

Not for desktop screen recordings (`desktop` skill) or pure motion graphics (`/motion-video` alone).
Reference project: `~/agent-work/motion/T1408` (`build.sh`: timeline → VO → mv-mix → Remotion → mux → mv-review).
Shot fields (url, until, settle, frames, setup, rig, keys, each, writes, teardown): mooblox `client/tools/trailer/capture.mjs`.

## Pitfalls (measured)
- Capture wall time ≈ 7.5× real (aerial 1500 fr 186 s, hub 540 fr 75 s).
- VO outlasts the action: plates played at < 0.6× look like slow motion. Capture camera-only shots long (aerial 25 s, props 20 s).
- Haze follows the kid's island and props draw only on the live island: teleport the kid into the zone you orbit.
- Aerial first frames show flat impostors: settle 900 frames.
- Gates exist only for sections closed at page load; open one with `gate.set(false, '', 'Open!')` (0.9 s swing).
- The Guide NPC trails the kid and dithers away in the sight line: hide it (`m.guide.avatar.root.visible = false`).
  A kid on a bridge deck reads blue-grey from the haze: the game's look, not a fade (3 re-captures to learn this).
- Panels hold still (mv-review: 4 frozen spans 2.6-3.9 s): a 4% push-in on full-frame shots.
- Remotion's picture carries sRGB transfer: mux with `-bsf:v h264_metadata=transfer_characteristics=1` for a clean bt709 tag.
- Ajax JSON escapes non-ASCII as `\uXXXX` (course index "Étape"): RENAME must replace the escaped form too.
- Moodle stills: zoom 1.4 and hide the course index drawer by injected CSS.
- Writes are faked by default; a shot that writes lists them in `writes`, reverts in `teardown`; check the DB value after.
- T1404: panels need `holdTimers`; warp block 204; an embedded iframe is blank ~1.4 s virtual time.
- Drop page: a 4-column script table needs `min-width: 0` under 700 px or `resp-check` fails 400 px.
- A killed capture can leave a hung node + ffmpeg: `pgrep -af '[t]ools/trailer/capture'` before the next run.
- Remotion 143 s 1080p60 + mux: 6-7 min at concurrency 6; `--gl=angle`, `--gl=swangle` while a capture holds the GPU.
- High-DPR web captures (T1414) drop tiles in headless software raster (every 2nd-3rd frame); DPR 1 was clean. Fix:
  `--use-gl=angle --use-angle=gl-egl --ignore-gpu-blocklist --force-gpu-mem-available-mb=4096 --enable-gpu-rasterization`;
  check ffprobe signalstats YAVG outliers. Apps that pause CSS animations while the camera moves need still-camera shots.

Guides: `guide motion-video`, `guide kokoro-narration-word-timings`.
