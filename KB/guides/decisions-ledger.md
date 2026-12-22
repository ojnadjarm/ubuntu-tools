# Where his standing decisions are kept and how agents get them
Words: decision, decisions, ledger, he said, already told you

He decides something about a project ("desktop only", "Chapter 1 stays"): one line `- YYYY-MM-DD · decision · "his words"` in
`~/agent-work/decisions/<project>.md` (for some projects a link into `~/memory`). A remark about one job is not a decision: leave it out.
What holds for every project goes to the memory (`/memory`).

An agent gets a project's newest lines at its start only when its `description` names the project ("ailearning sheet 6 fix"). The rest are in
the file: read it.

Code: `~/agents/lib/decisions.py`, `bin/orbit-hook`
