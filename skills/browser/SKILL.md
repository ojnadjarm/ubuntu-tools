---
name: browser
description: Drive a web page with the Playwright MCP. Use for web scraping, web app testing; Moodle UI work loads /moodle-web. Persistent logins, headless by default, headed with PW_HEADED=1. Not for native apps or the owner's Chrome profile (`desktop` skill).
---

Triggers: real desktop, pc CLI.

# Browser automation (Playwright MCP)

- Web pages: Playwright MCP. Native apps, GNOME dialogs or the owner's own Chrome: `/desktop`. Moodle UI: `/moodle-web`.
- Config `~/.claude/playwright-mcp.json` (changes reach new sessions only).
- Output in `~/agents/browser/out` is deleted after 7 days: copy what you keep (ticket folder or `drop-link`).
- Profiles keep logins: `PW_PROFILE=clean` or `<name>` for another. `PW_HEADED=1` shows the window on his screen.
- `browser_snapshot` before clicking; act on refs, not guessed coordinates.
- A stranded headed browser: `pc win close` on it, never `killall chrome` (kills every agent's browser and his Chrome).
- Playwright Firefox under Xvfb still opens on his screen while `WAYLAND_DISPLAY` is set: `env -u WAYLAND_DISPLAY`.
