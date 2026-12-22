---
name: kokoro-narration
description: Narration with Kokoro TTS (English) or edge-tts (Spanish), with word timings. Use for narrated explainers, voice-over, TTS clips, word timestamps, cues, audio-driven animation timelines.
allowed-tools: Bash(~/.local/opt/kokoro/bin/python:*)
---

# kokoro-narration

A script with `{cue}` marks becomes clips and `cues.json`.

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
- `{name}` fires on the next word: write `an {input}input.` to hit "input". `{input}.` drops the word from the audio, and a sentence of
  one marked word stops the render: join it to a longer one.
- A sentence that ends in `|` gets a 0.65 s pause (after a new term), else 0.30 s.
- Output: `<out>/audio/<id>.opus` and `.m4a` at -16 LUFS, `<out>/cues.json`, raw WAVs in `<out>.raw/`. Render to `content/.render/<id>`,
  never into `public/`.
- ailearning: `tools/narrate.sh <slug> <clip>` in its repo merges only the clips you name. Never copy a whole render folder there: it can
  hold old clips. `NARRATION_KBPS=default` for the units made at 64/96k.
- The default bitrates are his. Do not invent a size budget: he took one out ("take out the cap, don't redo anything").
- `WARN word count` on stderr: Kokoro split a word differently (`U.S.`, `5.50`); the marks still land.
- English voice `af_heart` at speed 0.92 won the listening scores (`~/agent-work/research/2026-09-23/T65/tts/table.md`); another voice needs its
  own speed.
- Spanish: `--engine edge` with `"voice": "es"` (Alvaro, his pick). It uses the network and Microsoft's unofficial endpoint. Kokoro has no
  Spanish word timings.
- Animation follows the audio clock, `ctx.currentTime - ctx.outputLatency`, never `setTimeout`. Example:
  `~/agent-work/research/2026-09-23/T65/mockups/atelier/src/core/clock.ts`.
- No music under an explanation; background sound at least 20 dB under the voice, short sounds up to 350 ms, one per idea.
- A new machine: run once with `HF_HUB_OFFLINE=0` to fetch the model.
