# Running agents shown on the Eye
Words: orbiter, the eye, subagent start, missing agent

Not for the dashboard's Agents list (its own liveness rule: `agents-list-liveness.md`).

```bash
python3 ~/agents/bin/tests/orbit-hook.test.py       # temp HOME/XDG + fake Eye
~/agents/bin/orbit-hook sweep </dev/null            # the sweep by hand
cat "$XDG_RUNTIME_DIR/dark-eye/orbit-claims.json"   # what the hook thinks is lit
```

- Orbiters are automatic: never hand-send `eye status <id> working` for an agent, it doubles the orbiter.
- The label is the Agent call's description, cut to 24 chars: start it with the ticket ("T58 …").
- The subagent's `meta.json` and transcript land only after the hook returns (CLI 2.1.300): never wait for them in the hook; the parent's `Agent` tool_use lands ~0.06 s after, so poll that.
- A resumed run keeps its run id: a stop covers only agents that began before it (same-second stamps count as before).
- Restarting dark-eye is the owner's call: put back live orbiters by re-running the start post.
- Workflow agents get no guides from the hook (no Agent call): `/research-swarm` prepends `First run guide <lane words>` to each prompt.
- The guide query is the description only: adding the prompt made the ranking favour the longest index lines.

Code: `bin/orbit-hook`, `lib/agent_ends.py`
