# UI sound recipes

Working vanilla implementations; each uses the `getAudioContext()` singleton below. Per-type ranges: `BOUNDS` in
`lint.mjs`. Under each recipe: tuning hints as parameter deltas, then named variations.

```javascript
let audioCtx = null;
function getAudioContext() {
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === 'suspended') audioCtx.resume();
  return audioCtx;
}
```

## Click {#click}

Noise burst through a bandpass.

```javascript
function playClick({ frequency = 2000, Q = 2, duration = 0.05, volume = 0.3 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const buffer = ctx.createBuffer(1, ctx.sampleRate * duration, ctx.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  const filter = ctx.createBiquadFilter();
  filter.type = 'bandpass';
  filter.frequency.value = frequency;
  filter.Q.value = Q;
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(volume, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  source.connect(filter);
  filter.connect(gain);
  gain.connect(ctx.destination);
  source.onended = () => [source, filter, gain].forEach(n => n.disconnect());
  source.start(now);
}
```

Softer: frequency 1000, volume 0.15, duration 0.08. Sharper: frequency 4000, Q 5, duration 0.03.
Variations: soft `{1200, Q 1, 0.06, 0.15}`; hard `{4000, Q 6, 0.03, 0.4}`; keyboard `{3500, Q 8, 0.025, 0.25}`.

## Toggle {#toggle}

Sine sweep: rising for on, falling for off.

```javascript
function playToggle(isOn, { duration = 0.12, volume = 0.25 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(isOn ? 500 : 700, now);
  osc.frequency.exponentialRampToValueAtTime(isOn ? 700 : 500, now + duration);
  gain.gain.setValueAtTime(volume, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.01);
}
```

More obvious: 300-900, 0.18 s. Subtler: 550-650, 0.08 s. Playful: triangle, slight frequency overshoot.
Variations: minimal 550-650, 0.08 s, volume 0.15; retro square 400-800, 0.1 s; smooth triangle 450-750, 0.15 s.

## Hover {#hover}

High sine, very fast fade, almost subliminal.

```javascript
function playHover({ frequency = 2400, duration = 0.06, volume = 0.08 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.value = frequency;
  gain.gain.setValueAtTime(0.001, now);
  gain.gain.exponentialRampToValueAtTime(volume, now + 0.01);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.01);
}
```

Warmer: 1800 Hz, triangle. Brighter: 3500 Hz. Glass: 3200 Hz, 0.08 s, volume 0.06.

## Success {#success}

Ascending major third (ratio 1.25).

```javascript
function playSuccess({ baseFreq = 523, interval = 1.25, noteDuration = 0.12, gap = 0.08, volume = 0.3 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  [0, 1].forEach(i => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    const t = now + i * (noteDuration + gap);
    osc.type = 'sine';
    osc.frequency.value = baseFreq * Math.pow(interval, i);
    gain.gain.setValueAtTime(volume, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + noteDuration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + noteDuration + 0.01);
  });
}
```

Triumphant: three notes x1, x1.25, x1.5. Gentler: triangle, volume 0.15, notes 0.18 s. Brighter: base 700, gap 0.05.
Variations: gentle ding, one triangle note 880 Hz 0.3 s volume 0.2; sparkle, 1047 Hz plus a +7 cent twin.

## Error {#error}

Descending sawtooth through a lowpass.

```javascript
function playError({ startFreq = 400, endFreq = 200, filterFreq = 1500, duration = 0.25, volume = 0.25 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const filter = ctx.createBiquadFilter();
  const gain = ctx.createGain();
  osc.type = 'sawtooth';
  osc.frequency.setValueAtTime(startFreq, now);
  osc.frequency.exponentialRampToValueAtTime(endFreq, now + duration);
  filter.type = 'lowpass';
  filter.frequency.value = filterFreq;
  filter.Q.value = 1;
  gain.gain.setValueAtTime(volume, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  osc.connect(filter);
  filter.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.01);
}
```

Less alarming: sine, volume 0.15. More urgent: start 500, wider sweep, 0.15 s. Harsher: filter 3000.
Variations: gentle sine 350-250 Hz 0.2 s; critical sawtooth 500-150 Hz filter 2500, two pulses 0.1 s apart;
validation triangle 300-220 Hz 0.15 s volume 0.12.

## Warning {#warning}

Mid-range double pulse: attention without the negativity of an error.

```javascript
function playWarning({ frequency = 600, pulseDuration = 0.08, gap = 0.08, volume = 0.25 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  [0, 1].forEach(i => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    const t = now + i * (pulseDuration + gap);
    osc.type = 'triangle';
    osc.frequency.value = frequency;
    gain.gain.setValueAtTime(volume, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + pulseDuration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + pulseDuration + 0.01);
  });
}
```

Softer: 450 Hz, sine, volume 0.15. Urgent: three pulses, gap 0.05, 750 Hz. Friendlier: sine, pulses and gap 0.12.

## Notification {#notification}

FM bell.

```javascript
function playNotification({ frequency = 880, modRatio = 1.4, modDepth = 1500, duration = 0.4, volume = 0.25 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const modulator = ctx.createOscillator();
  const modGain = ctx.createGain();
  modulator.frequency.value = frequency * modRatio;
  modGain.gain.setValueAtTime(modDepth, now);
  modGain.gain.exponentialRampToValueAtTime(0.001, now + duration * 0.8);
  const carrier = ctx.createOscillator();
  const carrierGain = ctx.createGain();
  carrier.frequency.value = frequency;
  carrierGain.gain.setValueAtTime(volume, now);
  carrierGain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  modulator.connect(modGain);
  modGain.connect(carrier.frequency);
  carrier.connect(carrierGain);
  carrierGain.connect(ctx.destination);
  [modulator, carrier].forEach(o => { o.start(now); o.stop(now + duration + 0.01); });
}
```

More bell: duration 0.6, modDepth 800. Electronic: modRatio 2.0, 0.25 s. Warmer: 660 Hz, modDepth 500.
Variations: chime, a second note at x1.5 after 0.2 s; soft bell `{660, 1.2, 500, 0.6, 0.15}`; alert ping
`{1100, 2.0, 2000, 0.2, 0.3}`.

## Whoosh {#whoosh}

Noise through a sweeping bandpass.

```javascript
function playWhoosh({ startFilterFreq = 500, endFilterFreq = 4000, duration = 0.2, Q = 1, volume = 0.2 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const buffer = ctx.createBuffer(1, ctx.sampleRate * duration, ctx.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  const filter = ctx.createBiquadFilter();
  filter.type = 'bandpass';
  filter.Q.value = Q;
  filter.frequency.setValueAtTime(startFilterFreq, now);
  filter.frequency.exponentialRampToValueAtTime(endFilterFreq, now + duration);
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(0.001, now);
  gain.gain.exponentialRampToValueAtTime(volume, now + duration * 0.3);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  source.connect(filter);
  filter.connect(gain);
  gain.connect(ctx.destination);
  source.onended = () => [source, filter, gain].forEach(n => n.disconnect());
  source.start(now);
}
```

Snappier: 0.1 s, wider range. Swooshier: Q 3, narrower band. Reverse (slide in): 4000 to 500. Heavier: 200-2000, longer.
Variations: quick swipe 0.1 s 1000-6000 volume 0.15; heavy 0.3 s 200-2000 Q 2.

## Pop {#pop}

Sine with a rapid pitch drop.

```javascript
function playPop({ startFreq = 1200, endFreq = 300, duration = 0.06, volume = 0.3 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(startFreq, now);
  osc.frequency.exponentialRampToValueAtTime(endFreq, now + duration);
  gain.gain.setValueAtTime(volume, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.01);
}
```

Bubblier: start 2000, 0.08 s. Thunkier: 600 to 100, 0.08 s. Snappier: 0.03 s, wider range.
Variations: bubble `{2000, 400, 0.08, 0.25}`; deep `{600, 100, 0.08, 0.35}`; light tap `{1500, 500, 0.04, 0.2}`.

## Sound library

One object over the recipes above, with mute and a master volume (a multiplier on each recipe's default, capped at 0.8).

```javascript
const DEFAULT_VOLUME = { click: 0.3, toggle: 0.25, hover: 0.08, success: 0.3, error: 0.25, warning: 0.25, notification: 0.25, whoosh: 0.2, pop: 0.3 };
const RECIPES = { click: playClick, toggle: playToggle, hover: playHover, success: playSuccess, error: playError, warning: playWarning, notification: playNotification, whoosh: playWhoosh, pop: playPop };

class UISoundLibrary {
  constructor() {
    this.enabled = true;
    this.masterVolume = 1;
    for (const [name, fn] of Object.entries(RECIPES)) {
      this[name] = (...args) => {
        if (!this.enabled) return;
        const opts = typeof args.at(-1) === 'object' ? args.pop() : {};
        const volume = Math.min((opts.volume ?? DEFAULT_VOLUME[name]) * this.masterVolume, 0.8);
        fn(...args, { ...opts, volume });
      };
    }
  }
  mute() { this.enabled = false; }
  unmute() { this.enabled = true; }
  setVolume(v) { this.masterVolume = Math.max(v, 0); }
}
// const sounds = new UISoundLibrary(); sounds.click(); sounds.toggle(true);
```
