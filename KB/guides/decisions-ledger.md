# Owner decisions: the ledgers and the subagent digest

Index: owner decisions per project (ailearning, portfolio, the work project): ledgers, digest handed to subagents at start (T396) · triggers: decision, decisions, ledger, owner said, re-broken, several times, already said · skill: orbit-hook · verified 2026-12-22

Ticket: T396, T1754, T2853 · Last verified: 2026-12-22 (`bin/tests/orbit-hook.test.py` green)

## When to use
He decides something about a project ("desktop only", "Chapter 1 stays"): one line `- YYYY-MM-DD · decision · "his words"` in
`$AGENT_WORK/decisions/<project>.md` (owner repos stay clean). A remark about one job is not a decision: leave it out.

## Exact commands
```bash
python3 -c "import sys; sys.path.insert(0,'$HOME/agents/lib'); import decisions; print(decisions.digest('ailearning'))"
```

## Pitfalls (measured)
- `orbit-hook start` adds the digest only when the Agent `description` names the project ("T400 ailearning sheet 6 fix");
  "T334 pencil tick" gets nothing.
- `lesson`/`sheet N`/`U0N` count as ailearning, so the digest also fires on a make-lesson fleet ticket.
- The ≤ 1200-char digest keeps the newest 8 of 20 ailearning lines (2026-10-20); the rest are behind `(+N more in <path>)`.
