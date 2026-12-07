# Dashboard Voice page: drill prompts, reference wavs, the error floor

Index: dashboard Voice page: drill prompts in voice_prompts.json, Kokoro reference wavs (node src/tts-gen.js [--force]), machine error floor (node src/floor.js → state/floor.json), transcribe.js Parakeet decode, drill progress trend (voice-progress [--json]) (T30) · triggers: pronunciation, progress, drill progress, how are the drills going, voice-progress, floor, floor.json, floor missing, floor stale, drill prompt, prompts, voice_prompts, tts, tts-gen, reference wav, kokoro, transcribe, parakeet, wer, voice page · verified 2026-10-20

Ticket: T30 · Last verified: 2026-10-20 (code read, floor.json counted against voice_prompts.json)

## When to use
Not for narration audio: skill `/kokoro-narration`. The floor is the machine's own WER on Kokoro reference audio; his WER = raw minus floor.

## Exact commands
```bash
cd ~/agents/dashboard
node src/floor.js           # after a new or edited drill prompt: only new or changed prompts decoded
node src/floor.js --force   # every wav remade, every drill decoded
voice-progress [--json]     # errors per 100 target words per pattern vs the week-0 baseline
```

## Pitfalls (measured)
- floor.json covers `group: drill` prompts only (30 of 90 on 2026-10-15); the rest always score raw.
- Changing a drill prompt's text drops its floor (stale) until `node src/floor.js` runs again.
- A wav with no entry in `state/tts/texts.json` is remade, so the first run after 2026-10-17 remakes every wav.
- transcribe.js loads a ~1.1 GB model: the dashboard keeps one `--serve` process (MemoryMax=2G), 7.6 s first clip, 2.4 s after.
