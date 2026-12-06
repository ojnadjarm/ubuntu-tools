# Store a credential without pasting it into chat (owner-secret)

Index: store a password/token typed with no echo in ~/agents/secrets/<name>, mode 600, atomic, never printed; refuses overwrite without --replace (T422) · triggers: secret, password, token, credential, rotate token, paste secret, store secret, api key, secrets dir · skill: CLI owner-secret · verified 2026-10-20

Ticket: T422 · Last verified: 2026-10-20 by T846 audit (`--help`, umask/`mv -f`/`ln` in source); 2026-10-19 by bin/tests/owner-secret.test.sh (26 cases, fixture HOME, real pty)

## When to use
The owner (or an agent relaying him) must hand over a password or token: send him `owner-secret <name>` to type in a terminal, never ask for it in chat. Not for keyring secrets (`secret-tool`) or `.env` files with several keys.

## The path we took
Survey: `systemd-ask-password` (no-echo prompt, prints to stdout), `pass`/`secret-tool` (keyring, not files), bash `read -rs`. Chosen: one bash CLI on `read -rs`, because consumers read plain files in `~/agents/secrets`. Flow: validate name → refuse an existing file unless `--replace` → read (no-echo on a tty, first line of stdin otherwise) → `mktemp` in the same dir, umask 077, mode 600 → publish with `mv -f` (`--replace`) or `ln` (atomic no-clobber).

Vault names (T1634-V2): a name that is a row of the installed vault registry (`secret known <name>` exits 0) is not
written to a file: `owner-secret` hands it to `secret add` (or `secret replace` with `--replace`), which seals it
through the `fleet-vault` broker. Every other name keeps the file flow above.

## Exact commands
```bash
owner-secret discord-bot-token            # prompts, no echo; exit 1 if it exists
owner-secret --replace discord-bot-token  # rotate
some-cmd | owner-secret name              # piped: first line only
bash ~/agents/bin/tests/owner-secret.test.sh
```

## Pitfalls (measured)
- A pty echo check needs a control: `script -qec "bash -c 'read -r v'"` does echo the value, so the "no echo" case is meaningful (2026-10-19).
- Names: letters, digits, `. _ -`, no leading dot; `../x`, `.x`, `a/b`, `` exit 2. An empty value exits 1 and writes nothing.
- The file ends with one newline; read it with `$(<file)` to strip it.

## Links
- Code: ~/agents/bin/owner-secret
- Tests: bash ~/agents/bin/tests/owner-secret.test.sh
