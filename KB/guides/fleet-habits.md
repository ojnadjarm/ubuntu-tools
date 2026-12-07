# Fleet habits: the contract lines that left the always-loaded AGENTS.md (T2426)

Index: the work habits of the fleet contract that no longer load in every session (T2375 ablation: the larger root did not beat the minimal one by 2 points): harness context, pc status, text before pixels, diagnosis before change, read back, guides first, model-route, memory note, frozen tests · triggers: fleet contract, AGENTS.md, know the machine, harness context, pc status, screenshot, text before pixels, diagnosis, fix it, read back, verify, guides first, model-route, memory note, existing tests frozen, fleet habits · verified 2026-12-07

Not for: the hard limits (AGENTS.md §0, §2-§5, the refusal paragraph) and the lines kept there; the rule per line: `~/agent-work/plans/T2375/PRUNE.md`.

## 1. Know the machine
- No machine line from the spawn hook: run `harness context --worker` (≤ 750 B).
- `pc status` before stating or deciding on machine state; ask the owner only what no tool can read.
- Text before pixels: a screenshot only when text cannot answer.

## 3. Act, then verify
- A question gets a diagnosis (read, cite, dry-run); a change waits for "fix it" or a brief. A bug met during
  work is fixed at once.
- Read every action back; report only what you verified.
- Guides and skills first: `guide <words>`; load the skill it names.
- Model by task class: `model-route --table`.
- `memory note "<lesson>"` when he corrected you, stated a preference, a decision was taken, or a pitfall cost
  over 10 minutes.
- Existing tests are frozen: a changed one gets a note (`guide test-changes`), never a weakened, skipped or
  deleted assertion.

Pointer: `~/agents/AGENTS.md` (what still loads), `~/agent-work/plans/T2375/SCORECARD.md` (the result).
