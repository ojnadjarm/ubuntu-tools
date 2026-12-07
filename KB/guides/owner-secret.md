# Store a credential without pasting it into chat (owner-secret)

Index: store a password/token typed with no echo in ~/agents/secrets/<name>, mode 600, atomic, never printed; refuses overwrite without --replace (T422) · triggers: secret, password, token, credential, rotate token, paste secret, store secret, api key, secrets dir · skill: CLI owner-secret · verified 2026-10-20

Send him `owner-secret <name>` to type in a terminal, never ask for it in chat. A vault registry name (`secret known <name>`) goes to `secret add`/`replace`, not a file. Not for keyring secrets (`secret-tool`) or multi-key `.env` files.

## Pitfalls
- The file ends with one newline: read it with `$(<file)`.

Pointer: `bin/owner-secret`
