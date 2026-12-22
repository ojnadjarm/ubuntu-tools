---
name: ui-sound-design
description: Programmatic UI sound design in the browser. Use for click sounds, hover sounds, toggle feedback, notification chimes, success/error audio, whoosh effects, a UI sound library.
license: MIT
metadata:
  author: dannyjpwilliams
  version: "1.0"
---

# ui-sound-design

- Recipes per kind of sound: `references/sound-recipes.md`. His own projects to start from, and what he said about them:
  `references/his-projects.md`.
- `node lint.mjs <file>` finds clicks, wrong levels and context mistakes. `node tools/analyze-sound.mjs <wav|mp3>` describes a reference
  sound (then `references/audio-file-references.md`).
- `assets/sound-preview.html` lets him listen: sound functions take `(ctx, dest)`, and each needs an entry in its `durations` map.
- A review of sound code: `lint.mjs` first, then `references/audio-rules.md`. Raw API and Tone.js notes: `references/web-audio-api.md`, `tone-js.md`.
- Quiet, but check at the volume he hears: his first verdict was "too quiet".

MIT, dannyjpwilliams (`LICENSE`).
