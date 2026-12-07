# Wi-Fi roaming: see the 5 GHz / 2.4 GHz ping-pong, pin a band or BSSID safely

Index: see and stop the 5 GHz/2.4 GHz ping-pong: `pc net wifi roams` from the wpa_supplicant journal (T1083), regdom pin (T1091), `pc net wifi pin band|bssid --apply` with a 90 s dead-man user timer and `pin --confirm` after gateway + tailscale read-back (T1098) · triggers: wifi, wi-fi, roaming, ping-pong, 5 GHz, 2.4 GHz, band, bssid, pin band, access point, regdom, dead-man, disconnects · skill: CLI pc net wifi · verified 2026-10-21
The laptop hops between the router's 5 GHz and 2.4 GHz BSSIDs (API streams stall, SSH/Tailscale blips). Read `pc net wifi
roams` first; pin only after ≥ 3 ping-pong pairs in 3 d.

## Pitfalls
- nmcli signal comes from the cached scan: on 10-21 the 2.4 GHz BSSID read 100, the 5 GHz one 79, so a 5 GHz pin passed the
  ≥ 60 gate on the weaker link.
- `nmcli con up` drops the link for seconds: confirm the pin from a new SSH session, not the one that ran it.

Pointer: `bin/pc-net` (`pc net wifi --help`), `bin/tests/pc-net.test.sh` section 5c.
