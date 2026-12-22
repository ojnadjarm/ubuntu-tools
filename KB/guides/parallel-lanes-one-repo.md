# Several agents in one repo
Words: parallel, lanes, same repo, worktree, deploy

Not for one agent alone, or file ownership as such (`claims`).

- Each lane claims only the folders it edits; one common-rules file every lane brief names.
- The shared tree holds only committed work: A/B and perf runs in a clean copy or `git worktree`; copy ignored dirs, never symlink them (a committed symlink plus a squash merge deleted the real dir).
- Scratch per ticket: `<scratchpad>/T<n>/` (lane A overwrote lane D's `page.py` in the shared root).
- Lane notes in `research/<date>/T<n>/ROUNDS.md`; one wrap agent folds them into the repo CLAUDE.md and runs the tests once.

- One deployer per live env, from a committed HEAD: read the live version, bump past it, read back. The last sync wins silently.
- One noisy timing proves nothing.
- Commit small: a reboot killed 4 lanes mid-round and the relaunched agents kept only committed diffs.

Code: `~/agent-work/research/2026-10-27/T1405/POSTMORTEM.md`
