# Runbook: a docker stack or the daemon is down

- Daemon down: `sudo systemctl start docker` (`pc docker` never touches the daemon). Stacks: `pc docker health`, then
  `pc docker start <stack> --apply`, `shared` first (it owns the proxy).
- A Postgres restart loop is usually a stale lock or a full disk (`disk-full.md`).
