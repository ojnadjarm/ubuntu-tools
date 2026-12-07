# Show running agents as orbiters on the Eye (automatic hook, instant push, sweep)

Index: agents as orbiters on the Eye: SubagentStart/Stop hook, labels, push to the page, 15-min sweep, workflow agents, TaskStop and resumed runs end at once (T58, T68, T73, T90) · triggers: taskstop, stopped, resumed, agent_ends, end signal, agent on the eye, show, appear, missing, orbiter, orbiters, orbit-hook, eye status, subagent hook, SubagentStart, SubagentStop, label, workflow agent, sweep, court, creatures · verified 2026-10-20

Not for the dashboard's Agents list (its own liveness rule: `agents-list-liveness.md`).

```bash
python3 ~/agents/bin/tests/orbit-hook.test.py       # temp HOME/XDG + fake Eye
~/agents/bin/orbit-hook sweep </dev/null            # the sweep by hand
cat "$XDG_RUNTIME_DIR/dark-eye/orbit-claims.json"   # what the hook thinks is lit
```

## Pitfalls
- Orbiters are automatic: never hand-send `eye status <id> working` for an agent, it doubles the orbiter.
- The label is the Agent call's description, cut to 24 chars: start it with the ticket ("T58 …").
- The subagent's `meta.json` and transcript land only after the hook returns (CLI 2.1.300): never wait for them in the hook; the parent's `Agent` tool_use lands ~0.06 s after, so poll that.
- A resumed run keeps its run id: a stop covers only agents that began before it (same-second stamps count as before).
- Restarting dark-eye is the owner's call: put back live orbiters by re-running the start post.
- The two hook-time checks (< 0.35 s) are load-sensitive: at load 23–26 they failed at 0.40–0.47 s, then passed on a re-run.
- Workflow agents get no guides from the hook (no Agent call): `/research-swarm` prepends `First run guide <lane words>` to each prompt.
- The guide query is the description only: adding the prompt made the ranking favour the longest index lines.

Pointer: `bin/orbit-hook`, `lib/agent_ends.py`
