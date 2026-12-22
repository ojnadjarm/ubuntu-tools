# Film a browser game or a Moodle page frame by frame, for a trailer or a demo
Words: game capture, gameplay video, screencast, Moodle demo, trailer, voice-over, captions

Not for desktop screen recordings (`desktop` skill) or pure motion graphics (`/motion-video` alone).
Reference project: `~/agent-work/motion/T1408` (`build.sh`: timeline → VO → mv-mix → Remotion → mux → mv-review).
Shot fields (url, until, settle, frames, setup, rig, keys, each, writes, teardown): mooblox `client/tools/trailer/capture.mjs`.

- Capture wall time ≈ 7.5× real (aerial 1500 fr 186 s, hub 540 fr 75 s).
- Panels hold still (mv-review: 4 frozen spans 2.6-3.9 s): a 4% push-in on full-frame shots.
- Remotion's picture carries sRGB transfer: mux with `-bsf:v h264_metadata=transfer_characteristics=1` for a clean bt709 tag.
- Ajax JSON escapes non-ASCII as `\uXXXX` (course index "Étape"): RENAME must replace the escaped form too.
- Moodle stills: zoom 1.4 and hide the course index drawer by injected CSS.
- Writes are faked by default; a shot that writes lists them in `writes`, reverts in `teardown`; check the DB value after.
- Remotion 143 s 1080p60 + mux: 6-7 min at concurrency 6; `--gl=angle`, `--gl=swangle` while a capture holds the GPU.
- High-DPR web captures drop tiles in headless software raster (every 2nd-3rd frame); DPR 1 was clean. Fix:
  `--use-gl=angle --use-angle=gl-egl --ignore-gpu-blocklist --force-gpu-mem-available-mb=4096 --enable-gpu-rasterization`;
  check ffprobe signalstats YAVG outliers. Apps that pause CSS animations while the camera moves need still-camera shots.

## Moodle UI screencasts
- Headed Chromium in Xvfb started with `-displayfd 3` (a fixed `:97` was another agent's display) + ffmpeg x11grab 60 fps
  lossless; push the toolbar off-screen with CDP `Browser.setWindowBounds` (top = -toolbar height, from a viewport:null probe).
- Chromium in Xvfb presents only ~25-30 fps at any DSF or GL flag: draw cursor, clicks and taps in the edit from logged
  positions; a magenta flash frame syncs node `Date.now()` to plate frames.
- The status bubble prints the env URL (private host) on hover, on a focused link and during loads: lift `href` on
  mouseover, navigate real links from script on click, never give `#`/`javascript:` links their href back; `tools/bubble.py`.
- Tidy CSS or renames run at DOMContentLoaded flash during loads (site name "moodle52", badges): `document.adoptedStyleSheets`
  plus a MutationObserver on `document` from the init script; OCR the top bar (`tools/ocrscan.py`, tesseract).
- Moodle's `#page` scrolls smooth: set `scrollBehavior='auto'` before scripted scrolls; wait for enabled before a click.
- Phone view: windows are ≥ 500 DIP wide: emulate 400x800 (isMobile, hasTouch) in a 520-wide window, grab that region,
  tap with `touchscreen.tap`.
- Login race: `networkidle`, check both field values, retry ×3. Tours: fulfil their fetch with `[{"error":false,"data":{}}]`
  (an abort opens a Moodle exception dialog). Typing at 22 ms/char into a debounced search lost the results: 35 ms.
- VO-first beats: log each `at(mark)` (wanted vs real) so the edit squeezes the page load that made a mark late (never below
  the VO length), fast-forwards overflow at 5× with a chip, and holds the last drawn frame over blank loads.
- Native `title` tooltips draw as a separate X window at a wrong offset (mid-canvas, far from the cursor): lift `title` on
  mouseover like `href`; find them with `tools/tooltip.py`, cover a static area from a clean frame (`tools/proxy.sh` PATCH).
- A spotlight ring drawn from a logged rect drifts off its target when the next action scrolls, and outlives a modal that a key
  (Esc) closes: end it before the next move or key.
- Remotion's OffthreadVideo cache defaults to half the free RAM (16 GB RSS with 2880x1620 plates on a shared box): cap it
  with `Config.setOffthreadVideoCacheSizeInBytes(4 * 1024 ** 3)`.
- Test accounts (`agent-*`) read as "Agent Student" on screen: rename display names, emails, initials and alt/title text in
  the tidy MutationObserver (one MAP), never by editing the users.
- Every take that creates a record (local_flow "New path") leaves it behind when it aborts: drop those rows before each
  retake, or the next take films them in the list.
- Completion tweaks through the DB need `showcompletionconditions=1`, `rebuild_course_cache` and a
  `changesincourse` cache purge, or "Mark as done" never shows. Validation alerts that appear only after Next: click it in the take.
- A flaw in a few seconds of a long render: `remotion render --frames=a-b` just that span, then splice it in the final encode
  (`trim=end_frame=a`, patch, `trim=start_frame=b+1`, `concat`): minutes instead of a 40 min re-render.

## Mooblox walkthrough takes
- `hooks.js` `__trailer.install()` throws on `view.quality.dynamic.scale` (quality carries only `tier` since the tiers
  rework): set `q.dynamic ??= {scale:1}` and `q.apply ??= () => {}` first (`rigInstall()`).
- A section unlock reloads the page mid-take (course-place restart): wrap every `page.evaluate` in a retry on
  "context was destroyed" and re-arm `holdTimers()` from an init script on `/local/mooblox/`, or the take dies or panels
  run on real time. Virtual time squeezes the reload to ~0.5 s with one white frame.
- Escape does not close the World chart: click `button[aria-label="Close the chart"]`, else it stays over the whole sail.
- The unlock and Sail on cards auto-hide at 9 s (`TIME.show`): hold them < 8 s before Map / Go there.
- A hidden `.mooblox-prompt` stays in the DOM: test `offsetParent` before waiting on its text.
- Continue / Go there run a 20-25 s autopilot (walk, board, cast, sail, dock): fit it to its VO line with a fast-forward chip,
  and hold W at the helm for the arch crossing (the autopilot stops short of the arch).
- Rig stills at t=0 show the previous camera: take them at 0.1 s. A face shot must be computed from the NPC's world
  quaternion, not from the hub constants.
- local_flow's course flow page takes `?id=`, not `courseid=`; its course index drawer covers the graph: `[data-action="closedrawer"]`.
- The autopilot camera clips through the keeper's umbrella at an island port gate (0.4 s) and the lighthouse top while
  casting off (0.1-0.2 s): step every take's walk-to-boat at 10-15 fps with a timestamp (`drawtext=%{pts\:flt}`) and cut
  the span out inside the cast swoop (the game cuts there too); merge back-to-back fast-forward chips into one.
- Small panels (Book, activity) read at 1.3-1.55× zoom; a panel wider than the zoom window gets an animated
  transform-origin pan that follows the cursor to its button.
