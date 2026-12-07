# Restart services running on replaced libraries after an upgrade (needrestart, pc stale)

Index: services on replaced libraries after an upgrade: `pc stale` reads needrestart, restarts the safe ones via pc units (ledgered), holds network/access/fleet units and connected bluetooth for the Sunday reboot (T1066) · triggers: needrestart, stale libraries, restart services, after upgrade, unattended-upgrades, outdated libraries · skill: CLI pc stale · verified 2026-10-21

Not for the kernel or the user manager: those clear only at the Sunday reboot (agent@maintenance).

## Pitfalls
- Held units stay stale on purpose: NetworkManager drops Wi-Fi and the tailnet for every remote session; bluetooth drops the owner's buds while a device is connected.
- `unattended-upgrades.service` is only the shutdown waiter; restarting it does not stop a running upgrade, but check `pgrep -a apt` first.

Pointer: `bin/pc-stale`
