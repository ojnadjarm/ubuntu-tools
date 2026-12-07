# Ubuntu OS survey: the machine numbers for an Ubuntu wave in one command

Index: `os-survey [--quick] [--since 24h]`: the Ubuntu wave planner's OS measurements in one read-only run (quick 13 sections ≤ 15 s, full 23 ≤ 60 s), `## <area>` rows: status non-OK, doctor, failures, units cost, mem growth, timers overlap, kernel oom + dmesg, journal lines per unit, fleet-ci verdict, agents-log clusters + raw, boot, disk, network, AppArmor DENIED, agent-work writers, docker stats, transcript command-not-found, caches, helper daemons, netdata cost, sudo commands, journal sources, io per cgroup; probe timeout ≤ 10 s, protected project rows tagged (T1115, T1130) · triggers: os survey, ubuntu wave, os wave, measurements, measurements.txt, machine numbers, planner, survey, command not found, journal lines, writers · skill: CLI os-survey · verified 2026-10-21

Not for fleet/agent numbers (tests, tokens, flaky, shipped items): `fleet-survey`. Not for diagnosing one item: run the source command a row names. A new section is one function + one `SECTIONS` row; commands only via `run()`.

## Pitfalls
- Bytes written are not growth: agent-work "written" 7,690 MB in 24 h while 6 h was 1.4 MB. Read the 6 h and 1 h numbers.
- A parent cgroup's io.stat keeps removed children's bytes (150 of 476 GB in gone cgroups): the leaf top 8 never sums to the total.
- `user.slice` has no io controller below it: one 257 GB leaf; per-session writes need `pc io`.
- sudo lines land in the user journal (35,680 of 36,725 user lines in 1 h): `--system` alone misses them.
- `pc journal digest` groups by unit + message (3 rows for 5,991 lines): count `journalctl -o json` per unit.
- `fwupdmgr get-remotes --json` prints a text tree after the JSON: use `json.JSONDecoder().raw_decode`.
- `pgrep -f <pattern>` inside a CHECK matches its own shell: use `pgrep -x` or a cgroup file.
- A new CLI in `~/agents/bin` needs `~/agents/install.sh --links` or live sessions get "command not found".

Pointer: `bin/os-survey`
