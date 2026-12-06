# Add subtle UI sounds to a web page with procedural Web Audio (no samples, no speakers)

Index: subtle procedural UI sounds with Web Audio: graph, envelopes, ducking under TTS, levels, never on the speakers (T57); combat SFX recipes, music ducking, offline film audio (T1414); skill /ui-sound-design · triggers: sound, sound effects, combat sfx, game audio, effects, page sounds, audio, web audio, audiocontext, chime, click, whoosh, ui sound, duck, dbfs, mute, volume, offlineaudiocontext, autoplay · verified 2026-11-03

Ticket: T57 · Last verified: 2026-11-03 (T1414 third pass: 27 combat cues + ducking, PR #41; second pass: torch blow, measured below); 2026-10-20 (T846: paths, sound.js 286 lines, store key, 7 kHz low-pass, `PUBLIC` allowlist, 2 tests, T333 exports read); 2026-10-19 by `node --test test/remote-sound.test.js` (2/2), `./nosound node levels.js` on the :18657 stub (events −23.1 to −27.1, beds −33.7 dBFS) and `test -e` on every path

## When to use
- A page needs soft UI sound: taps, chimes, whooshes, ambient beds that follow a live value (mic level, state).
- Start from `~/the-dark-eye/body/src/remote-www/sound.js` (286 lines, one IIFE, `window.Sound.create()`), and invoke the
  `ui-sound-design` skill for the describe-generate-listen-refine loop and its rulebook.
- A fixed spoken word or clip is not synthesis: see `eye-ack-tts-clip.md`. The dashboard does not have the kit yet (T57 scope:
  second pass only after the owner likes it).

## The path we took
- Survey: ZzFX sounds chiptune, Tone.js is ~300 kB, howler only plays samples, so we wrote our own synthesis.
- Graph: every voice → `bus` → `duck` (gain) → `out` (user volume) → `WaveShaper` tanh soft clip at −10 dBFS →
  low-pass 7 kHz, Q 0.5 → destination. One shared 2 s noise buffer for airy sounds.
- Musical: D major pentatonic, `note(d)` maps a scale degree to Hz (0 = D3, 5 = D4, 10 = D5).
- Envelopes: `linearRampToValueAtTime(peak)` then `setTargetAtTime(0, …)`; never a ramp to 0, never an instant step (clicks).
- 8 sounds. Events: `shimmer` (eye assembles), `chime` (agent in / out), `whoosh` (section), `tick` (tap). States via
  `kit.state(name)`: listening air bed follows `kit.mic(level)`, thinking pad, speaking ducks everything.
- Rate limits per sound (`gap(k, s)`), parameters driven at ≤ 30 Hz, no per-frame main-thread work.
- Autoplay: silent until `kit.unlock()` runs inside a gesture (the page calls it on the first `pointerdown`/`keydown`).
- Idle cost: with no bed running the context suspends 5 s after the last sound (`stir()`); `kit.hidden(true)` suspends it.
- Settings: `{on, vol}` in `localStorage` key `darkeye.sound` (per device), mute button + volume slider in the page header.

## Exact commands
```bash
cd ~/the-dark-eye/body
node --test test/remote-sound.test.js          # served without cookie, lab behind the key, levels rendered offline
# lab page with every sound on a button (behind the Eye key):  https://<tailnet>:8644/lab/sound.html
cd ~/agent-work/research/2026-09-23/T57/build            # a stub Eye on :18657 (key t57), never the live body
./nosound node dev-server.js &                        # nosound = bwrap hiding /dev/snd and the pipewire socket
./nosound node levels.js    # peak/bed dBFS via window.labLevels() on an OfflineAudioContext
./nosound node duck.js      # duck depth under the voice · fps.js: fps before/after the kit
```

## Pitfalls (measured)
- **Never play on the machine's speakers or TV** (T57 rule): render with `OfflineAudioContext`
  (`Sound.create({context})`) or launch test browsers with `--mute-audio` (added to all 33 Dark Eye test launches).
- The owner's first reaction: too quiet. First kit peaked at −29.7 dBFS, beds −38.7 at full volume; the brief's ceilings
  were −24 / −36. Final default: events −23 dBFS, beds ≈ −33, slider +6 dB above default, duck 23.5 dB under TTS
  (brief asked ≥ 12). Measure levels **at the default volume**, which is what he hears.
- The live Dark Eye server returned 401 for `sound.js` until restart: static files are an allowlist
  (`PUBLIC` in `body/src/remote.js`). A new page asset needs an entry there and a dark-eye restart (the owner's call).
- fps unchanged (60 → 60 at 400 and 1920); idle CPU 20.2 → 19.8 % because the context naps; +2.5 % while a bed plays.
- The listening bed plays while the mic is open (≤ −38.7 dBFS at first); browser echo cancellation must remove it.
- Killing the backgrounded `./nosound node dev-server.js` job kills bwrap only: node keeps :18657 (2026-10-19). Stop it with
  `pkill -f '[d]ev-server.js'`, then check `ss -ltn | grep -c :18657` is 0.
- `tools/analyze-sound.mjs` in the skill shells out to ffmpeg with a quoted path: give it plain filenames.

## Links
- Code: `~/the-dark-eye/body/src/remote-www/sound.js`, wiring in `remote-www/index.html` ("the sound" block), lab `remote-www/lab/sound.html`
- Tests: `~/the-dark-eye/body/test/remote-sound.test.js`
- Scripts: `~/agent-work/research/2026-09-23/T57/build/` (`common.js` = muted Playwright launch) · backups `~/agent-work/backups/T57/`
  (the 20 s demo video `~/drop/t57/` is gone from the drop as of 2026-09-24)
- Brief: `~/agent-work/briefs/T57-sound-design.md` · Skill: `ui-sound-design`

## T333 additions (neon-sin page sound, 2026-10-12)
- Second start point: `~/projects/personal/sinners-day-web/mockups/neon-sin/js/sound.js` (ES module: `createKit(ctx, clips)` shared by page and offline renders, `mountSound()` header toggle, off by default, soft/hard buses with press ducking); render tool `~/agent-work/research/2026-10-12/T333/tools/render.mjs` (WAV + peak per sound), demo page generator `demo.py`.
- Counting voices in a test: patch `AudioBufferSourceNode.prototype.start` as well as `AudioScheduledSourceNode.prototype.start`; the buffer source has its own `start`, so clips are invisible otherwise.
- Any periodic sound (a flicker every 5–14 s, eye blinks) keeps the context from napping; gate them on their element being on screen.
- Noise-based sounds vary ±2 dB per render: calibrate trims on the worst of several renders, keep 1–2 dB under the ceiling.
- The drop serves any file but `.html`/`.htm` as an attachment (T388); `<audio>` still plays attachment WAVs.

## T1414 additions (Tiny Epic Narrator torch landing blow, 2026-11-03)
- Third start point: `js/tracker/torch-sound.js` in the Tiny Epic Narrator clone (PR #40): a heavy impact made of layers (saturated sub glide, stone body, crack, 10 iron-plate modes, rattle, grit, procedural crypt IR through a ConvolverNode), 4 variants that never repeat in a row, ±1.5 semitone pitch. Offline render + per-hit analysis tools: `~/agents/discord-liaison/state/jobs/20261103T180938-1567239195993317479/tools/` (`render.mjs`, `an.py`, `mmax.sh`).
- Chrome's `DynamicsCompressorNode` adds its own makeup gain: with the output gain before it, peaks stayed at −0.3 dBFS whatever the gain; put the level gain after the compressor (measured 2026-11-03).
- `exponentialRampToValueAtTime(0.0001, t + d)` falls 78 dB in `d`: a "0.3 s" decay is audible for ~40 ms. Set decays about 3× longer than the sound you want.
- Calibrated against the soundtrack (explora −21 LUFS): the blow at −14 LUFS momentary, peak −1.8 dBFS, sits 4–9 LU above the music in its second.

## T1414 second pass (owner: "suena a notificación, no a golpe", 2026-11-03)
- Pure sine modes read as a chime whatever their ratios: the first blow had 59–93 % of its >400 Hz tail energy in narrow peaks. Final: CC0 recorded hits (Kenney Impact Sounds, `~/.local/share/motion-video/sfx/kenney-impact/`) pitched ×0.5–0.8 over a saturated sub, 3–22 %. Measure with `tonal.py` (`LO=400`), `envl.py`, `phone.sh` (4th-order high-pass 250 Hz, a phone speaker) in `~/agents/discord-liaison/state/jobs/20261103T182715-1567243635680878604/tools/`.
- Weight below 60 Hz is lost on phones: put the envelope after a hard tanh drive (a near-square thump keeps its 3rd/5th harmonics while it decays) and add a second thump at ~2.3× the sub.
- Kenney impact takes carry ~60 % of their energy below 60 Hz; pitched down it turns into infrasound that eats the compressor's headroom. High-pass them at 70 Hz before use and the bus at 32 Hz.
- A compressor with ratio 8 and 150 ms release pumped the tail back up (−5 dB at 200 ms); ratio 4 plus a tanh ceiling (0.94·tanh) after it gave −7 to −8 dB at 200 ms with peaks at −1.1 dBFS.
- The fleet git guard allows collab commits only from worktrees under `~/projects/collab/`: one made in a job folder is refused; `git worktree move` it there (2026-11-03).

## T1414 third pass (owner: combat "se siente súper vacío", 2026-11-03, PR #41)
- Fourth start point, data-driven: `combat-recipes.js` (cue → variants → steps: `take`/`thump`/`noise`/`swish`/`grit`, per-cue LEVEL dB), `sfx-kit.js` (bus + step runners), `combat-cues.js` (pure state→cue rules), `duck.js`. One concatenated CC0 MP3 (`build-combate.sh`), takes aligned by their loudest moment; Chrome trims the MP3 encoder delay, so offsets from the WAV match within 1 ms.
- A compressor threshold of −14 dB flattened the per-cue level trims; −6 dB kept them (measured with ebur128 momentary).
- Take choice alone moves a cue ±2 LU: measure levels as a seed sweep (`SEED=1..5`), not one render.
- Separate AudioContexts sum unbounded at the OS: music (peaks −3 dBFS) + torch blow + combat bus clipped 776 samples at +3.1 dBFS where a torch landing and an omen hit 150 ms apart. A `ducker(ac, gain, depth)` (music 0.5, torch blow 0.3) called with each cue's span cut it to 2 samples.
- Film with sound and a muted browser: stub the sound modules with Playwright `ctx.route` to log every call with its virtual time, then replay the log offline through the real modules on one `OfflineAudioContext` (`suspend(t)` per event, `globalThis.AudioContext` returning it), write float WAV, normalize, mux. Tools: `~/agents/discord-liaison/state/jobs/20261103T184609-1567248388091543614/tools/` (`film.mjs`, `replay.mjs`, `cuelevels.sh`).
- A hash-only `page.goto` does not reload: the old store saved over the seeded state. Use `page.reload()` after seeding `localStorage`.


## T1414 restore a legacy sample into a synth engine (Watchtower V4 «telaraña», 2026-11-09, PR #13)
- A request for "the sound the old version played" means the bytes it played: trace the call path (V3 `beep()` → `requestSound('notify')` → an MP3 data URI), not the synth named after the sound (the `thwip` synth was only its fallback). Copy the data URI into a module and pin it with a test that compares it to the old file.
- A −1.7 dBFS sample into a bus compressor at −16 dB threshold: trim 0.45 put it at −15.7 LUFS momentary next to the −16.0 sound it replaced (offline render, ebur128 max M); trim 0.5 was −15.1.
- Proving the sample (not the fallback) plays in the real page with a muted browser: hook `AudioBufferSourceNode.prototype.start` and log `buffer.duration`/`numberOfChannels` (0.624 s mono here) next to a wrapped `sfx.play` log.
- `decodeAudioData` started in the unlock gesture is async: a test checking "the gesture decodes" needs `await new Promise(r => setImmediate(r))` first.
