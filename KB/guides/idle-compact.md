# Compact an idle Claude session automatically (before the 1 h prompt cache expires)

Index: 5-min timer types `/compact` into a Claude session in tmux idle 45 min with >= 100 k context (registry idle, empty prompt, no agents, not compacted since), before the 1 h cache expires; native idleCompaction measured not firing (T1657) · triggers: idle compact, compaction, compact idle session, context tokens, prompt cache ttl, idle-compact status · verified 2026-11-13

Not for headless runs (`adapters/claude/run` never resumes a session). Gates and config: `idle-compact --help`.

## Pitfalls (measured)
- Native `idleCompaction` never fired here (0 `"trigger":"idle"` boundaries; 2026-11-10 the orchestrator sat 519 min
  at 240 k and the next prompt rewrote 239 k uncached): hence the timer.
- Thresholds: break-even ~36 k tokens; 100 k is Claude Code's own floor. 37 % of idle gaps end between 45 and 60 min
  (a firing there wastes ~24 k), 63 % run past 60. Keep `IDLE_COMPACT_AFTER` under 60: after the TTL the compaction
  itself reads the context uncached.
- Text in the prompt box blocks it for good, by design: typed text is never overwritten. 64 skips `prompt box not empty`
  over 19 h came from a wrapped pulse turn: Ctrl+U deletes one wrapped row per press (fixed in the pulse, T1696).
  Leftover text needs a human or the session itself.
- Phone (Remote Control) typing is not in the pane; the registry `busy` status and the 2 s re-check cover it.

Code and tests: `bin/idle-compact`, `bin/orchlib.sh`, `bin/tests/idle-compact*.test.sh`, `orchestrator-pulse-wrap.test.sh`.
