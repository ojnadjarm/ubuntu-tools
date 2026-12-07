---
name: research-swarm
description: Run a research swarm as a Workflow script. Use when a brief asks for a swarm, lanes, spikes, mockups plus judge, options compared, an adversarial verify, or to resume a stalled workflow. Lanes (research, spikes, diagnosis lenses, mockups), a judge, an adversarial critic.
---

Triggers: verifier, T65/T69/T70/T71 pattern, steering.

# research-swarm: lanes → judge → critic, as a Workflow script

Run one only when the owner or orchestrator asked. Script API: `/workflow-authoring`. Start from
`~/.claude/skills/research-swarm/template.js` or a past script in `~/.claude/projects/*/*/workflows/scripts/`.

1. The brief is a file (`~/agent-work/briefs/TNN-*.md`). Every prompt starts with "First run `guide <lane words>` and
   use the top hit", then "Read <brief> first; it is binding", with one output root: workflow agents get no guides
   from the SubagentStart hook.
2. Each lane is a fresh `worker` whose `schema` returns `{file, headline, test_link?}`; the file is `findings.md`
   (subagents cannot write `report.md`). Pass results on as `JSON.stringify(...)`; `.filter(Boolean)` and log the count.
3. Lanes that measure share one laptop GPU: measure A/B in one run.
4. The judge plays every link itself over https (`/drop-link`); the critic re-measures with its own scripts and tries
   to refute. The judge ranks; the owner decides from the playable links.
5. Never SendMessage a running workflow agent: its `agent()` never resolves and the phase stalls. Steer by appending
   to the brief file. Already did: TaskStop it, set that lane's prompt to "ALREADY DONE: read <file>, return it",
   re-run with `scriptPath` + `resumeFromRunId`.

Guide: `~/agents/KB/guides/research-swarm-and-judge.md`.
