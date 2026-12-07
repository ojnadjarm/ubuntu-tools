# Web Audio building blocks

For sounds no recipe covers. Rules: `audio-rules.md`; API: MDN Web Audio.

```javascript
// One context for the app; first call inside a user gesture.
let audioCtx = null;
function getAudioContext() {
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === 'suspended') audioCtx.resume();
  return audioCtx;
}

function createNoiseBuffer(duration = 1) {
  const ctx = getAudioContext();
  const buffer = ctx.createBuffer(1, ctx.sampleRate * duration, ctx.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  return buffer;
}

// FM bell: the modulator drives the carrier's frequency.
function playBellTone(frequency = 880, duration = 0.6) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const modulator = ctx.createOscillator();
  const modGain = ctx.createGain();
  modulator.frequency.value = frequency * 1.4;
  modGain.gain.setValueAtTime(frequency * 2, now);
  modGain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  const carrier = ctx.createOscillator();
  const carrierGain = ctx.createGain();
  carrier.frequency.value = frequency;
  carrierGain.gain.setValueAtTime(0.3, now);
  carrierGain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  modulator.connect(modGain);
  modGain.connect(carrier.frequency);
  carrier.connect(carrierGain);
  carrierGain.connect(ctx.destination);
  [modulator, carrier].forEach(o => { o.start(now); o.stop(now + duration + 0.01); });
}

// Layered tone: fundamental, +7 cents for warmth, octave at 0.3 for brightness.
function playRichTone(frequency, duration = 0.3) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const master = ctx.createGain();
  master.gain.setValueAtTime(0.3, now);
  master.gain.exponentialRampToValueAtTime(0.001, now + duration);
  master.connect(ctx.destination);
  const layers = [[1, 0, 1], [1, 7, 1], [2, 0, 0.3]].map(([mult, detune, level]) => {
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.frequency.value = frequency * mult;
    osc.detune.value = detune;
    g.gain.value = level;
    osc.connect(g);
    g.connect(master);
    return osc;
  });
  layers.forEach(o => { o.start(now); o.stop(now + duration + 0.01); });
}
```

| Waveform | Character | For |
|----------|-----------|-----|
| sine | pure | hover, gentle notifications |
| square | hollow, retro | toggles, 8-bit, alerts |
| sawtooth | bright, harsh | errors, warnings |
| triangle | soft, mellow | soft clicks, confirmations |

| Filter | Range | For |
|--------|-------|-----|
| lowpass | 200-5000 Hz | warm, muffled |
| highpass | 200-2000 Hz | thin, airy |
| bandpass | 500-4000 Hz | focused clicks |

- Sweeps: rising = positive (success, toggle on), falling = negative (error, dismiss).
- Detune: 3-7 cents warmth, 10-25 thickening, 50+ dissonant (errors).
- FM ratio: integer = harmonic; non-integer (1.4, 2.76) = bell, metallic. More depth = brighter; decaying depth = bright to pure.
- A gain change during playback: `setValueAtTime(current)` then a ramp; assigning `gain.value` clicks.
