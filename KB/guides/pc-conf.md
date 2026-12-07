# Write a config file or systemd drop-in with undo (pc conf put)

Index: persistent config files and systemd drop-ins with undo: `pc conf put <path> --line|--from [--reload <unit>|--daemon-reload] --apply` backs up, writes via sudo, etckeeper-commits, reloads, ledgers; `pc undo` restores byte-identical; AppArmor local overrides parse-checked then reparsed; deny-list ssh/ufw/sudoers/~/.claude/fleet units (T1040, T1074) · triggers: config file, drop-in, sysctl.d, tmpfiles.d, journald.conf.d, netdata.conf, grub.d, sudo tee, persist, override.conf, daemon-reload, apparmor, apparmor.d/local, DENIED · verified 2026-11-10

Never `sudo tee`. Not for runtime-only values (`pc kernel sysctl set`), kernel modules and /etc/modules-load.d (`pc kernel modules load|unload <name> [--persist] --apply`) or unit start/stop (`pc units`). Allowed roots and refusals: `pc conf --help` and its `refused:` lines.

## Pitfalls
- `put` replaces the whole file: for a big file (netdata.conf) pass an edited copy with `--from`.
- The deny-list checks paths, not contents: a tmpfiles.d line or `ExecStartPre=` in an allowed drop-in still runs as root. Read every diff before `--apply`.
- A put keeps the current owner/group, so it cannot repair a wrong group: `sudo chgrp`.
- Same content prints `unchanged: … (reload skipped)`: restart the unit with `pc units restart <unit> --apply`.
- `--reload` is `reload-or-restart`: units without ExecReload (journald) restart.
- AppArmor (Ubuntu 26.04): `who` needs `include <abstractions/nameservice-strict>` + `@{run}/systemd/sessions/c@{int} r`; `hostname`/`locale` need `unix (send, receive) type=stream peer=(label=bwrap|unpriv_bwrap)`, and `hostname` `owner /tmp/** w` + `owner @{run}/user/@{uid}/** w`. Count denials with `journalctl -k | grep 'apparmor="DENIED"'`.
- modprobe.d options apply at the next module load, for cfg80211 the next boot (reloading it drops Wi-Fi); read back with `/usr/sbin/modprobe -c | grep <option>`.
- avahi: veth names change per container, so the fix is `allow-interfaces=wlo1` (a new NIC gets no mDNS until added); restart it after `pc undo` too.

Pointer: `bin/pc-conf`
