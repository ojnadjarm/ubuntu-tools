# Keep the orchestrator session on the newest Claude Code (restart onto a new version without a reboot)

Index: nightly 04:30 timer moves the orchestrator session onto the installed Claude Code: version of the pane's claude vs `claude --version`, restart only when idle (registry, empty input, no agents/workflows, no Discord escalation, outside 08-01 unless 24 h old), `/exit` + unit start, read back version and same session id; `--dry-run` (T1430) · triggers: claude code update, new version, auto-update, autoupdate, stale binary, restart orchestrator, keep claude updated, version mismatch, orchestrator restart, /exit · skill: CLI orchestrator-update-restart · verified 2026-11-07

Not for other sessions (the work project, liaison jobs) or the auto-updater itself.

## Pitfalls
- `unghost` drops only dim (`\e[2m`) ghost text; grey truecolor text counts as typed (5 nights of `wait input line not empty`): read the logged `sgr=` before widening it.
- An open escalation file blocks the restart with no time limit (two from 10-27/10-28 still open on 10-30).
- `--continue` resumes the newest conversation in `~`: a newer session there gives a new id and a notify.
- `/exit` can open a dialog instead of exiting (12-11: registry `waiting`, no `waitingFor`, 3 days stuck; T2580): on the timeout the script sends Escape on any non-idle status, then C-u. Answering again: one fail push with how to update by hand. Still stuck: `systemctl --user restart` the unit, read back, one push naming the fix (pending session tasks lost). Every push is cut to 200 characters.
- `systemctl --user start` is a no-op while the tmux server holds another session; the read-back fails and sentinel-check repairs within 15 min.

Pointer: `bin/orchestrator-update-restart`, `bin/orchlib.sh`
