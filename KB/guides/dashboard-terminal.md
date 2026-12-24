# His shell in the dashboard and on the phone
Words: terminal, shell in dashboard, ttyd, web terminal, phone shell

For him only: agents have Bash, and there is never a second way to log in. ttyd (`dash-terminal-tty.service`, a unix socket) sits behind caddy
(`dash-terminal.service`, 127.0.0.1:8477, which checks his Tailscale login) behind `tailscale serve` on https 8476. Design:
`~/agent-work/research/2026-11-10/T1548/ARCH.md`.

```bash
systemctl --user status dash-terminal.service dash-terminal-tty.service
pc units disable dash-terminal.service --user --apply     # off, only on his word; it stops the shell too
sudo -n tailscale serve --https=8476 off
```
On again: `enable`, then `sudo -n tailscale serve --bg --https=8476 http://127.0.0.1:8477`.

- `apt install ttyd` starts a system `ttyd.service` with a root login on port 7681. It is disabled; look again after an upgrade.
- The login check is caddy's `header` matcher: ttyd's own `--auth-header` only looks whether a header exists. With `TERMINAL_OWNER_LOGIN`
  empty the unit refuses to start.
- Do not rewrite Host in caddy: ttyd compares it with the Origin. The site is `http://:8477` with `bind 127.0.0.1`; with the address in its name
  every request gets an empty 200.

Test: `dashboard/tests/test_terminal.py` (fixtures, not the real units).
