---
name: research-swarm
description: A research swarm as a Workflow script with lanes, a judge and a critic. Use for a swarm, lanes, spikes, mockups plus judge, options compared, an adversarial verify, resume a stalled workflow.
---

# research-swarm: lanes, a judge, a critic

The most expensive thing here: run one only when he or the orchestrator asked. Script API: `/workflow-authoring`. Start from
`~/.claude/skills/research-swarm/template.js` or a past script in `~/.claude/projects/*/*/workflows/scripts/`.

1. The brief is a file in `~/agent-work/briefs/`; each lane reads it and writes `findings.md` (subagents cannot write `report.md`).
2. Lanes that measure share one laptop GPU: measure A/B in one run.
   A fixer claimed 37 to 50 fps from a 12 s window; the verifier measured 31 to 34 over the whole film.
3. The judge plays every link itself over https (`/drop-link`). The critic measures again with its own scripts and tries to refute.
4. The judge ranks, he decides from the links: in T65 the judge built the plan on one mockup, he played all three and picked another.
5. Never SendMessage a running workflow agent: its `agent()` never resolves and the phase stalls. Steer by adding to the brief file.
   Already did: TaskStop it, set that lane's prompt to "ALREADY DONE: read <file>, return it", run again with `scriptPath` and
   `resumeFromRunId`.
6. Is it stuck? In `journal.jsonl` a lane with a start row and no result row is running; it is stalled once the file stops growing.
