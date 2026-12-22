# He is told when the orchestrator loses its login
Words: login, logged out, 401, remote control disconnected

Not for plan limits (`plan-usage`) or a dead pane (`sentinel-check`, `pc status orch=`). Owner fix: SSH → `tmux attach -t claude` → `/login`.

It reads the login state and the last Remote Control notice every 5 minutes; `--dry-run` shows what it would send.

- Headless runs sign in with their own vault token; a log line "no Claude agents token from the vault" means it fell back to the shared login. An `AGENT_MCP=1` agent always uses the shared login: the vault token loads no claude.ai connectors.

Code: `bin/orchestrator-login-watch`
