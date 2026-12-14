# Secrets vault: use a credential without holding it, add one, re-issue one, prove none leaked

Index: every credential in the fleet-vault broker (own user, TPM-sealed, root store): agents get a lease from a brief's `Secrets:` line and the broker adds the value; classes free/ruled/critical; `secret list|log|grant|approve|add|replace`; `secret reissue --all` prints the re-issue checklist; `secret scan [--all]` proves 0 live values in logs; ~/agents/secrets retired (T1634) · triggers: secret, secrets, vault, api key, token, password, credential, lease, Secrets line, rotate, re-issue, reissue, leaked, leak scan, laptop died, credstore, fleet-vault, store secret, paste secret, save token, store api key, new credential · skill /secrets · verified 2026-11-11
Any task that needs an API key, token or password, a new or replaced value, a leak, a dead laptop. An agent never holds a value:
it gets a lease from a `Secrets: <name>` brief line. Not for local dev literals (`config.env`) or credentials a tool owns (gh
keyring, `~/.ssh`, Claude login): `secret reissue` lists those.

## Pitfalls
- Never `cat`/`sed` a secret file to see its shape: key names only (`grep -oE '^[A-Za-z_][A-Za-z0-9_]*'`). V9 leaked a config
  line into a transcript through a heredoc that ran an env file as code.
- A broker restart drops pending approvals: restart only with `pc units restart fleet-vault --system --apply`, after
  `sudo -n ~/agents/vault/install --apply` for a vault code change.
- `secret add` keeps every stdin line; the dashboard Vault page field is one line.
- A scan needle is the whole value, the secret keys of an env value and the secret half of `<id>:<secret>`; needles under
  8 bytes are skipped, so a URL or user name in an env value is no leak.

Pointer: `bin/secret`, `lib/vault/`, `vault/`, tests `bin/tests/vault-*.test.sh`, `claude-agent-token.test.sh`; skill `/secrets`.
