# Nightly restart onto a new Claude Code
Words: update, new version, restart orchestrator

Not for other sessions (the work project, liaison jobs) or the auto-updater itself.

- An open escalation file blocks the restart with no time limit (two from 10-27/10-28 still open on 10-30).
- `--continue` resumes the newest conversation in `~`: a newer session there gives a new id and a notify.
- Stuck: `systemctl --user restart claude-orchestrator`, then read back version and session.

Code: `bin/orchestrator-update-restart`, `bin/orchlib.sh`
