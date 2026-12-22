# Restart services after a library upgrade (`pc stale`)
Words: needrestart, after upgrade

Not for the kernel or the user manager: those clear only at the Sunday reboot (agent@maintenance).

- Held units stay stale on purpose: NetworkManager drops Wi-Fi and the tailnet for every remote session; bluetooth drops the owner's buds while a device is connected.

Code: `bin/pc-stale`
