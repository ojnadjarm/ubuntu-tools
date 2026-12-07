# Agent memory: load the core and a domain card, note a lesson, check the store, run the keeper (agent-memory)

Index: the shared memory store ($MEMORY_HOME): `memory load [d]` core + domain cards, `memory note` a lesson (when he corrected you, stated a preference, a decision was taken, a pitfall cost > 10 min), `memory check` gate and quiz, `memory install` carriers, nightly keeper (T1599) · triggers: memory, remember, memory note, memory load, memory check, quiz, keeper, memory-keeper, core card, domain card, MEMORY.md, CLAUDE.local.md, lesson, preference, decision, MEMORY_HOME · skill /memory · verified 2026-11-18

Not for owner decision history (`$MEMORY_HOME/core/ledger.md`, `domains/<d>/ledger.md`) or how-to knowledge (a guide).

## Pitfalls
- `claude -p` silently drops an unapproved external import (`@~/memory/...` from a repo's CLAUDE.md): 0/2 before the
  repo's one-time approval, 2/2 after (M00). `memory load` and the brief's `Memory:` line are the sure paths.
- The Edit tool refuses to write through a symlink: edit `$MEMORY_HOME/domains/<p>/DOMAIN.md`, not the old `PROJECT.md` link.
- Quiz drift (T1766): a card reword that drops a row's must words leaves its question red later. Reword the question in
  the same edit and grep each staged must word in the pages before applying; ~1 green row still flips per apply.
- Re-asks in one chunk are not independent votes (c14 red twice, green alone): reds are re-asked alone (T1769).
- `memory check --live` draws only questions whose must words are in the loaded text: a `→ topic` id answered only in
  the topic file is not drawable (M10b: 53 of 65 core).
- A must cell is `a;b` (every word) or `a|b` (any word); before T1768 every `|` word was required.
- The generated `MEMORY.md` holds no index until the keeper's first apply writes `INDEX.md`.

Pointer: `/memory` skill; design `~/agent-work/research/2026-11-10/T1599/`
