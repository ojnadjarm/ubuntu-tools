# Runbook: reboot the machine

For the owner, by hand. Agents: only `maintenance-run` reboots (Sunday window, below); no other agent does.

1. Nothing in flight: `pc status --check` and `agents-status`.
2. `sudo systemctl reboot`.
3. From another machine: `until ssh -o ConnectTimeout=3 "$USER@$HARNESS_TAILNET_FQDN" true; do sleep 5; done`
4. `~/agents/bin/boot-check.sh`. A Moodle stack down: `docker-down.md`. No desktop (screenshots fail): `loginctl
   list-sessions` should show a `wayland` session on seat0, which GDM autologin makes.

## The Sunday reboot (T23)
`MAINT_AUTO_REBOOT=1` in `~/.config/pc-harness/config.env` allows it (his decision, 2026-10-16); 0 or unset and
`maintenance-run` refuses, tells him once and exits 3. The guard on every headless agent's PATH (`bin/guards/_guard`)
reads the same switch.

`maintenance-run` reboots only when all of these hold, else it waits for the next Sunday: 04:00-05:00 Madrid time, `pc status
--check` exits 0, `boot-check.sh` exits 0, no other `agent@*.service` active. It warns him, then `shutdown -r +5`; the
sentinel checks after the boot. Exit 3 = needed but refused, 4 = scheduled.

See the decision without touching anything: `maintenance-run --dry-run --assume-reboot`. Tests: `maintenance-run.test.sh`,
`guards.test.sh` (both stubbed).
