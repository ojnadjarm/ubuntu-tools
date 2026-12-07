# Install or remove an apt package with a ledger and an undo (pc pkg)

Index: apt packages with a ledger and an undo: `pc pkg install|remove <pkg…> [--apply]` simulates first, installs only the exact new set under sudo -n (600 s, nice 19, outside ci-window), rollback `pc pkg remove <new set>`; remove only what pc pkg still owns (last ledger row), its undo restores auto marks; deny-list ssh/ufw/sudo/tailscale/docker/linux/systemd/network-manager/gdm3/apparmor (T1087) · triggers: apt, apt-get, apt install, install package, remove package, sudo apt-get install, dpkg, missing tool, command not found, iw, nvme-cli · skill: CLI pc pkg · verified 2026-10-21

Never raw `sudo apt-get install` (47 calls in 6 weeks left no undo). Not for upgrades (unattended-upgrades) or snaps.

## Pitfalls
- `iw` and `nvme` sit in `/usr/sbin`, off the agent PATH: check with `dpkg-query -W <pkg>` or `pc pkg install <pkg>` (`nothing:`), not `command -v`.
- Refusals go to stderr; stdout `nothing:` only means there is nothing to do.
- A package installed by hand cannot be removed with `pc pkg remove`: that is the owner's call.
- The size is the summed `Installed-Size`, not the download size.

Pointer: `bin/pc-pkg`
