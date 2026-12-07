# Narrate with local Kokoro TTS, word timings and a cue sheet that drives the animation

Index: offline Kokoro af_heart narration with {cue} marks, word timings, cues.json and −16 LUFS Opus/AAC clips; Spanish via --engine edge (es-ES-AlvaroNeural, needs network); audio clock drives the animation; skill /kokoro-narration (T65, T1428) · triggers: spanish, espanol, español, castellano, voz, edge, edge-tts, alvaro, narration, narrate, voice-over, voiceover, tts, text to speech, kokoro, af_heart, word timings, timestamps, cue sheet, cues.json, lip sync, audio clock, loudnorm, lufs, opus, forced alignment, explainer, narrated explainer, word-synced, synced, sync, word sync, captions, subtitles, lesson, tutorial, web page, bitrate, audio budget · verified 2026-10-29
Not for: the Eye's live voice (sherpa-onnx int8 in `~/the-dark-eye`), pronunciation clips (`dashboard/src/tts-gen.js`).

## Pitfalls
- `{cue}` fires on the **next word**: `"{input}Each one is called an input."` fires on "Each". Write `an {input}input.` to hit the word.
- Cue on word starts: Kokoro starts sit 61 ms early vs a forced aligner (the renderer adds +40 ms); word ends jitter ~110 ms. Edge starts take the same bias.
- ailearning: never copy a whole render folder into `public/bundles/` (its `cues.json` held stale `skip`, `t0`); `tools/narrate.sh <slug> <clip…>`
  merges only the named clips. Units rendered at 64/96k (02-layers, 03-loss): `NARRATION_KBPS=default tools/narrate.sh 02-layers <clip>`.
- Never lower the bitrate to fit a budget the owner did not set: an agent-set 3 MB cap pushed U01 to ~22 kbps and he removed it
  ("take out the cap, don't redo anything"). Only the first chapter keeps 600 kB.
- Fresh machine: run once with `HF_HUB_OFFLINE=0` to fetch the model; the renderer is offline by default.
- Ship fp32 `kokoro` only: the Eye's int8 sherpa-onnx scored UTMOSv2 2.26 vs 3.55, ran slower (RTF 1.6 vs 0.8), and Parakeet timings sit on an 80 ms grid.
- Speed 0.92 suits `af_heart` (UTMOSv2 3.87 → 3.96) but hurt `am_michael` (3.75 → 3.54): tune per voice; 0.92 is untested for Alvaro (proof used 1.0).
- A non-Kokoro voice needs an ASR gate (T65 `score.py`): autoregressive models drop words silently (Orpheus WER 4.4 %); the renderer checks only the word count.
- Spanish: Kokoro `ef_dora` sounds worse and gives 0 word timings. edge-tts is Microsoft's unofficial endpoint (no key, no SLA, needs network);
  the paid fallback is Azure Speech, same voice (~$0.014/min). Rejected: Qwen3-TTS local (RTF 11–29), OpenRouter `gpt-audio` (answers the line, no word timings).
- Other models on this CPU: F5-TTS RTF ≈ 56, Dia did not finish a line in 28 min. Licences rule out Piper lessac, XTTS-v2 and F5 on a public site.
- Mix: no music bed under explanation, background ≥ 20 dB under speech, earcons ≤ 350 ms and one per concept, 0.4–0.8 s of silence after a new term.

Pointer: `~/.claude/skills/kokoro-narration/` (scores: `~/agent-work/research/2026-09-23/T65/tts/table.md`)
