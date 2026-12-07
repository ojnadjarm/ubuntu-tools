---
name: desktop
description: Drive this machine's GNOME desktop with the `pc` CLI. Use when a task needs the real screen ("look at my screen", "click that", a native app, a dialog) - screenshots, pointer, keyboard, clipboard, launching apps. Not for web scraping or testing (Playwright MCP).
---

Triggers: physical desktop, owner's browser profile, headless browser, web app testing.

# Desktop control (`pc`)

GNOME 50, Wayland, 1366x768. `pc <sub> -h` prints any usage; full list: Desktop section of `~/agents/KB/pc-cli.md`.
CLI/D-Bus route first (`gsettings`, `gdbus`, `playerctl`, `nmcli`, the app's CLI).

## The loop
`pc see` (windows, UI tree with screen coordinates, modal, clipboard) → act (`a11y-click`, `click`, `type`, `key`)
→ `pc wait-for --text "Save" --see` (or `--window`/`--focus`/`--gone`). Never assume an action landed.
Names over pixels: `pc see`/`pc tree` → `pc a11y-click` → `pc win` → `pc click-text`/`pc find` (OCR, last resort)
→ coordinates off a screenshot. One screenshot per task, not per step.

## Rules
- **Never screenshot Spotify** (no AT-SPI tree): use `pc spotify`.
- Screenshots: `--scale 0.5` (multiply what you read by 2).
- Agent mode has no animations and one workspace: wait on the condition, never the clock. `pc mode human` hands
  the desktop back.
- Typing into an editor: `pc open <scratch file>`, never bare `gnome-text-editor` (it restores his tabs).
- Never touch the orchestrator tmux session.
- `pc tree` takes the AT-SPI app name (`gnome-text-editor`, not `org.gnome.TextEditor`; `pc tree | grep ^application`);
  prefer `--max` over `--depth`. Read document text from `pc see`/`pc tree`, not OCR.
- `warn: <app> not answering AT-SPI`: only that app is missing from the tree.
- `wmctrl`/`xdotool` see nothing on Wayland; `pc win` does.
- Nothing responds: `pc status --check`, `lockcheck.sh`; gotchas in `~/agents/README-pc-control.md`.
