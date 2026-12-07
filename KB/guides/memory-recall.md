# Memory recall: the trigger network that hints memories on every prompt (memory-recall)

Index: the trigger network over the memories (T1624, design N1 Constellation): every prompt lights cue concepts, activation spreads, at most 3 hints `^id · place · gist · why` or nothing; `memory recall --explain`, `memory show <id>`, `memory check --recall` ship gate vs the control arm, nightly fold learns from opens, Sunday `recall:` digest, kill switch `MEMORY_RECALL=off`, UserPromptSubmit + SubagentStart hook · triggers: memory recall, recall, hints, memory stirs, trigger network, constellation, spreading activation, memory show, memory net, graph.json, concepts.d, links.tsv, UserPromptSubmit, SubagentStart, MEMORY_RECALL, kill switch, recall digest, ship gate · skill /memory · verified 2026-11-11
Not for: reading a card on purpose (`memory load`, guide `agent-memory`), noting a lesson (`memory note`).

## Pitfalls
- Hints are not orders: open one (`memory show <id>`) only when it matters. Kill switch: `MEMORY_RECALL=off`.
- Design rule (owner picks, T1624): no plain word search in the product path (only the check's control arm), no model at prompt time.
- A worker never opens `graph.private.json`: PRIVATE pages show id and place only, in the owner's own session.
- The ship gate sits exactly at 70 % (hard cues 28/40): one lost paraphrase cue turns it red. Better keeper rows are the lever, never a lower threshold.
- Keeper concept↔concept links made p95 112-300 ms and quiet prompts fire: keep `CC_W = 0`.
- Path labels over concept cliques grow factorially (a 2-word cue hung > 60 s): a hop label is one hop.
- The hook calls `memory_recall.recall` in process: going through `bin/memory` cost 130-200 ms a prompt.
- Without `net/graph.json` every prompt pays `born` (~0.3 s): `memory net build` if it is missing.
- `UserPromptSubmit` never fires for an Agent-tool subagent: `SubagentStart` carries its brief.
- A fired block costs ~140 tokens and stays in the session: at most 3 hints.

Pointer: `~/agents/lib/memory_recall.py`
