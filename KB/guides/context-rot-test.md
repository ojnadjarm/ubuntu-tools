# Context-rot test: our own long-context recall curve for a Claude model

Index: our own long-context recall curve for a Claude model (8 facts + join in agent-session filler, 32k-970k, headless claude -p) and the compaction limit it supports (T129, T142); skill /context-rot · triggers: context rot, long context, needle, niah, recall, compaction, compaction limit, autoCompactWindow, 1m context, where does quality drop, ctxrot, new model check · verified 2026-10-20

Ticket: T129, T142, T144-T146 · Last verified: 2026-10-20 (T846 `ctxrot --help`, paths); 2026-09-29 a 28-trial run

## When to use
Not for general benchmark scores (public leaderboards) or multi-step reasoning quality.

## The path we took
Chroma `context-rot` build/insert plus RULER's multi-needle idea over our own agent-session filler with a join question;
neither ships that. No API key here, so the model port is headless `claude -p`.

## Exact commands
```bash
OUT=~/agent-work/research/$(date +%F)/TNNN
python3 ~/.claude/skills/context-rot/selftest.py ~/agent-work/research/2026-09-27/T129/corpus.jsonl   # offline, 0.1 s
ctxrot run $OUT --lengths 32000,128000,200000,300000 [--hard | --updates 6]
ctxrot report $OUT                                              # results.md + page/data.json
```

## Pitfalls (measured)
- 1M is not a usable target: token targeting overshoots ~1.5 %, so 970k is the largest that fits.
- A trial can take 2 API calls and double its input (800k hard → 1.63M tokens); `report` drops rows ≥ 1.5x target from the mean.
- The runner resumes by (mode, length, seed): changing `haystack.py` does not invalidate old rows. Keep a changed variant under
  its own mode name (T129: old-code 800k joins 1/3 vs 3/3 on current code).
- Opus 5.5 saturates it (63/63 at 32k-970k): a flat curve means no retrieval drop, not no reasoning drop. Use stress16 at effort low (control 74 %).
- Prompt arms (T144, T146) were all within noise (1 SE ≈ 9.5 points); quote-first trips a `reasoning_extraction` classifier (6/7 at 800k).
- Sonnet 5.5 `[1m]` stress16: 76 % at 500k, 72 % at 800k, 13 points under Opus 5.5 low.
- 6 parallel 500k/800k runs hit the plan's session limit (429) after 10 calls; a 429 is not a model call, keep it out of a call cap.
  Match `api_error_status":429`: a bare `"429" in err` matches `duration_ms`.
- Cost: ~$0.8 per 100k input tokens uncached; 28 trials took 10 min and $130 list price. 970k: 14.4 s a call.

## Links
- Code: `~/.claude/skills/context-rot/`, CLI `~/agents/bin/ctxrot`; results `~/agent-work/research/2026-09-27/T129/results.md`
