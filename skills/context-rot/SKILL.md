---
name: context-rot
description: Measure a Claude model's context-rot curve (recall vs context size). Use for context rot, long-context test, needle test, where does quality drop, compaction limit, a new model.
allowed-tools: Bash(ctxrot:*), Bash(~/agents/bin/ctxrot:*)
---

# context-rot: how recall falls as the context grows, for a new model

```bash
OUT=~/agent-work/research/$(date +%F)/TNNN
ctxrot corpus $OUT                                   # snapshot filler from ~/agents KB/briefs/research/bin + skills (secret filter)
ctxrot run $OUT --lengths 32000,128000,200000,300000 # plain test, seeds 1,2,3; resumable, appends to results.json
ctxrot run $OUT --lengths 32000,128000,200000,300000 --hard   # superseded values + twin entities, facts buried in tool output
ctxrot run $OUT --lengths 32000,500000,970000 --updates 6   # stress6: six superseded values per fact; 970k = largest that fits 1M
ctxrot report $OUT                                   # results.md auto block + page/ (index.html from page.html, data.json)
mkdir -p "$OUT/drop" && cp -rT "$OUT/page" "$OUT/drop/context-rot" && ~/agents/bin/drop-link "$OUT/drop/context-rot" tNNN   # folder name = link name
python3 ~/.claude/skills/context-rot/selftest.py $OUT/corpus.jsonl   # offline oracle: plumbing, token targeting, spread
```

Results so far: `~/agent-work/research/2026-09-27/T129/results.md`.

## Before you start

- A trial can take 2 API calls and double its input (800k hard → 1.63M tokens); `report` drops rows ≥ 1.5x target from the mean.
- Opus 5.5 saturates it (63/63 at 32k-970k): flat means no retrieval drop, not no reasoning drop. Use stress16 at effort low (control 74 %).
- Prompt arms (T144, T146) were within noise (1 SE ≈ 9.5 points); quote-first trips a `reasoning_extraction` classifier (6/7 at 800k).
- Sonnet 5.5 `[1m]` stress16: 76 % at 500k, 72 % at 800k, 13 points under Opus 5.5 low.
- 6 parallel 500k/800k runs hit the plan's 429 after 10 calls; a 429 is not a model call, keep it out of a call cap.
  Match `api_error_status":429`: a bare `"429" in err` matches `duration_ms`.
- Cost: ~$0.8 per 100k input tokens uncached; 28 trials took 10 min and $130 list price; 970k: 14.4 s a call.
