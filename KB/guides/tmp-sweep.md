# /tmp is memory here; free it with `pc tmp`
Words: tmp, /tmp, tmpfs, shared memory, scratch, inodes, cleanup

/tmp is tmpfs (RAM): use `pc tmp` when shared memory or /tmp inodes run high or tests get OOM-killed; timers already sweep
daily and hourly. Not for ~/drop, ~/agent-work or anything else outside /tmp (refused).

- A suite that leaks mkdtemp dirs: run it with `TMPDIR=$(mktemp -d)` and remove that dir after. T2238: a `node --test` suite
  leaked ~13k inodes a run and filled /tmp's inodes to 99.9 % while `--if-over 2G` saw nothing.

Code: `bin/pc-tmp` (`pc tmp --help`), `bin/tests/pc-tmp.test.sh`.
