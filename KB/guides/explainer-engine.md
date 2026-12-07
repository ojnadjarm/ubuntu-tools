# Build a narrated learning unit: animation on the spoken word → guided play → exercise (the explainer engine)

Index: narrated learning unit engine: audio clock + GSAP timeline on {cue} words, director and beats, guided play, exercises with pass/miss/hint/retry, Workbench, endless practice, give up; player (seek, chapters, callouts on the number only, transcript, keys sheet, resume, lint); lesson shape (chapters then a Practice section, the way back, landing states, closing chapter, end card); layout rules (place, markers, numbers only), learner pencils, first-drag cue, hint arrows on top; testing rule ship → owner tests → test:changed; kit ~/agents/kits/explainer + starter; skill /explainer-engine is a router to reference/*.md (T77, T84, T87, T88, T91, T92, T95, T100, T101) · triggers: pencil, marker, drag cue, hint arrow, section, practice section, practice from anywhere, back to the lesson, landing, landing card, continue, start over, finished, closing chapter, next sheet, sheet ready, saved progress, completion, persistence, audio overlap, two voices, give up, endless, practice pool, seed, chooser, layout, placement, overlap, markers, balloons, numbers only, hover, cursor, end card, click to open, working, goals, animation, timeline, narration sync, beats, explainer, unit, lesson, guided play, puzzle, exercise, game, learning game, mechanic, director, beat machine, gsap, audio clock, cue, cues, hints, retry, progress, engine, starter, seek, scrub, chapters, callout, tooltip, parts list, transcript, resume, keys sheet, test:changed, targeted tests, clamp, range, real press, mute, headless, pgrep, hidden balloon · verified 2026-10-20

Ticket: T77-T111 · Last verified: 2026-10-20 (T846 audit, paths); 2026-09-26 kit `npm test` 60 pass

## When to use
How-to: skill `/explainer-engine` (router to `reference/*.md`). Audio: `/kokoro-narration`; look: `/cutaway-style`. A
non-interactive video: this is overkill. This guide keeps the owner rules and the measured pitfalls.

## The path we took
- Survey (T77): Theatre.js, Motion Canvas, Remotion are video tools with no interactive beat machine on an audio clock;
  XState would replace 40 lines. Kept our engine with GSAP. Design: `~/agents/kits/explainer/ARCHITECTURE.md`.
- Owner rules: a callout never opens on a pointer pass (T84); numbers only after the explanation, click the number only,
  controls and numbers in clear paper (T87); chapters then a Practice section, one voice at a time (T91); no Parts list:
  the numbered badge and its callout name a part (T92).

## Exact commands
```bash
cd ~/agents/kits/explainer && npm test                                     # 60 tests
cp -r ~/agents/kits/explainer/starter ~/path/my-unit                       # then the skill's reference/new-unit.md
node ~/agents/kits/explainer/tools/compare.mjs out/before.json out/after.json   # refactor proof: state, cues, audio, frames
```

## Pitfalls (measured)
- **Sheet revealed before the plate drew** (T96): `blocking="render"` does not cover a module's top-level await (173-1123 ms
  early). Emit `sheet:ready` on the first frame; an idle canvas without `preserveDrawingBuffer` was captured white.
- **Seeding progress then reloading tests the old page** (T92): `pagehide` flushes the leaving page's progress into the seed.
  Seed through a fresh context's `storageState` (`flow.mjs` `landAt`).
- **The way back always went to `end`** (T92), which emits `complete: unit`: an unfinished lesson read finished. `leaving()` fixed it.
- **Saved completion** (T91): `visited` was never stored and a null `restore()` let the next save write empty sets; the owner
  saw finished chapters as "Not reached yet".
- **Two voices** (T91): `stop()` only stopped started sources, so a line cut while decoding started later: 17 overlaps, 6 voices
  at once in `flow.mjs`; now 0.
- **Section head over the plate** (T93): a zoom floored at the sheet's width pushed the Practice shot 54-213 px under the
  `SectionHead` on wide stages; inset `whole: true`.
- **Hint words with no slot** (T95): 158 of 543 cases had no slot within 40 units; 0 with inward and outward slots within 72.
  Per-pose number slots made numbers jump: use fixed windows.
- **A balloon with no slot is hidden silently** (T99 → T105): `place.test.mjs` failed but only `tsc` ran. Run the node tests before every drop.
- **Key presses in one frame**: `DetentHand.turn(n)` relative to `value()` landed four presses as one click; it keeps a `goal`.
- **Goal easing** stopped only when the 4-decimal state stopped changing: a lamp move drew 5 s; `eps` easing fixed it.
- **Bundle growth broke the cold page turn**: +37 kB raw pushed the module past Chromium's ~4 s cross-document view transition
  limit (turn skipped). Use `gsap/gsap-core`; `pages-sim` serves gzip like Pages.
- **three.js `LineSegments2`** grown after its first draw stays at the first length (1 of 60 segments drawn).
- **End card**: a click outside reached the plate and opened a callout; a 3em/1fr grid squeezed labels to 29 px.
- **A guess control wider than its gauge** (T106/T110): the pencil went below 0 and wrapped; clamp to the gauge, no wrap.
- **Synthetic clicks hide a lost press** (T107): `click()` measured 10/10; a held press (down, 90 ms, up) across the turn lost
  its click (0/6). `transitions.mjs` presses for real; 149/149 after the `turn.js` fix.
- **Test loops that run to their cap**: `while pgrep -f "<name>"` matches its own shell (T105, T110: 10 min each).
- **A headed browser plays the lesson aloud** on the owner's desktop (T107): `--mute-audio`, headless or Xvfb.
- **Orphan CSS** (T92): a selector removed from a multi-line rule in `player.css` failed lightningcss ("Invalid token in pseudo element").
- **Canvas painters**: `textAlign` leaked between repaints ("STEP" drew as "P").
- **Side column**: `--side-w` set before the player went live made the landing measure a stage 380 px narrower.
- **Detent walks at `?fast=10`** end before the last click lands: poll for the worked case (≤ 5 s).
- **Stills differ run to run** on flowing dashes (104-270 px): compare state, not pixels.
- **Paused mid-tween numbers** read in-between values (2.22 / 0.78) until `Beat.goals()`.
- **`perf.mjs` on an engine unit** clicks a Begin card never shown under `?mute`: use `cold.mjs`.

## Links
- Code: `~/agents/kits/explainer/{src,adapters/cutaway,tools,starter}`; tests `test/*.test.ts`
- Design: `~/agent-work/research/2026-09-24/T77/`, `~/agent-work/research/2026-09-25/{T92,T100}/ARCHITECTURE.md`
