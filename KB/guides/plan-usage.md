# Plan limits: 5-hour and weekly used %, and the orchestrator pulse after each 5-hour reset

Index: Claude plan meter: 5-hour and weekly used % with reset times from the endpoint /usage reads, `--check 80` gate, cache in state/usage.json; orchestrator pulse that types one prompt into tmux claude only when idle, fired by pulse-5h-reset.timer after each 5-hour reset (hourly orchestrator-pulse.timer off since 10-18) (T170); skill /plan-usage · triggers: plan usage, limits, rate limit, quota, weekly, 5-hour, five hour, session limit, reset, 80%, budget left, usage, pulse, hourly, idle, wake, orchestrator-pulse, pulse-5h-reset · verified 2026-10-24

Ticket: T170 · Last verified: 2026-10-24 (pulse-5h-reset source, timer, pulse.log) · 2026-10-20 (T846: `plan-usage --help`, source constants, pulse markers, timer state) · 2026-10-10 (pulse ghost-text fix, fixture test) and 2026-10-03 by live `plan-usage` (week 55% = owner's reading), `--check` at 50/55/80, pulse fixtures on a private tmux socket

## When to use
Before deciding how much work to start (lesson builds, swarms, big tests): read the plan meter instead of asking
the owner. Not for token counts per session (those are in `~/.claude/projects` transcripts, see `improve-meter`).

## The path we took
- Survey: statusline JSON `rate_limits` only reaches a configured statusLine command during a live render; the
  `anthropic-ratelimit-unified-*` headers need a paid model call; ccusage-style tools sum local tokens (an estimate,
  no plan %). Chosen: `GET https://api.anthropic.com/api/oauth/usage` with the Claude Code OAuth token, the same
  endpoint `/usage` reads: the plan's own percentage, no tokens spent.
- Architecture: source adapter `fetch()` (one endpoint → `{5h, week, scoped}`), cache `~/agents/state/usage.json`
  (last good reading, fallback on any failure, `stale` > 30 min), CLI `plan-usage` (line / `--json` / `--check`),
  pulse `orchestrator-pulse` (guarded `tmux send-keys`, echo then Enter; no plan-usage stop since T1760: a stop is the owner's call, `agents-stop` or `chat pause`).
  Its hourly `orchestrator-pulse.timer` is disabled since 2026-10-18 (owner: "not doing anything"); the live trigger is
  `pulse-5h-reset.timer` (every 10 min at :02) → `pulse-5h-reset`: reads `resets_at` from `plan-usage --json`, keeps it
  in `~/agents/state/pulse-5h-reset`, and once that time passes runs one pulse with `PULSE_FLOOR_H=0` (no
  empty-queue skip). Measured: 7 fires 10-23 01:02 to 10-24 02:02, one per 5 h. When `plan-usage` has no future 5h `resets_at` (null since 2026-10-31: no pulse after 10-31 17:42) and no state is
  saved, it fires nothing and logs one journal line (`journalctl --user -u pulse-5h-reset`), "no future 5h resets_at". Roster rows in `KB/orchestrator.md`.

## Exact commands
```bash
plan-usage                 # 5h 1% (resets 16:10) · week 55% (resets Tue 06 Oct 12:00) · source oauth-usage-api · age 0s
plan-usage --json
plan-usage --check 80      # exit 1 at/above 80% in either window, 2 = no reading
plan-usage --cached        # no network
systemctl --user list-timers pulse-5h-reset.timer orchestrator-pulse.timer
cat ~/agents/state/pulse-5h-reset   # next 5h reset the pulse waits for
tail ~/agents/log/pulse.log
```

## Rules
- No automatic stop at any percentage (owner 2026-11-17: "the rule shouldn't exists it's just something I call"); the old 80 % stop for lesson builds went with it.
- The weekly reset time is known (`plan-usage`); spare weekly budget before the reset is lost, so use it.

## Pitfalls (measured)
- 2026-10-03: the API's weekly reset was Tue 06 Oct 12:00 Madrid while the owner and the orchestrator believed
  Sun 04 Oct 12:00; read the reset from `plan-usage`, never from memory.
- The 5-hour window starts at the first message after the last one expired: 0-1% right after 11:10 is real,
  not a broken read (owner had read 5% in the previous window).
- `resets_at` comes as `14:09:59.8`; the CLI rounds to the minute (showed 16:09 before the fix).
- The token is read from `~/.claude/.credentials.json` and never refreshed here: refreshing would rotate the
  refresh token under the running Claude Code. A 401 (expired) falls back to the cache; any claude turn refreshes it.
- Pulse busy markers: `esc to interrupt` (turn running) and `Waiting for … background` (agents running); text on
  the `❯` line means the owner is typing. All skip, logged with the reason. The 130-char prompt wraps on an 80-col
  pane: the echo check joins the box lines before matching.
- Prompt suggestions (`tengu_prompt_suggestion`) draw dim ghost text on an empty `❯` line (first cell inverse as the
  cursor). Plain `capture-pane -p` reads it as typed text: 0 fired in 161 runs to 2026-10-10, 75 'input line not
  empty'. The emptiness check uses `capture-pane -e` and drops dim runs first; test `bin/tests/orchestrator-pulse.test.sh`.

## Links
- Code: `~/agents/bin/plan-usage`, `~/agents/bin/orchestrator-pulse`, `~/agents/bin/pulse-5h-reset`, `~/.config/systemd/user/{orchestrator-pulse,pulse-5h-reset}.{service,timer}`
- Skill: `~/.claude/skills/plan-usage/SKILL.md`
- Kill switch: `agents-stop` stops `orchestrator-pulse.{service,timer}` and `pulse-5h-reset.{service,timer}`; `agents-start` starts them again (`state/agents-stopped.list`) plus the roster rows in `KB/orchestrator.md`
