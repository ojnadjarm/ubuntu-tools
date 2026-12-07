---
name: secrets
description: The fleet's secrets vault (fleet-vault broker, `secret` CLI). Use for "secret", "API key", "token", "password", "credential", "vault", "lease", "Secrets: line", "add a secret", "rotate", "re-issue", "leaked", "scan for secrets", "laptop died". Agents hold a lease, never a value.
---

Triggers: secrets vault, fleet-vault, secret list, secret grant, secret scan, secret reissue, owner-secret, credstore.

# secrets

`secret --help` gives every verb. Agents hold a lease, never a value: put `Secrets: <name>[, <name>]` in the brief
(openrouter also needs `AI image grant: "<quote>"`); the launcher leases it. Only the owner adds or replaces a secret
(`owner-secret <name>` or the dashboard Vault page). Names only in reports, tests, commits and logs; fixtures use
`selftest-*` names on a temp broker.
- Leak or dead laptop: `secret scan [--all]`, then `secret reissue <name>|--all`, then `owner-todo add` the owner step.
- After a vault code change: `sudo -n ~/agents/vault/install --apply`, `pc units restart fleet-vault --system --apply`,
  `secret list`.
