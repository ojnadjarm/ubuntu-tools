# Runbook: end a browser task without leaving a tree behind

- Close the page with `browser_close` when the browser task is done. The headless Chrome otherwise stays up with its
  session, at 1.5-2 GB. `@playwright/mcp` closes it after 30 idle minutes (`~/.claude/playwright-mcp.json`), profile kept.
- See what is left: `pc doctor --quick --json | jq '.[]|select(.name=="browsers")'`. The tree usually belongs to a live
  session: end it from that session, do not kill it.
