# Audio rules: review checklist

Run `node skills/ui-sound-design/lint.mjs <file>` first: it catches `gain-no-zero-target`, `volume-max-0.8`,
`context-singleton` and `bounds-per-type` (duration, volume, Q per sound type: `BOUNDS` in `lint.mjs`). Check the
rest by reading.

## Critical
- `context-resume-suspended`: call `ctx.resume()` when `ctx.state === 'suspended'`; the context starts suspended before a user gesture.
- `node-cleanup`: oscillators auto-disconnect after `stop()`; a BufferSource does not: disconnect the whole chain in `source.onended`.
- `gain-set-before-ramp`: `setValueAtTime()` before any ramp, or the ramp start is undefined.

## High
- `exponential-over-linear`: exponential ramps for volume and frequency; linear only under 50 ms.
- `scheduling-capture-once`: `const now = ctx.currentTime` once per sound; derive every time from `now`.
- `stop-after-envelope`: `osc.stop(now + duration + 0.01)`; stopping at the envelope end clicks.
- `noise-for-percussion` / `oscillator-for-tonal`: filtered noise for clicks and whooshes, oscillators for pitched sounds.
- `filter-for-character`: a bandpass on noise focuses a click; a lowpass tames a sawtooth. Q above 15 rings.

## Per type (beyond `BOUNDS`)

| Type | Attack | Key constraint |
|------|--------|----------------|
| Click | 0 | noise source, not oscillator |
| Toggle | 0 | sweep direction = state |
| Hover | 5-15 ms | subliminal |
| Success | 0 | ascending interval |
| Error | 0 | descending pitch, dark timbre |
| Warning | 0 | double pulse |
| Notification | 0 | FM bell; filter rarely needed |
| Whoosh | - | noise + filter frequency sweep |
| Pop | 0 | rapid pitch drop, sine |

## Review output
One line per finding: `file:line — [rule-id] description`; then pass/fail counts per priority; then the fixed code,
grouped by file.
