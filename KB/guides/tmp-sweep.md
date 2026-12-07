# Free RAM held in /tmp: sweep leaked test dirs, finished tickets' scratch, old build caches

Index: free RAM held in tmpfs /tmp: leaked tmp.* test dirs and game-ci Wine prefixes, done tickets' scratchpad dirs and top-level T<n>/t<n> dirs, old remotion/LTO caches; dry run, open-fd skip, ledgered apply (T636) · triggers: tmp, /tmp, tmpfs, scratch, scratchpad, shared memory, ram, oom, leaked test dirs, cleanup · skill: CLI pc tmp · verified 2026-12-07
/tmp is tmpfs (RAM): use `pc tmp` when shared memory or /tmp inodes run high or tests get OOM-killed; timers already sweep
daily and hourly. Not for ~/drop, ~/agent-work or anything else outside /tmp (refused).

## Pitfalls
- A suite that leaks mkdtemp dirs: run it with `TMPDIR=$(mktemp -d)` and remove that dir after. T2238: a `node --test` suite
  leaked ~13k inodes a run and filled /tmp's inodes to 99.9 % while `--if-over 2G` saw nothing.
- Session project dirs start with `-` (`-home-…`): pass absolute paths or `--`, else ls/rm read them as flags.
- Kind `ticket` (T2453): a top-level `/tmp/T<n>…` or `/tmp/t<n>…` dir (not `t<n>-*`, that is test-dir) goes once its
  ticket has a done line (`- <date> [HH:MM] T<n>`), no claims row and idle > 24 h; before, 13 GB of these filled swap.
- Done, unclaimed scratch frees only once idle > 6 h (idle = newest mtime in the tree), so a dry run right after a ticket lists 0 MB.

Pointer: `bin/pc-tmp` (`pc tmp --help`), `bin/tests/pc-tmp.test.sh`.
