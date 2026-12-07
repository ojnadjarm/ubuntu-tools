---
name: kokoro-narration
description: Narration with local Kokoro TTS (af_heart, English) or edge-tts (es-ES-AlvaroNeural, Spanish). Use for narrated explainers, voice-over, TTS clips with word timestamps, audio-driven animation timelines. Gives word timings, {cue} marks, cues.json and -16 LUFS Opus/AAC clips.
allowed-tools: Bash(~/.local/opt/kokoro/bin/python:*)
---

Triggers: cue sheet, sync to the spoken word.

# kokoro-narration: script with {cue} marks → clips + cues.json

```bash
PY=~/.local/opt/kokoro/bin/python   # uv venv: kokoro 0.9.4, torch 2.14 CPU
$PY ~/.claude/skills/kokoro-narration/render_narration.py unit.json content/.render/a01        # all clips
$PY ~/.claude/skills/kokoro-narration/render_narration.py unit.json content/.render/a01 w2 d1  # re-render only these
```

`unit.json` (real example: `~/agent-work/research/2026-09-23/T65/mockups/atelier/content/a01.unit.json`):
```json
{ "voice": { "engine": "kokoro-82M-fp32", "voice": "af_heart", "speed": 0.92 },
  "clips": [ { "id": "w1", "sentences": ["{tubes}Two numbers go in on the left.", "Each one is called an {input}input.|"] } ] }
```
- `{name}` marks the start of the next word (+40 ms bias): put it right before the word the visual must land on.
- A sentence ending in `|` gets a 0.65 s pause (after a new term), else 0.30 s.
- Output: `<out>/audio/<id>.opus` + `.m4a` (-16 LUFS), `<out>/cues.json`; raw WAVs in `<out>.raw/` beside `<out>`. Never render into `public/`:
  render to `content/.render/<id>` and copy `cues.json` + `audio/`.
- Site (ailearning): `KOKORO_PY=$PY KOKORO_RENDER=~/.claude/skills/kokoro-narration/render_narration.py tools/narrate.sh 01-neuron c4c`
  merges only the named clips into `public/bundles/<slug>/`. Never copy the whole render folder there: it can hold stale clips.
- Bitrate: Opus 64k + AAC 96k, or `NARRATION_KBPS=24` (the ailearning default; `NARRATION_KBPS=default` names 64/96k). Never lower the
  bitrate to fit a budget the owner did not set (2026-09-26); the site caps only the first chapter (600 kB per format).
- stderr `WARN word count`: Kokoro tokenised differently (`U.S.`, `5.50`); marks still land, placed by text position.
- Spanish: `--engine edge` with `"voice": "es"` (`es-ES-AlvaroNeural`, owner's pick); Kokoro `ef_dora` has no Spanish word timings.
  Edge uses Microsoft's unofficial read-aloud endpoint (network, may break); paid fallback: Azure Speech, same voice.
- Runtime: one `AudioContext`, clock = `ctx.currentTime - ctx.outputLatency`; never drive animation from `setTimeout`.
  Reference: `T65/mockups/atelier/src/core/clock.ts`, `src/audio/voice.ts`.

Guide (voices, scores): `~/agents/KB/guides/kokoro-narration-word-timings.md`.
