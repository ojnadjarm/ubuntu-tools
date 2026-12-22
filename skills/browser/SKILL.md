---
name: browser
description: Drive a web page with the Playwright MCP, headless by default. Use for web scraping, web app testing, persistent logins; Moodle UI is /moodle-web. Not for native apps or his own Chrome (/desktop).
---

# browser: what is ours in the Playwright MCP

- Config: `~/.claude/playwright-mcp.json` (a change reaches new sessions only).
- `~/agents/browser/out` is emptied after 7 days: copy what you keep.
- Profiles keep logins: start with `PW_PROFILE=<name>`, or `clean`. `PW_HEADED=1` shows the window on his screen.
- A stranded headed browser: `pc win close` on it. Never `killall chrome`: that kills his Chrome and every agent's browser.
- Playwright Firefox under Xvfb still opens on his screen while `WAYLAND_DISPLAY` is set: `env -u WAYLAND_DISPLAY`.
