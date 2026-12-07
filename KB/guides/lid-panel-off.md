# Turn the OLED panel off while the lid is closed: `pc lid` and the pc-lid.service policy unit

Index: built-in OLED panel off while the lid is closed: `pc lid` status, `pc lid policy panel-off --apply` installs pc-lid.service (mutter PowerSaveMode 3, reasserts on gsd resets), runbook `KB/runbooks/lid-panel-off.md` (T44) · triggers: lid, lid closed, panel, panel off, screen off, OLED, burn-in, PowerSaveMode, dpms, eDP, pc-lid, pc lid · verified 2026-10-20
Not for: an external monitor or the TV: mutter drops eDP by itself then.

## Pitfalls
- gnome-settings-daemon resets PowerSaveMode to 0 on idle-inhibitor, AC or power-profile changes; the unit reasserts, and more than 5 sets
  in 10 s stops it for that closed period with one notify-owner.

Pointer: `~/agents/KB/runbooks/lid-panel-off.md`
