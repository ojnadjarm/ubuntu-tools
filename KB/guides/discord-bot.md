# The family and friends forum bot: approval, sandbox, token
Words: discord bot, approved tag, gateway

Conversation in #foro: guide `discord-liaison`. With `DISCORD_FORUM_REPLIES=liaison` the bot only tags and nudges; the
owner's ✅ writes `state/approvals/<message>.json` for the liaison. A Discord bridge into an interactive Claude session is
the official `discord@claude-plugins-official` channel plugin, not this (rejected here: full-session tools for untrusted posts).

- Three processes: Discord-only netproxy → bot in bwrap (no token, own net namespace) → runner outside (`claude -p --tools ""`
  for answers, `agent-exec` for approved work in `work/<job>/`, which the bot cannot see). Bot and runner both check approval; fail closed.
- Approval = the `approved` tag set by the owner himself (proved only by the audit log), his ✅, or `DISCORD_ALLOWLIST` (empty).
- Vault: the gateway is the system unit `discord-bot-gateway.service` under its own user `fleet-discord` (a
  same-user unit leaks its credential by the host path), `LoadCredentialEncrypted`, `PrivateNetwork=yes`. Every other caller
  reaches REST through the broker with a lease (`Secrets: discord-bot-token` in a BRIEF.md). A replaced token reaches the
  gateway at its next start: the old one fails 4004, the unit restarts after 60 s.

```bash
discord-bot status | setup | invite | read [thread-id] | test | selftest   # setup: exit 3 + the missing item
discord-bot post <thread-id> <text…> | discord-bot post --new <title> <text…>
sudo -n ~/agents/discord-bot/install [--apply|--remove]   # gateway + netproxy system units, /opt copy, state ACL
pc units restart discord-bot-gateway --system --apply
journalctl --user -u discord-bot -n 50; journalctl -u discord-bot-gateway -n 50
```

- `claude -p --system-prompt-file` still adds a note with the account e-mail: the sanitizer strips every e-mail. `--bare` needs an API key.
- The fleet adapter treats `AGENT_TOOLS=""` as unset (→ Bash,Read,Edit,Write), so tool-less answers call `claude --tools ""` directly.
- Writes to `/etc` or `$HOME` inside bwrap succeed on the sandbox's tmpfs; the selftest checks from outside (9 targets).
- THREAD_UPDATE carries no actor: who set a tag is only in the audit log (View Audit Log, 128); without it the tag path fails
  closed (403 50013) and only ✅ approves.
- The app was `bot_public: true`: the bot leaves any guild but `DISCORD_GUILD_ID`; turn off Public Bot in the Developer Portal.

Code: `~/agents/discord-bot/`.
