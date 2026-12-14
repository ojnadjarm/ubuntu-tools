# Store a credential without pasting it into chat (owner-secret)

Index: no-echo front end: a vault registry name goes to `secret add|replace`; a new credential is `secret add <name> --class free|ruled|critical --used-in TEXT` (vault, T1634), not this; any other name still lands as a legacy file ~/agents/secrets/<name>, mode 600, refuses overwrite without --replace (T422) · triggers: owner-secret, no echo, legacy secret file, secrets dir · skill: CLI owner-secret · verified 2026-12-12

A new credential: send him `secret add <name> --class .. --used-in ..` to type in a terminal (no echo), never ask for it in chat. `owner-secret <name>` forwards a vault registry name (`secret known <name>`) to `secret add`/`replace`; any other name becomes a file in the retired ~/agents/secrets, for a tool that still reads that file only. Not for keyring secrets (`secret-tool`) or multi-key `.env` files.

## Pitfalls
- The file ends with one newline: read it with `$(<file)`.

Pointer: `bin/owner-secret`
