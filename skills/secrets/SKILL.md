---
name: secrets
description: The fleet vault (`secret` CLI), leases only. Use for secret, API key, token, password, credential, vault, lease, Secrets line, add or rotate a secret, re-issue, leaked, scan for secrets, laptop died.
---

# secrets

`secret --help` gives every verb.

- You hold a lease, never a value: put `Secrets: <name>[, <name>]` in the brief (openrouter also needs `AI image grant: "<his words>"`) and
  the launcher leases it.
- Only he adds or replaces a secret. Send him `secret add <name> --class free|ruled|critical --used-in "<what>"` or `secret replace <name>`
  to type in a terminal, or the dashboard Vault page. Never ask for a value in chat.
- Never `cat` a secret file to see its shape; names only: `grep -oE '^[A-Za-z_][A-Za-z0-9_]*'`. One leaked that way.
- Names only in reports, tests, commits and logs; fixtures use `selftest-*` names on a temporary broker.
- Leak or dead laptop: `secret scan [--all]`, then `secret reissue <name>|--all`, then `owner-todo add` the owner step.
- After a vault code change: `sudo -n ~/agents/vault/install --apply`, `pc units restart fleet-vault --system --apply`,
  `secret list`.
  A restart of the broker drops the approvals that wait for him.
