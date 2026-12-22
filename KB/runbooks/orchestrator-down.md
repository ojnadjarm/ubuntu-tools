# Runbook: orchestrator pane not serving (pc status shows orch= not ok)

`claude-orchestrator.service` is enabled: the session comes back after every reboot (owner rule 2026-09-27). `orch=` says
what its pane does: `ok`, `trust-prompt`, `shell`, `dead`, or `off` while the unit is disabled. Remote Control on the
phone is down whenever it is not `ok`, even with `tmux=alive`.

1. Look first: `tmux capture-pane -pt claude | tail -20` and `pc status | sed -n '/^AGENTS/,/^$/p'`.
2. `trust-prompt` ("Is this a project you trust?"): `tmux send-keys -t claude Down Enter`. It returns after every start,
   because Claude Code never saves trust for a home directory. The unit answers it (`ExecStartPost=eye-channel-accept
   claude`), then `sentinel-check` once per episode.
3. `shell` (Claude exited) or `dead`: `systemctl --user restart claude-orchestrator.service`. `sentinel-check` does this
   once per episode; a second failure tells him instead.
4. Verify: `pc status --check` exits 0 and `pc status --brief` says `orch=ok`.

The unit waits up to 60 s for the network at boot (`nm-online`), since Remote Control registers only at launch.

## Handover from a session started by hand
`orchestrator-handover --apply <pid>`: waits 20 s, ends that `claude --continue`, and starts the unit once the pid is gone
(two `--continue` sessions fork the conversation, and only one may hold Remote Control). Log: `journalctl --user -u
orchestrator-handover`. Abort inside the 20 s: `systemctl --user stop orchestrator-handover`.

State: `~/agents/sentinel/state/orch-repaired` and `orch-notified` mark the episode; the first `orch=ok` removes them.
Tests: `bin/tests/orchestrator-health.test.sh`; `orchestrator-boot.test.sh` boots a copy of the unit without a reboot.
