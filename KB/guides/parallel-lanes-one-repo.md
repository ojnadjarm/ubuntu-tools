# Parallel lanes in one repo or one live env: lock, copies, scratch, notes fold, deploy order

Index: 2+ agents in one repo or live env: lanes by file area, one common-rules file, A/B and perf runs in clean copies (copy ignored dirs, never symlink), per-ticket scratch, one lock with timeout + `quiet-gate` inside, ≥ 3 alternating pairs median, lane notes folded once, deploy from HEAD past the live version (T1405, Mooblox night run) · triggers: parallel lanes, lanes, night run, parallel agents, same repo, shared tree, perf lock, flock, lock queue, A/B, ab test, median, noise, worktree, scratchpad clash, deploy overwrite, shared env, version bump, redeploy, wrap agent, ROUNDS.md · verified 2026-10-27

Not for one agent alone, or file ownership as such (`claims`, guide file-claims).

- Each lane claims only the folders it edits; one common-rules file every lane brief names.
- The shared tree holds only committed work: A/B and perf runs in a clean copy or `git worktree`; copy ignored dirs, never symlink them (a committed symlink plus a squash merge deleted the real dir).
- Scratch per ticket: `<scratchpad>/T<n>/` (lane A overwrote lane D's `page.py` in the shared root).
- Lane notes in `research/<date>/T<n>/ROUNDS.md`; one wrap agent folds them into the repo CLAUDE.md and runs the tests once.
```bash
flock /tmp/<project>-perf.lock timeout 900 bash -c 'quiet-gate --max-load1 8 --wait 1800 && npm run test:perf'
```

## Pitfalls
- Uncommitted WIP in the shared tree hung other lanes' perf runs and held the lock 35 min: every hold has a timeout.
- The load check runs inside the lock: checked before the queue, runs started at load 3-14 and the numbers were noise.
- Single perf runs lie (29-51 fps swings; a revert for "halved fps" was noise): ≥ 3 alternating pairs, compare medians; report a cold first visit as its own metric.
- The lock queue grew 5 deep (6 runs, 63 min): gate only engine changes (`change-class`); 19 of 28 gate runs had no engine file.
- One foreground `flock` call, never a poll loop.
- One deployer per live env, from a committed HEAD: read the live version, bump past it, read back. The last sync wins silently.
- Commit small: a reboot killed 4 lanes mid-round and the relaunched agents kept only committed diffs.
- A round that measures no better is not committed.

Pointer: `~/agent-work/research/2026-10-27/T1405/POSTMORTEM.md`
