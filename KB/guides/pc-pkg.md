# Install a package with undo (`pc pkg`)
Words: apt, install, command not found

Never raw `sudo apt-get install` (47 calls in 6 weeks left no undo). Not for upgrades (unattended-upgrades) or snaps.

- `iw` and `nvme` sit in `/usr/sbin`, off the agent PATH: check with `dpkg-query -W <pkg>` or `pc pkg install <pkg>` (`nothing:`), not `command -v`.

Code: `bin/pc-pkg`
