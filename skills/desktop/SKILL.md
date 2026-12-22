---
name: desktop
description: Drive this machine's GNOME desktop with the `pc` CLI. Use for look at my screen, click that, a native app, a dialog, screenshots, pointer, keyboard, clipboard. Not for web pages (/browser).
---

# desktop: this machine's screen with `pc`

GNOME 50, Wayland, 1366x768. `pc <sub> -h` prints any usage; the full list is the Desktop section of `~/agents/KB/pc-cli.md`.
An app's own command or D-Bus comes first (`gsettings`, `gdbus`, `playerctl`, `nmcli`).

1. `pc see`: windows, UI tree with coordinates, clipboard.
2. Act by name: `pc a11y-click`, `pc win`, `pc type`, `pc key`; `pc click-text` or `pc find` (OCR) when there is no name; coordinates last.
3. `pc wait-for --text "Save" --see` (or `--window`, `--focus`, `--gone`): never assume that it landed.

- **Never screenshot Spotify** (no AT-SPI tree): use `pc spotify`.
- Screenshots: `--scale 0.5` (multiply what you read by 2).
- Agent mode has no animations and one workspace: wait on the condition, never the clock. `pc mode human` hands
  the desktop back.
- Typing into an editor: `pc open <scratch file>`, never bare `gnome-text-editor` (it restores his tabs).
- `pc tree` takes the AT-SPI app name (`gnome-text-editor`, not `org.gnome.TextEditor`; `pc tree | grep ^application`);
  prefer `--max` over `--depth`. Read document text from `pc see`/`pc tree`, not OCR.
- `warn: <app> not answering AT-SPI`: only that app is missing from the tree.
- `wmctrl`/`xdotool` see nothing on Wayland; `pc win` does.
- Nothing responds: `pc status --check`, `lockcheck.sh`; gotchas in `~/agents/README-pc-control.md`.
