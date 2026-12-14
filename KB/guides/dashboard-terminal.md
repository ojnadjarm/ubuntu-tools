# A shell in the dashboard and on the phone (Library › Terminal)

Index: a real shell in the dashboard (Library › Terminal) and on the phone: ttyd on a unix socket, caddy gate on 127.0.0.1:8477 (owner Tailscale login only), tailscale serve https :8476, key bar, how to turn it off · triggers: terminal, shell in dashboard, termux, ttyd, web terminal, phone shell · verified 2026-11-10

Ticket: T1548 · Last verified: 2026-11-10 (`tests/test_terminal.py` 8/8, live wss :8476, wrong Origin 502, no header 403)

## When to use
The owner's shell only: not for agents (they have Bash), never a second login path (one Tailscale login, `TERMINAL_OWNER_LOGIN`).
ttyd (`dash-terminal-tty.service`, unix socket) behind caddy (`dash-terminal.service`, 127.0.0.1:8477, login header check)
behind `tailscale serve --https=8476`. Architecture: `~/agent-work/research/2026-11-10/T1548/ARCH.md`.

## Exact commands
```bash
systemctl --user status dash-terminal.service dash-terminal-tty.service
# off (owner or a brief that says so); on: `enable --now`, then `sudo -n tailscale serve --bg --https=8476 http://127.0.0.1:8477`
pc units disable dash-terminal.service --user --apply   # stops the shell unit too (PartOf)
sudo -n tailscale serve --https=8476 off
cd ~/agents/dashboard && python3 -m pytest -q tests/test_terminal.py   # fixtures, never the real units
```

## Pitfalls (measured)
- `apt install ttyd` enables a system `ttyd.service` running `login` as root on lo:7681; disabled 2026-11-10, check it after upgrades.
- Caddy site `http://127.0.0.1:8477` matches only Host 127.0.0.1; serve keeps the browser's Host, so every request got an
  empty 200. Use `http://:8477` + `bind 127.0.0.1`.
- ttyd `-O` compares Origin with Host: do not rewrite Host in caddy or the check breaks.
- ttyd `--auth-header` only checks the header exists; the login check is caddy's `header` matcher.
- `persist_config` is not a caddyfile global option in this caddy (start fails).
- Phone rem is 12 px: frame height `calc(100dvh - 300px)` ≤ 820 px keeps the key bar above the dock.
- `.keys button:active` stuck gold after a touch in Chrome mobile; pressed state is `aria-pressed` only.
- Empty `TERMINAL_OWNER_LOGIN`: the front unit exits 78 and does not restart (fails closed).
