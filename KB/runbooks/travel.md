# Runbook: the laptop travels (battery, new WiFi, power profile)

- On battery agents keep working, slower: a udev rule runs `power-profile-auto` on every plug/unplug (`performance` on
  AC, `balanced` on battery); the sentinel alerts below 20 %. The machine never suspends, lid closed included.
- Charging stops at 80 % (`battery-charge-threshold.service`). For a long battery trip allow a full charge once:
  `pc power charge-limit 100 --apply` (the next boot restores 80).
- New WiFi: `nmcli dev wifi connect "<SSID>" password "<PASSWORD>"`, then `pc status --brief` (`wifi=`, `ts=up`,
  `FAIL=none`) and `pc status --facts --apply`. Tailscale down after it: `tailscale-down.md`.
- The LAN IP changes with the network, the Tailscale IP never does: always give the owner Tailscale URLs.
- WiFi power save must stay off (`iw dev wlo1 get power_save`); the NM drop-in
  `/etc/NetworkManager/conf.d/zz-agents-wifi-powersave-off.conf` applies it on activation; live fix without dropping
  the link: `sudo iw dev wlo1 set power_save off`.
- Rollback (T21): delete the two udev rules and the NM drop-in, `sudo udevadm control --reload-rules`, charge threshold
  back to 100, `sudo systemctl disable --now power-profile-auto.service`, `powerprofilesctl set balanced`.
