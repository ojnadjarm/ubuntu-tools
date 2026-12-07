---
name: concept-art
description: Get an AI concept image to aim at (mood, palette, density) - OpenRouter via `concept-img` (paid, capped) or `genai ask` (Google plan, free). Use for "concept art", "concept image", "AI image", "generate a concept", "mood board", "reference image". Never the delivered asset.
allowed-tools: Bash(concept-img:*), Bash(genai:*), Bash(secret:*), Bash(drop-link:*)
---

Triggers: openrouter, seedream, gemini image, image model, look to aim at.

# concept-art: an AI concept image, never the asset

- A concept is a target for mood, palette and density; the delivered art is still made by code. A project whose rules
  say "assets drawn in code" keeps that rule.
- Only when the requester's own words ask for an AI, generated or concept image; "draw / design / make" = by code.
- Never send his files or private data (names, accounts, screenshots of his apps) to an image service.
- Route 1, paid: `concept-img --asked "<quote>" --model <m> --prompt-file p.txt --out <png>`, see `--help` (lease from the brief's `AI image grant: "<quote>"` line, never asked yourself).
  Start with `bytedance-seed/seedream-5-0-flash` (about 0.018 USD at 2K); `google/gemini-3-pro-image` (about 0.135 USD)
  on HTTP 402: fall back to seedream or route 2, never add credits. `--ref img.png` keeps a series on-model.
- Route 2, free: `genai ask --ticket T<n> --need "<what it shows>"`, see `genai --help` (about 5 images per quota window; on exit 3 wait for the printed reset, never loop).

## The prompt
One paragraph: subject and purpose; what makes it unlike the default take; medium, lighting, framing; palette (3-5
named colours) and mood; format; end with "original composition, not a copy of any existing artwork; no text, no
logo, no watermark".

Copy the chosen image to `~/agent-work/evidence/T<n>/` (the drop is cleaned); report model, cost and prompt beside it.
