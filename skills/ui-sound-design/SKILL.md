---
name: ui-sound-design
description: Programmatic UI sound design (Web Audio API, Tone.js). Use for click sounds, hover sounds, toggle feedback, notification chimes, success/error audio, whoosh effects or a UI sound library. Iterative describe-generate-listen-refine workflow in plain English.
license: MIT
metadata:
  author: dannyjpwilliams
  version: "1.0"
---

# UI Sound Design

Turn a plain-English sound description into working Web Audio code. MIT, dannyjpwilliams (`LICENSE`).

## Workflow: Describe, Generate, Listen, Refine (Review on request)

1. **Describe.** Ask only what is missing: trigger (click, hover, toggle, notification, transition, success, error),
   tone (satisfying, subtle, urgent, playful, professional), prominence, a reference ("like a bubble popping").
   A vague ask ("make a click sound"): use the recipe defaults and generate at once, no over-asking. A reference
   .wav/.mp3: run `node skills/ui-sound-design/tools/analyze-sound.mjs <file>` and follow `references/audio-file-references.md`.
2. **Generate.** Pick the category below, load its recipe from `references/sound-recipes.md`, apply the vocabulary
   bridge. A sound no recipe covers: compose from `references/web-audio-api.md`. Tone.js prototype: `references/tone-js.md`.
   Run `node skills/ui-sound-design/lint.mjs <file>` on the result.
3. **Listen.** Default output: adapt `assets/sound-preview.html` (singleton context, gesture resume, play feedback,
   WAV download). Sound functions take `(ctx, dest)` with fallback defaults, and each needs an entry in its
   `durations` map. Otherwise an ES module, a React hook or the `UISoundLibrary` in `sound-recipes.md`, as asked.
4. **Refine.** "I like it but..." = tweak 1-2 parameters; "completely wrong" = another recipe; "more like X" = match
   what makes X distinctive.
5. **Review** only when asked to review, audit or check sound code: `lint.mjs` first, then `references/audio-rules.md`.

## Vocabulary bridge

| User says | Change | Example |
|-----------|--------|---------|
| Brighter | raise frequency or cutoff | cutoff 1500 -> 3000 Hz |
| Warmer | lower cutoff, sine/triangle | sawtooth -> sine, cutoff 3000 -> 1200 |
| Darker | lower frequency, fewer highs | lowpass 800 Hz |
| Snappier | shorter attack and decay | decay 0.15 -> 0.05 s |
| Softer | quieter, slower attack | volume 0.3 -> 0.15, attack 0 -> 0.01 s |
| Louder | raise volume | 0.2 -> 0.4 |
| Fuller, richer | layer oscillators, detune | second osc +7 cents |
| Thinner | one sine, raise highpass | highpass 500 Hz |
| More metallic | FM, inharmonic ratio | mod ratio 1.4, more depth |
| More organic | noise, slight randomness | filtered noise burst |
| Shorter, crisper | shorter | 0.15 -> 0.06 s |
| Longer | longer, sustain | 0.1 -> 0.3 s |
| More playful | higher pitch, overshoot | +200 Hz |
| More professional | quiet, clean, short | sine, low volume |
| Retro, 8-bit | square, note frequencies | square wave |
| Bubbly | fast pitch drop, sine | start 2000 Hz, quick drop |

## Categories

| Category | Trigger | Character |
|----------|---------|-----------|
| Click | press, tap | noise burst, bandpass |
| Toggle | switch | pitch sweep, direction = state |
| Hover | mouse enter | nearly subliminal |
| Success | task done, save | ascending major third |
| Error | validation fail | descending, buzzy |
| Warning | caution | double pulse, mid-range |
| Notification | message, alert | FM bell |
| Whoosh | transition, slide | filtered noise sweep |
| Pop | add item, appear | sine pitch drop |

Default volume 0.3; err on the quiet side: UI sounds complement, never dominate.
