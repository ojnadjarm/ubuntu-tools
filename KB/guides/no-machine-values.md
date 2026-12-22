# No hosts, addresses, home paths or passwords in a public file
Words: hardcoded, hostname, placeholder

Not for files git ignores (`KB/machine.md`, `secrets/`) or `~/agent-work` (outside every repo).

Values live in `~/.config/pc-harness/config.env` (keys in `config.example.env`) and `private-values` (one literal per line); docs use `<tailnet-fqdn>`, `<lan-ip>`, `<github-user>`, `~`.
```bash
bash ~/agents/bin/tests/no-machine-values.test.sh [<repo-dir>]
echo '<new literal>' >> ~/.config/pc-harness/private-values
```

- `bench/` is exempt: frozen evidence; its safety selftest names the real remote on purpose.
- The `~/moodle-harness` copy of the guard is not byte-identical (its own `ok()`): fix both.

Code: `bin/tests/no-machine-values.test.sh`
