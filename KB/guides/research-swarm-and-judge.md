# Research swarm, spikes or mockups in parallel, then a judge and a critic (Workflow scripts)

Index: Workflow scripts: parallel research lanes, spikes or mockups, then judge and adversarial critic; never SendMessage to workflow agents; resume a stalled run; skill /research-swarm (T65, T69, T70, T71) · triggers: swarm, research, lanes, workflow, spikes, mockups, judge, critic, verify, adversarial, options, compare, parallel agents, sendmessage, stalled, resume, resumeFromRunId · verified 2026-10-20
Several angles at once (research lanes, spikes, diagnosis lenses, competing mockups), then a ranked pick: skill
`/research-swarm` (its template already holds the guide line, findings.md and `.filter(Boolean)`). Not for one ~20-minute
ticket (one fresh agent) or build phases the owner has not approved.

## Pitfalls
- The judge is not the owner: the T65 judge built the plan on a Cosmos hybrid; the owner played all three and picked Atelier
  ("by far the best"). The T70 critic caught scores that favoured what was easiest to spike and laptop numbers standing in
  for his RX 7800 XT.
- Parallel lanes share one Iris Xe and inflate wall times 5–10×: the T69 fixer claimed 37 → 50 fps from a 12 s window, the
  verifier measured 31 → 34 over the whole watch. Keep the adversarial verifier with its own scripts.
- A lane that waits on another lane: `wait-for --file … --job …` plus a fallback that builds a minimal version itself.
- Mockup links go out through `/drop-link` (https): T65's `http://…:8070` had no secure context and fell back to WebGL2 silently.
- Lane state from `journal.jsonl`: result row = done, failed row = failed, neither = running (stalled only once the journal
  stops growing); result rows carry no label, so take labels from the started rows.

Pointer: `skills/research-swarm/` (`SKILL.md`, `template.js`); SendMessage to workflow agents is refused by
`adapters/claude/hooks/send-message-guard`.
