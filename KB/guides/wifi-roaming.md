# The laptop hops between 5 and 2.4 GHz (`pc net wifi`)
Words: wifi, roaming, access point, band, stalls, ssh drops

The laptop hops between the router's 5 GHz and 2.4 GHz BSSIDs (API streams stall, SSH/Tailscale blips). Read `pc net wifi
roams` first; pin only after ≥ 3 ping-pong pairs in 3 d.

- nmcli signal comes from the cached scan: on 10-21 the 2.4 GHz BSSID read 100, the 5 GHz one 79, so a 5 GHz pin passed the
  ≥ 60 gate on the weaker link.
- `nmcli con up` drops the link for seconds: confirm the pin from a new SSH session, not the one that ran it.

Code: `bin/pc-net` (`pc net wifi --help`), `bin/tests/pc-net.test.sh` section 5c.
