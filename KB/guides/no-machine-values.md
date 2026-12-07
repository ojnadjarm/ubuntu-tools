# Keep machine values (hosts, IPs, paths, passwords) out of pushable repo files

Index: keep hosts, tailnet names, IPs, MACs, home paths, users, emails and dev passwords out of pushable files: config.env + private-values, placeholders in docs, guard `bin/tests/no-machine-values.test.sh` (T278) · triggers: hardcoded, machine value, hostname, tailnet, ip address, password, portable, config.env, private-values, push, placeholder · verified 2026-10-20

Not for files git ignores (`KB/machine.md`, `secrets/`) or `~/agent-work` (outside every repo).

Values live in `~/.config/pc-harness/config.env` (keys in `config.example.env`) and `private-values` (one literal per line); docs use `<tailnet-fqdn>`, `<lan-ip>`, `<github-user>`, `~`.
```bash
bash ~/agents/bin/tests/no-machine-values.test.sh [<repo-dir>]
echo '<new literal>' >> ~/.config/pc-harness/private-values
```

## Pitfalls
- `bench/` is exempt: frozen evidence; its safety selftest names the real remote on purpose.
- The `~/moodle-harness` copy of the guard is not byte-identical (its own `ok()`): fix both.

Pointer: `bin/tests/no-machine-values.test.sh`
