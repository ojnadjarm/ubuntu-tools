---
name: plan-usage
description: Read the Claude plan limits (5-hour and weekly used %, reset times); gate with `plan-usage --check 80`. Use for "limits", "usage", "how much plan is left", "weekly %", "5-hour limit", "when does it reset", before big runs, every "Pulse:" prompt.
---

Triggers: plan's own numbers, endpoint /usage reads, lesson build, orchestrator.

# plan-usage

`plan-usage --help` gives flags and the `--check` exits.
- Lesson builds stop at **weekly 80%** (owner standing order).
- Under 80%, keep the standing queue moving: weekly budget unused at the reset is lost.
- A `cache` or `stale` source is not live: say so.

Pulse rules: `~/agents/KB/orchestrator.md` "Pulse".
