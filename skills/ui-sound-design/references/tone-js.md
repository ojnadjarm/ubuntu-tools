# Tone.js for UI sounds

Tone.js to prototype; vanilla Web Audio to ship (`sound-recipes.md` is already vanilla). API: tonejs.github.io.
Start audio from a gesture: `await Tone.start()` in a click handler.

| Sound | Synth and settings | Trigger | Volume |
|-------|--------------------|---------|--------|
| Click | `NoiseSynth` white, env a 0.001 d 0.05 s 0 | `'16n'` | -20 dB |
| Toggle | `Synth` sine, env a 0.01 d 0.1 s 0 r 0.05 | on `C5`, off `G4`, `'16n'` | -18 |
| Success | `Synth` sine, env a 0.01 d 0.15 s 0 r 0.1 | `C5` then `E5` at +0.15 s (triumph: + `G5` at +0.24) | -16 |
| Error | `Synth` sawtooth into `Filter(1500, 'lowpass')`, d 0.2 | `E3`, `'8n'` | -18 |
| Notification | `MetalSynth` 880 Hz, harmonicity 1.4, modulationIndex 8, resonance 3000, octaves 0.5, d 0.4 | `'16n'` (chime: again at 1320 Hz, +0.2 s) | -22 |
| Whoosh | `NoiseSynth` a 0.05 d 0.15 into `AutoFilter` 8 Hz, base 500, 4 octaves, `.start()` | `'8n'` | -20 |
| Pop | `MembraneSynth` sine, pitchDecay 0.03, octaves 4, d 0.06 | `C4`, `'32n'` | -16 |

Variations: click softer -26 dB d 0.08, sharper pink d 0.03 + highpass 2000 Hz; pop bubble octaves 6 pitchDecay
0.05 at `C5`, thunk octaves 2 pitchDecay 0.08 at `C2`. `PluckSynth` for organic feedback.

Effects stay subtle: reverb decay 0.3-1.0, wet 0.1-0.25; no delay on clicks or hovers.

Volume in dB: -30 hover, -24 subtle, -18 standard, -12 notifications, -6 rare important alerts.

| Tone.js | Vanilla |
|---------|---------|
| `Synth` | oscillator + gain envelope |
| `NoiseSynth` | noise BufferSource + gain |
| `MembraneSynth` | oscillator with exponential frequency drop |
| `MetalSynth` | FM (modulator into carrier frequency) |
| `Reverb` | `createConvolver()` with an impulse response |
| `Tone.now()` | `ctx.currentTime` |
| dB | `Math.pow(10, dB / 20)` |
