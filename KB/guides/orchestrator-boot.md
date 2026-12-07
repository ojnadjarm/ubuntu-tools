# Orchestrator session after boot, prove a user unit's boot path without rebooting, hand over a hand-run session

Index: orchestrator session back after every boot; prove a user unit's boot path in a private systemd --user; hand over a hand-run claude --continue (T117) · triggers: orchestrator, boot, reboot, after reboot, autostart, linger, default.target, graphical-session, user unit, systemd --user, handover, remote control, tmux claude, trust prompt, nm-online · verified 2026-10-20

Not for pane states: runbook `KB/runbooks/orchestrator-down.md`.

```bash
bash ~/agents/bin/tests/orchestrator-boot.test.sh            # boot path in a private systemd --user
orchestrator-handover --apply <pid-of-hand-run-claude>       # without --apply it only checks
```

## Pitfalls
- `systemd-run` needs the real `XDG_RUNTIME_DIR`; put the private one inside `env`, or "Failed to connect to user scope bus".
- The private manager needs `exit.target` + `systemd-exit.service` for `systemctl --user exit`; its `inaccessible/` nodes are mode 000: `chmod -R u+rwX` before `rm -rf`.
- Enabling the unit next to a live hand-run session: `sentinel-check` restarts it within 15 min and forks the conversation; `touch ~/agents/sentinel/state/{orch-repaired,orch-notified}` until the handover.
- `orchestrator-handover <real pid>` is live even piped into `head`: never run it to "look".
- The test takes ~16 s: `eye-channel-accept` sleeps ~5.5 s per start, twice. In the fresh box it is host-only (no `eye-channel-accept`, the unit restart-loops).

Pointer: `units/claude-orchestrator.service`, `bin/orchestrator-handover`
