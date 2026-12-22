# The machine's numbers in one command
Words: os survey, disk, boot, journal, writers

Not for fleet/agent numbers (tests, tokens, flaky, shipped items): `fleet-survey`. Not for diagnosing one item: run the source command a row names. A new section is one function + one `SECTIONS` row; commands only via `run()`.

- Bytes written are not growth: agent-work "written" 7,690 MB in 24 h while 6 h was 1.4 MB. Read the 6 h and 1 h numbers.
- A parent cgroup's io.stat keeps removed children's bytes (150 of 476 GB in gone cgroups): the leaf top 8 never sums to the total.
- `user.slice` has no io controller below it: one 257 GB leaf; per-session writes need `pc io`.
- sudo lines land in the user journal (35,680 of 36,725 user lines in 1 h): `--system` alone misses them.
- `pc journal digest` groups by unit + message (3 rows for 5,991 lines): count `journalctl -o json` per unit.

Code: `bin/os-survey`
