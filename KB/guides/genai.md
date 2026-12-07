# Ask for AI concept art on the owner's Google plan (genai, Antigravity CLI)

Index: `genai ask --ticket T<n> --need "<what>" [--n 1..4] [--ref img]`: concept images through Google's Antigravity CLI (agy -p) on the owner's Google AI Pro plan, no key, no dollars; flock one ask at a time; ~/drop/T<n>/concept/<id>-<k>.png + <id>.md ("CONCEPT, not an asset"); exit 3 quota, 5 agy missing or not signed in; `genai doctor` (T2006) · triggers: genai, concept art, AI image, image generation, antigravity, agy, google image, gemini image, nano banana, google ai pro, concept image · skill: CLI genai · verified 2026-12-01

A generated image is a concept, never the delivered asset: delivered art is still made by code (/code-hero-render,
/char3d, /pixel-avatar, SVG, Blender by script). Not for video, voice or music. Paid path: `concept-img`.
Exit codes and the owner's sign-in steps: `genai --help` (printed on exit 5).

## Pitfalls (measured)
- `run_agy` was written from third-party sources (no agy here on 2026-11-27): flags, headless image saving without an
  approval prompt, image location, 429 and sign-in texts. Re-check with `agy --help` and one real ask after sign-in.
- Image quota is small (a few per window); agy answers it as exit 0 with the 429 text in `response`. A 429 is exit 3:
  wait for the reset, never retry in a loop. `genai doctor` spends a little quota (one-word text prompt).
- `agy -p` can hang or drop stdout without a TTY (reported upstream); `genai` gives it 600 s.
- agy 1.5.18+ draws only through its `image-generator` subagent: forbidding all subagents made every ask exit 1 (T2189).
- Never read, copy or print agy's token file; no proxy reuses its login outside agy.

Code and tests: `bin/genai`, `bin/tests/genai.test.sh`.
