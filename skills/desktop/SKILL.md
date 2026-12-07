---
name: desktop
description: Drive this machine's GNOME desktop with the `pc` CLI. Use when a task needs the real screen ("look at my screen", "click that", a native app, a dialog) - screenshots, pointer, keyboard, clipboard, launching apps. Not for web scraping or testing (Playwright MCP).
---

Triggers: physical desktop, owner's browser profile, headless browser, web app testing.

# Desktop control (`pc`)

GNOME 50, Wayland, 1366x768. `pc <sub> -h` prints any usage; full list: Desktop section of `~/agents/KB/pc-cli.md`.
Text before pixels (AGENTS.md s1): CLI/D-Bus route first (`gsettings`, `gdbus`, `playerctl`, `nmcli`, the app's CLI).

## The loop
`pc see` (windows, UI tree with screen coordinates, modal, clipboard) → act (`a11y-click`, `click`, `type`, `key`)
→ `pc wait-for --text "Save" --see` (or `--window`/`--focus`/`--gone`). Never assume an action landed.
Prefer names over pixels: `pc see`/`pc tree` → `pc a11y-click` → `pc win` → `pc click-text`/`pc find` (OCR, fuzzy,
last resort) → coordinates off a screenshot. One screenshot per task is normal; one per step is a smell.

## Rules
- **Never screenshot Spotify** (Electron, no AT-SPI tree): use `pc spotify`.
- Screenshots: `--scale 0.5` (multiply what you read by 2).
- `pc win focus <sel>` clicks inside the window: a window reported focused still drops keys until a real click.
- A GTK4 "Save Changes?" prompt is not a window: `pc see` shows it as `modal:`; answer by name (`pc a11y-click "Discard"`).
- Agent mode has no animations and one workspace: wait on the condition, never on the clock. `pc mode human` hands
  the desktop back.
- Typing into an editor: `pc open <scratch file>`, never bare `gnome-text-editor` (it restores his tabs; you type into them).
- `killall <name>`, never `pkill -f` (kills your session). Never touch the orchestrator tmux session.
- `pc tree` takes the AT-SPI app name (`gnome-text-editor`, not `org.gnome.TextEditor`; `pc tree | grep ^application`);
  prefer `--max` over `--depth`. Read document text from `pc see`/`pc tree`, not OCR.
- `warn: <app> not answering AT-SPI`: that app is missing from the tree; the rest is complete.
- `wmctrl`/`xdotool` see nothing on Wayland; `pc win` uses the window-calls extension.
- Nothing responds: `pc status --check`, `lockcheck.sh`; gotchas in `~/agents/README-pc-control.md`.
