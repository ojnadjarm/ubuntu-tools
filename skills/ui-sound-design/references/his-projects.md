# Sound in his projects: where to start and what went wrong

Start from `~/the-dark-eye/body/src/remote-www/sound.js` (UI kit), `~/projects/personal/sinners-day-web/mockups/neon-sin/js/sound.js`
(ES module, page and offline render), or Tiny Epic Narrator `torch-sound.js` and `combat-recipes.js` (cues as data).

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
- Film with sound from a muted browser: stub the sound modules with Playwright `ctx.route` logging each call's virtual time,
  then replay the log offline through the real modules on one `OfflineAudioContext`.
