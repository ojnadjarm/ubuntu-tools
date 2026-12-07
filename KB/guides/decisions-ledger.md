# Standing owner decisions: the ledgers and the subagent digest

Index: standing owner decisions per project (ailearning, portfolio, the work project, fleet): ledgers, digest handed to subagents at start (T396) · triggers: decision, decisions, DECISIONS.md, ledger, standing rule, owner said, re-broken, several times, already said · skill: orbit-hook · verified 2026-11-17

Ticket: T396, T1754 · Last verified: 2026-11-17 (`bin/tests/brief-check.test.sh` green)

## When to use
The owner states a standing decision ("desktop only", "Chapter 1 stays"): add one line `- YYYY-MM-DD · decision · "owner's words"`
to `~/agents/KB/DECISIONS.md` (fleet) or `$AGENT_WORK/decisions/<project>.md` (owner repos stay clean). Not for one-off actions.
Why: 9 owner messages in 6 days re-reported decisions ("I have tell you that several times", T392).

## Exact commands
```bash
python3 -c "import sys; sys.path.insert(0,'$HOME/agents/lib'); import decisions; print(decisions.digest('ailearning'))"
```

## Pitfalls (measured)
- `orbit-hook start` adds the digest only when the Agent `description` names the project ("T400 ailearning sheet 6 fix");
  "T334 pencil tick" gets nothing.
- `lesson`/`sheet N`/`U0N` count as ailearning, so the digest also fires on a make-lesson fleet ticket.
- The ≤ 1200-char digest keeps the newest 8 of 20 ailearning lines (2026-10-20); the rest are behind `(+N more in <path>)`.
