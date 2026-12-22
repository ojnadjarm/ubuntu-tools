# May this repo be pushed? (`push-ready <repo>`)
Words: push, can I push, ready to push, secrets, leak, gitignore, large files

Run before every push of a personal repo; read-only, it never pushes. Not for ~/agents tests (`no-machine-values.test.sh`).

- The worktree is scanned, not the staged blob: a fix you have not re-staged still reads clean.
- It sets `NO_MACHINE_VALUES_SKIP='^$'` so every file is scanned; set it yourself to keep the ~/agents `^bench/` exemption.
- A deliberate token in a test gets `# push-ready: test vector` on its own line; the marker covers that line only.
- `--untracked` matches names as text: a bare tool name in prose counts as naming `bin/<name>`, so in ~/agents nearly every
  untracked file is fleet-needed; a `-` row is a real orphan.
- Secret values with `://` or under 12 characters are not used as literals.
- Allowlist: `~/.config/pc-harness/push-ready.allow`, one `<repo-basename> <ERE on the issue line>` per line.

Code: `bin/push-ready`, `bin/tests/push-ready.test.sh`.
