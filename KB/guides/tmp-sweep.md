# Free RAM held in /tmp: sweep leaked test dirs, finished tickets' scratch, old build caches

Index: free RAM held in tmpfs /tmp: leaked tmp.* test dirs, done tickets' scratchpad dirs, old remotion/LTO caches; dry run, open-fd skip, ledgered apply (T636) · triggers: tmp, /tmp, tmpfs, scratch, scratchpad, shared memory, ram, oom, leaked test dirs, cleanup · skill: CLI pc tmp · verified 2026-12-02

Ticket: T636 · Last verified: 2026-12-02 by T2238 (pc-tmp.test.sh 47/47, leak kind and inode gate, live dry run); 2026-11-09 by T1499 (bin/tests/pc-tmp.test.sh 37/37, live dry run); 2026-10-20 by T846 audit (`pc tmp --help`, /tmp tmpfs, maintenance timer Sun 04:00, ledger path); 2026-10-19 by bin/tests/pc-tmp.test.sh (10/10) and a live dry run

## When to use
/tmp is tmpfs (RAM; `free -m` "shared"). Use `pc tmp` when shared memory is high or tests get OOM-killed.
Not for ~/drop, ~/agent-work or anything outside /tmp (refused: exit 2).

## The path we took
Survey: systemd-tmpfiles and tmpreaper sweep by age only; neither knows tickets, claims or open fds. Chosen: one
pc verb (pclib) with three classifiers (test-dir, scratch, build), one /proc fd+cwd scan, one ledger entry per apply.
A scratch dir goes only when its ticket has a `- <date> T<n>` line in history.md, no claims row, and is idle > 6 h.

## Exact commands
```bash
pc tmp              # KIND PATH MB AGE REASON, then "would: delete N paths, X MB"
pc tmp --apply      # deletes, appends ~/agents/log/changes.jsonl, last line "rollback: none, scratch only"
pc tmp --apply --if-over 2G   # same, but exits 0 "nothing: /tmp X GB < limit" while /tmp use is under 2G
pc tmp --apply --if-over 2G --if-inodes-over 30   # either limit passed runs the sweep (df IUse%)
systemctl --user list-timers pc-tmp.timer   # next scheduled sweep
```
pc-tmp.timer/pc-tmp.service run `pc tmp --apply` daily at 03:30 and `pc tmp --apply --if-over 2G --if-inodes-over 30` hourly
outside 03:xx; maintenance-run also calls `pc tmp --apply` each run (weekly, Sun 04:00).

Kinds `job` and `job-frames` (T1499, TSP-059) reach outside /tmp: `$LIAISON_PAPERS/jobs/<id>` whose
job.json is done, superseded, failed or stale, ended > 48 h ago, with no open fd. `job` removes `node_modules`,
`.venv` and Cargo `target` dirs; `job-frames` deletes the png/jpg/jpeg/wav files of a subdirectory holding >= 50
of them (never the job root, never mp4 or sources). `PC_TMP_JOBS=<dir>` overrides the store.

Kind `leak` (T2238): >= 20 top-level /tmp entries `<prefix><6 random chars>` (a test suite's mkdtemp
without cleanup) make one row; members idle > 2 h go, unless held (fd/cwd), named on a process command
line (`--user-data-dir=`) or holding a socket (a live Chrome's SingletonSocket dir).
Guard: `pc status` row `resources.tmp_inodes` is WARN at 70 %, FAIL at 80 %, naming the 3 top-level entries
with most files; the sentinel's known-fault row runs `pc tmp --apply` on the FAIL.

## Pitfalls (measured)
- 2026-12-02 (T2238): /tmp (1,048,576 inodes) hit 99.9 % from the Spidey_PR_Dashboard suite: `node --test`
  leaks ~500 mkdtemp dirs, ~13k inodes per run, never cleaned; 278 agent runs in two days. Size stayed small,
  so `--if-over 2G` never saw it. A suite that leaks: run it with `TMPDIR=$(mktemp -d)` and `rm -rf` that dir after.
- Idle = newest mtime in the whole tree, not the dir's own mtime (a dir's mtime ignores nested writes).
- Session project dirs start with `-` (`-home-...`): always absolute paths or `--`, else ls/rm parse them as flags.
- 2026-10-19: 1309 MB of done, unclaimed scratch was all < 6 h idle, so the live dry run listed 0 MB; it frees once idle.
- Multi-phase tickets get a history line per phase while still running: the claims row and the 6 h idle gate guard them.
- 2026-11-09: the jobs store was 46 G (196 jobs; Rust `target` 17.7 GB, frame dumps ~24 GB) because nothing reaped
  finished jobs; the first dry run listed 74 paths, 28225 MB in 7.2 s.
- With `PC_TMP_ROOT` set and `PC_TMP_JOBS` unset the job kinds are off, so fixture runs never read the real store.

## Links
- Code: ~/agents/bin/pc-tmp, ~/agents/bin/maintenance-run, ~/.config/systemd/user/pc-tmp.{timer,service}
- Tests: bash ~/agents/bin/tests/pc-tmp.test.sh
