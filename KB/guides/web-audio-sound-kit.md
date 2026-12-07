# Add subtle UI sounds to a web page with procedural Web Audio (no samples, no speakers)

Index: subtle procedural UI sounds with Web Audio: graph, envelopes, ducking under TTS, levels, never on the speakers (T57); combat SFX recipes, music ducking, offline film audio (T1414); skill /ui-sound-design · triggers: sound, sound effects, combat sfx, game audio, effects, page sounds, audio, web audio, audiocontext, chime, click, whoosh, ui sound, duck, dbfs, mute, volume, offlineaudiocontext, autoplay · verified 2026-11-03
A page needs soft UI sound (taps, chimes, whooshes, beds that follow a live value) or game impacts: invoke `ui-sound-design`
and start from a kit below. A fixed spoken word or clip is not synthesis (`/kokoro-narration`).
Start points: `~/the-dark-eye/body/src/remote-www/sound.js` (UI kit), `~/projects/personal/sinners-day-web/mockups/neon-sin/js/sound.js`
(ES module, page + offline render), Tiny Epic Narrator `torch-sound.js` and `combat-recipes.js` (data-driven cues, PR #40/#41).

## Pitfalls
- Never play on the machine's speakers or TV: render with `OfflineAudioContext` or launch browsers with `--mute-audio`.
- Envelopes ramp up then `setTargetAtTime`; never a ramp to 0 or an instant step (clicks). `exponentialRampToValueAtTime(0.0001,
  t + d)` falls 78 dB in `d`, so a "0.3 s" decay is heard for ~40 ms: set decays ~3× longer.
- The owner's first verdict was "too quiet": measure at the default volume he hears (final: events −23 dBFS, beds ≈ −33).
- Noise and take choice move a cue ±2 dB/LU per render: calibrate on the worst of a seed sweep (`SEED=1..5`), 1–2 dB under the ceiling.
- Impacts (owner: "suena a notificación, no a golpe"): pure sine modes read as a chime whatever their ratios. Use recorded CC0
  takes (Kenney impacts) pitched ×0.5–0.8 over a saturated sub; high-pass takes at 70 Hz and the bus at 32 Hz.
- Phones lose < 60 Hz: put the envelope after a hard tanh drive and add a second thump at ~2.3× the sub.
- Chrome's `DynamicsCompressorNode` adds makeup gain: put the level gain after it. Ratio 8 with 150 ms release pumped the tail;
  ratio 4 plus a 0.94·tanh ceiling did not. A −14 dB threshold flattened per-cue trims; −6 dB kept them.
- Separate AudioContexts sum unbounded at the OS (+3.1 dBFS, 776 clipped samples): duck the music under each cue.
- Any periodic sound keeps the context from napping: gate it on its element being on screen.
- "The sound the old version played" means the bytes it played: trace the call path, not the synth named after it; pin with a test.
- Tests: patch `AudioBufferSourceNode.prototype.start` too (it has its own `start`); `decodeAudioData` in a gesture is async
  (`await new Promise(r => setImmediate(r))`); a hash-only `page.goto` does not reload, use `page.reload()` after seeding.
- Film with sound from a muted browser: stub the sound modules with Playwright `ctx.route` logging each call's virtual time,
  then replay the log offline through the real modules on one `OfflineAudioContext`.

Pointer: `~/.claude/skills/ui-sound-design/`.
