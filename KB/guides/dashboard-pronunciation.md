# Dashboard Voice page: drill prompts, reference wavs, the error floor
Words: pronunciation, drill progress, voice-progress, floor.json, drill prompt, voice_prompts, reference wav, transcribe, parakeet, wer

Not for narration (`/kokoro-narration`). The floor is the machine's own error rate on Kokoro's reference audio; his error is the raw one minus the
floor.

```bash
cd ~/agents/dashboard
node src/floor.js           # after a new or edited drill prompt: only what changed; --force does all
voice-progress [--json]     # errors per 100 target words per pattern, against the first week
```

- Prompts are in `voice_prompts.json`. Only `group: drill` ones have a floor; an edited prompt has none until `floor.js` runs.
- `transcribe.js` loads a 1.1 GB model, so the dashboard keeps one process: about 7 s for the first clip, 2 s after.
