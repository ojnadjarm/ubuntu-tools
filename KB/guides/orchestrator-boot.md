# The orchestrator comes back after a boot; hand over a hand-run session
Words: boot, autostart, handover

Not for pane states: runbook `KB/runbooks/orchestrator-down.md`.

```bash
bash ~/agents/bin/tests/orchestrator-boot.test.sh            # boot path in a private systemd --user
orchestrator-handover --apply <pid-of-hand-run-claude>       # without --apply it only checks
```

- Enabling the unit next to a live hand-run session: `sentinel-check` restarts it within 15 min and forks the conversation; `touch ~/agents/sentinel/state/{orch-repaired,orch-notified}` until the handover.
- `orchestrator-handover <real pid>` is live even piped into `head`: never run it to "look".

Code: `units/claude-orchestrator.service`, `bin/orchestrator-handover`
