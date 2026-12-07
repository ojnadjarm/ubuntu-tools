# Can I push this repo? `push-ready <repo>` (one verdict line)

Index: "can I push?" for any repo in one read-only command: machine values (no-machine-values), secrets regex + ~/agents/secrets literals, junk not gitignored (node_modules/dist/mocks/qa/review/.env), large files; READY or NOT READY: <n> issues + list; per-repo allowlist (T394) · triggers: push, can I push, push ready, ready to push, gitignore, secrets scan, leak, machine values, large files, repo hygiene, before push, git push, agent push, commit and push, before commit push, personal repo · skill: CLI push-ready · verified 2026-10-20
Run before every push of a personal repo; read-only, it never pushes. Not for ~/agents tests (`no-machine-values.test.sh`).

## Pitfalls
- The worktree is scanned, not the staged blob: a fix you have not re-staged still reads clean.
- It sets `NO_MACHINE_VALUES_SKIP='^$'` so every file is scanned; set it yourself to keep the ~/agents `^bench/` exemption.
- A deliberate token in a test gets `# push-ready: test vector` on its own line; the marker covers that line only.
- `--untracked` matches names as text: a bare tool name in prose counts as naming `bin/<name>`, so in ~/agents nearly every
  untracked file is fleet-needed; a `-` row is a real orphan.
- Secret values with `://` or under 12 characters are not used as literals.
- Allowlist: `~/.config/pc-harness/push-ready.allow`, one `<repo-basename> <ERE on the issue line>` per line.

Pointer: `bin/push-ready`, `bin/tests/push-ready.test.sh`.
