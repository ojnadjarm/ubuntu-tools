# Push the owner when the orchestrator loses its Claude login or Remote Control

Index: 5-min timer pushes the owner (notify-owner -p high, once per incident, again after 6 h) when the orchestrator loses its Claude login: `claude auth status` loggedIn false, or the newest styled notice in the pane scrollback (whole, since T1437) is "● Remote Control disconnected" (cleared by "/remote-control is active" or a /login "Login successful"); a pane "API Error: 401" or "run /login" alone does not push; read only, `--dry-run` (T1436) · triggers: login, /login, logged out, oauth token, token unavailable, remote control disconnected, remote control dropped, 401, auth status, signed out, orchestrator login, push on login loss · skill: CLI orchestrator-login-watch · verified 2026-12-19

Not for plan limits (`plan-usage`) or a dead pane (`sentinel-check`, `pc status orch=`). Owner fix: SSH → `tmux attach -t claude` → `/login`.

## Pitfalls
- `notify-owner -p high` strips digits from the dedup key and drops repeats for 24 h: the -k key is the push epoch mapped to letters.
- Only > 2000 lines of output inside one 5-min tick scroll the notice out of the pane (tmux history-limit).
- Session JSONL is not used: every process on the session writes it (an SSH `claude --continue` logged "another connection took over" while the pane was healthy).
- `~/.claude/sessions/<pid>.json` has `bridgeSessionId` but no connected field (2.1.316).
- Headless runs sign in with their own vault token (T2304); a log line "no Claude agents token from the vault" means it fell back to the shared login. An `AGENT_MCP=1` agent always uses the shared login: the vault token loads no claude.ai connectors (T2513).

Pointer: `bin/orchestrator-login-watch`
