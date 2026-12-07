# Discord forum bot "agents": requests, approval, sandboxed answers, the vault token

Index: the family/friends Discord forum bot "agents": forum posts as requests, tags new/accepted/in progress/done, tool-less Claude answers, real work only after the owner's approved tag or ✅ (liaison mode: his ✅ goes to the project's manager, T1546-M2), gateway as a system unit under its own user with the token from the vault (T1634-V8), Discord-only netproxy + runner outside (T348) · triggers: discord, discord bot, forum, forum channel, friends, family, requests, approve, approved tag, discord-bot status, post to discord, sandboxed bot, bwrap bot, discord token, discord-bot-gateway · skill: CLI discord-bot · verified 2026-11-11

Ticket: T348, T361, T448, T1546-M2, T1634-V8 · Last verified: 2026-11-11 (vault fixture tests, `vault-unit.test.sh`)

## When to use
Conversation in #foro: guide `discord-liaison`. With `DISCORD_FORUM_REPLIES=liaison` the bot only tags and nudges; the
owner's ✅ writes `state/approvals/<message>.json` for the liaison. A Discord bridge into an interactive Claude session is
the official `discord@claude-plugins-official` channel plugin, not this (rejected here: full-session tools for untrusted posts).

## The path we took
- Three processes: Discord-only netproxy → bot in bwrap (no token, own net namespace) → runner outside (`claude -p --tools ""`
  for answers, `agent-exec` for approved work in `work/<job>/`, which the bot cannot see). Bot and runner both check approval; fail closed.
- Approval = the `approved` tag set by the owner himself (proved only by the audit log), his ✅, or `DISCORD_ALLOWLIST` (empty).
- Vault (T1634-V8): the gateway is the system unit `discord-bot-gateway.service` under its own user `fleet-discord` (a
  same-user unit leaks its credential by the host path), `LoadCredentialEncrypted`, `PrivateNetwork=yes`. Every other caller
  reaches REST through the broker with a lease (`Secrets: discord-bot-token` in a BRIEF.md). A replaced token reaches the
  gateway at its next start: the old one fails 4004, the unit restarts after 60 s.

## Exact commands
```bash
discord-bot status | setup | invite | read [thread-id] | test | selftest   # setup: exit 3 + the missing item
discord-bot post <thread-id> <text…> | discord-bot post --new <title> <text…>
sudo -n ~/agents/discord-bot/install [--apply|--remove]   # gateway + netproxy system units, /opt copy, state ACL
pc units restart discord-bot-gateway --system --apply
journalctl --user -u discord-bot -n 50; journalctl -u discord-bot-gateway -n 50
```

## Pitfalls (measured)
- systemd-run checks ExecStart on the host before the unit's mounts: a path visible only through BindPaths= fails "Failed to
  find executable"; wrap it in `/bin/sh -c`. BindPaths= from /home works under ProtectHome=yes.
- `claude -p --system-prompt-file` still adds a note with the account e-mail: the sanitizer strips every e-mail. `--bare` needs an API key.
- The fleet adapter treats `AGENT_TOOLS=""` as unset (→ Bash,Read,Edit,Write), so tool-less answers call `claude --tools ""` directly.
- Writes to `/etc` or `$HOME` inside bwrap succeed on the sandbox's tmpfs; the selftest checks from outside (9 targets).
- THREAD_UPDATE carries no actor: who set a tag is only in the audit log (View Audit Log, 128); without it the tag path fails
  closed (403 50013) and only ✅ approves (T361).
- The app was `bot_public: true`: the bot leaves any guild but `DISCORD_GUILD_ID`; turn off Public Bot in the Developer Portal.
- discord.py's reconnect backs off up to 1024 s and does not retry a failed login (DNS at boot exited the unit).
  `gateway.stay_connected` reconnects on a fresh client, 1 … 60 s (T448). A drop re-IDENTIFIES: gap events are not replayed.
- 0 guilds or the Message Content intent off: `setup` exits 3, the unit retries every 60 s. Only channel type 15 is a forum.

## Links
- Code: `~/agents/discord-bot/`, CLI `~/agents/bin/discord-bot`; tests `discord-bot test`, `bin/tests/discord-bot.test.sh`
- Design: `$AGENT_WORK/research/2026-10-15/T348/architecture.md`
