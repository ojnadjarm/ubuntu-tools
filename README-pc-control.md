# PC control: what no `pc` help holds (Ubuntu 26.04, GNOME 50, Wayland)

`pc help`, `pc <sub> -h` and the generated `KB/pc-cli.md` hold every verb; `skills/desktop/SKILL.md` the see-act-verify
loop. Below: the environment facts and pitfalls behind them.

## Findings (GNOME 50 Wayland)
- Screenshots work only through the portal (`bin/portal_shot.py`): `org.gnome.Shell.Screenshot` is AccessDenied,
  `gnome-screenshot -f` broken, `grim`/`scrot` absent. Fallback: `pc key shift+Print` → newest in ~/Pictures/Screenshots.
- ydotool reaches every window, but has no ABS axes: keep `org.gnome.desktop.peripherals.mouse accel-profile 'flat'`
  (speed 0.0) or absolute moves land elsewhere. `ydotool type` mistypes symbols on the `latam` layout, so `pc type`
  uses mutter RemoteDesktop keysyms. No need for Xorg.
- `pc open <url>` is `xdg-open` → Chrome with no flags: a cold start can pop "Choose password for new keyring"; read a
  `pc shot` before acting. Flags (`--no-first-run --no-default-browser-check --password-store=basic`, an empty
  `First Run` file in a fresh profile) need `google-chrome` directly. The default search engine is pinned by policy
  (`/etc/opt/chrome/policies/managed/default-search.json`).

## Window management (T08)
- `pc win` needs the extension `window-calls@domandoman.xyz` (D-Bus `org.gnome.Shell.Extensions.Windows`).
- Installing a Shell extension live on Wayland: `gnome-extensions install` + `enable` says "does not exist" (the running
  shell never rescans) and `ReloadExtension` is dead in GNOME 50. Works without a logout: `gdbus call --session --dest
  org.gnome.Shell --object-path /org/gnome/Shell --method org.gnome.Shell.Extensions.InstallRemoteExtension "<uuid>"`,
  then click Install in its dialog.
- Extension zips: `https://extensions.gnome.org/extension-query/?search=<name>` (`shell_version_map`, pk = version_tag),
  then `https://extensions.gnome.org/download-extension/<uuid>.shell-extension.zip?version_tag=<pk>`; the project's
  GitHub releases 404.

## Accessibility tree (T10)
- `toolkit-accessibility` is `true`, also a system default in `/etc/dconf/db/local.d/00-agents`.
- Role names here are `button`/`toggle button`, not `push button`. The a11y application name is not the `pc win`
  selector (`gnome-text-editor` vs `org.gnome.TextEditor`).
- GTK4 on Wayland gives `0,0` for `CoordType.SCREEN` (`a11y_tree.py` adds the window origin); window-calls
  `GetFrameBounds` throws: use `GetFrameRect`. Chrome's tree: `KB/quirks.md` "Chrome accessibility tree (T28b)".

## Finding text on screen (T09)
- OCR (`tesseract` CLI, `bin/ocr_find.py`) on this dark theme: binarize both polarities, never just invert; plain
  greyscale stays as one pass because binarizing distorts document text.

## Agent-first desktop profile (T28c)
- `pc mode` values are system defaults in `/etc/dconf/db/local.d/10-agent-mode`; lock, blank and idle are off in
  `/etc/dconf/db/local.d/00-agents` (`lockcheck.sh` prints `OK`).
- Keyring pre-answered: `~/.local/share/keyrings/{Default_keyring.keyring,default}` is a plaintext default keyring, so
  Chrome never asks for a keyring password. Owner-approved 2026-09-05: saved passwords are unencrypted on an already
  unencrypted disk, nobody else has physical access. Rollback: delete both files, restart `gnome-keyring-daemon.service`.

## Spotify
- Never screenshot Spotify: the snap is Electron with no AT-SPI tree; `pc spotify` covers every fact and action.
- `OpenUri`, `LoadContextUri` and `spotify --uri` are no-ops in this client: a specific track needs the Web API, whose
  client and refresh token live in the vault (`spotify-client`, `spotify-token`; `secret reissue spotify-client`).
- Rejected: `spotify_player`/`ncspot` (own librespot device, the desktop app stops being the player), `spotify-tui`
  (archived), Spotify MCP servers (same credentials, more weight).

## Machine state: `pc status` cache
- Slow probes are cached as parsed values in `$XDG_RUNTIME_DIR/pc-status/`: 60 s for what the sentinel repairs, 900 s
  (its tick) for what it only reads, 1 h SMART and DNS, 24 h compose counts. `--fresh` bypasses them; a reboot clears them.

## Owner notifications (`notify-owner`)
- The ntfy topic is the channel's password (public ntfy.sh), sealed in the vault (`ntfy`); never echo, log or push it.
  Root alarm units keep `/etc/agents/ntfy.env` so a hardware alarm does not depend on the broker. Log:
  `~/agents/log/notify.log`.
- Phone: the ntfy app, server `https://ntfy.sh`, subscribe to the topic (new one: `secret replace ntfy`); test
  `notify-owner -t test "hello"`.

## Rollback
- `/etc` is etckeeper: `sudo etckeeper commit "pre T<NN>"` before editing it. `baseline.sh` tars user config into
  `~/agent-work/backups/` before a change; restore with `tar xzf … -C ~` and `dconf load / < dconf.ini`.
