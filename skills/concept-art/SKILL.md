---
name: concept-art
description: An AI concept image to aim at, never the delivered asset. Use for concept art, concept image, AI image, generate a concept, mood board, reference image.
allowed-tools: Bash(concept-img:*), Bash(genai:*), Bash(secret:*), Bash(drop-link:*)
---

# concept-art

```bash
genai ask --ticket T<n> --need "<what it shows>"          # free, on his Google plan; about 5 images, then wait for the printed reset
concept-img --asked "<his words>" --model bytedance-seed/seedream-5-0-flash --prompt-file p.txt --out <png>   # paid, about 0.018 USD
```

- Only when his own words ask for an AI, generated or concept image. "Draw", "design" or "make" means by code.
- The image is a target for mood, palette and density. What he gets is still made by code.
- His files, names, accounts and screenshots of his apps never go to an image service.
- The paid way needs the brief's line `AI image grant: "<his words>"`; without it the tool refuses. On HTTP 402 use the free way or
  seedream, never add credits. `google/gemini-3-pro-image` is the better one (about 0.135 USD). One call at a time, or the count is wrong.
- `--ref img.png` keeps a series on the same character. For a true side view ask for a "strict orthographic 90-degree profile".
- Never read, copy or print the token file of `agy` (the program behind `genai`).
- Copy the chosen image to `~/agent-work/evidence/T<n>/` with its model, cost and prompt: the drop is cleaned.
