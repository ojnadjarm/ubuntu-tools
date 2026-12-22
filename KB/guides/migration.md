# Migrate this machine to new hardware: rebuild from the runbook, check drift with machine-inventory

Index: rebuild this box on new hardware from `KB/runbooks/migration.md` (base install → packages → /etc → units → fleet → secrets (vault: `vault/install`, `secret reissue --all`) → data → verify); `machine-inventory` lists what we changed (etckeeper + dpkg), `--check` fails on drift the doc does not mention (T246) · triggers: migrate, migration, new hardware, new laptop, rebuild, reinstall, clone machine, move machine, disaster recovery, inventory, machine-inventory, etckeeper, drift, system changes, what did we change, gaps, user units · verified 2026-12-12
Not for: one service down (`KB/runbooks/<service>.md`).

## Pitfalls
- etckeeper + dpkg md5s + apt history over ansible/chezmoi: no second tracker for one machine.
- A new package, unit or `/etc` file reopens a gap (56 on 2026-10-19): add it to the runbook before a move, until `machine-inventory --check` says `gaps: 0`.
- The package check is a word match: it proves mention, not that the apt line is complete.
- Pipe `--etc-list` into `sudo tar -czf … -T -`, not `-T <(…)`: sudo closes the process-substitution fd.
- The fleet units ship in `~/agents/units` and `install.sh` installs them; a unit only in `~/.config/systemd/user` (cryptodesk, health, ...) arrives with the home copy.
- Conffiles edited in place (`netdata.conf`, `smartd.conf`) look package-owned: compare the conffile md5, not `dpkg -S`.
- The battery 80 % limit: a udev rule did not hold across boots; `battery-charge-threshold.service` does.

Pointer: `~/agents/KB/runbooks/migration.md`
