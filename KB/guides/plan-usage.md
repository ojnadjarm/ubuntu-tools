# Plan limits: 5-hour and weekly used %, and the orchestrator pulse after each 5-hour reset

Index: Claude plan meter: 5-hour and weekly used % with reset times from the endpoint /usage reads, `--check 80` gate, cache in state/usage.json; orchestrator pulse that types one prompt into tmux claude only when idle, fired by pulse-5h-reset.timer after each 5-hour reset (hourly orchestrator-pulse.timer off since 10-18) (T170); skill /plan-usage · triggers: plan usage, limits, rate limit, quota, weekly, 5-hour, five hour, session limit, reset, 80%, budget left, usage, pulse, hourly, idle, wake, orchestrator-pulse, pulse-5h-reset · verified 2026-10-24

Read the meter instead of asking the owner. Not for token counts per session (`improve-meter`).

## Rules
- No automatic stop at any percentage (owner 2026-11-17: "the rule shouldn't exists it's just something I call").
- Spare weekly budget before the reset is lost, so use it.
- The hourly `orchestrator-pulse.timer` stays off (owner 10-18: "not doing anything"); `pulse-5h-reset.timer` pulses once after each 5-hour reset.

## Pitfalls
- Read the reset from `plan-usage`, never from memory: the weekly reset was Tue 12:00 while everyone believed Sun 12:00.
- The 5-hour window starts at the first message after the last one expired: 0-1 % right after a reset is real.
- The token is never refreshed here (it would rotate the refresh token under the running Claude Code): a 401 falls back to the cache; any claude turn refreshes it.
- With no future 5h `resets_at` (null since 2026-10-31) the pulse fires nothing and logs "no future 5h resets_at".

Pointer: `bin/plan-usage`, `bin/pulse-5h-reset`, `bin/orchestrator-pulse`
