---
name: browser
description: Drive a web page with the Playwright MCP. Use for web scraping, web app testing; Moodle UI work loads /moodle-web. Persistent logins, headless by default, headed with PW_HEADED=1. Not for native apps or the owner's Chrome profile (`desktop` skill).
---

Triggers: real desktop, pc CLI.

# Browser automation (Playwright MCP)

- Web pages: Playwright MCP. Native apps, GNOME dialogs or the owner's own Chrome: `/desktop`. Moodle UI: `/moodle-web`.
  Claude in Chrome is not available (AGENTS.md s7): do not try to sign it in.
- Launcher `~/agents/bin/playwright-mcp`, config `~/.claude/playwright-mcp.json` (changes reach new sessions only).
- Output in `~/agents/browser/out`, deleted after 7 days: copy what you keep (ticket folder or `drop-link`).
- Profiles persist logins: log in once, reuse. `PW_PROFILE=clean` or `<name>` for another; one session per profile
  (Chromium profile lock). `PW_HEADED=1` shows the window on his screen; default headless.
- `browser_snapshot` before clicking; act on refs, not guessed coordinates.
- `browser_close` when done: an open WebGL page burned 1-1.6 cores for 2.5 days.
- A stranded headed browser: `pc win close` on it, never `killall chrome` (kills his Chrome).
- Playwright Firefox under Xvfb still opens on his screen while `WAYLAND_DISPLAY` is set: `env -u WAYLAND_DISPLAY`.
