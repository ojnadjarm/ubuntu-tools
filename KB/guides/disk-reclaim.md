# Shrink ~/agent-work: hardlink duplicates, drop done tickets' venvs, compress old traces (`pc disk`)

Index: shrink ~/agent-work: hardlink duplicate copies, delete venv/node_modules/.godot of done tickets, zstd big old traces; refuses owner/, games build, claims; one pc undo id per action (T1111) · triggers: disk, disk space, agent-work size, duplicates, dupes, hardlink, venv, node_modules, reclaim, compress, zstd · skill: CLI pc disk · verified 2026-10-21

Ticket: T1111 · Last verified: 2026-10-21 (`bin/tests/pc-disk.test.sh` 39/39, live apply 20,409 → 19,248 MB)

## When to use
Not for /tmp (`pc tmp`). It runs daily by itself: `pc-disk-reclaim.timer` (03:40, ledger ids in `pc units log pc-disk-reclaim.service`).
fdupes/rdfind/jdupes were rejected: they know nothing of tickets, claims or the undo ledger.

## Exact commands
```bash
pc disk dupes ~/agent-work                  # groups, extra copies, MB
pc disk reclaim ~/agent-work                # dry run: ACTION PATH MB REASON
nice -n 19 ionice -c3 pc disk reclaim ~/agent-work --apply   # one pc undo id per action
```
`PC_DISK_MIN_MB` (default 5) lowers the dupe floor: 0.25 MB found 383 MB vs 107 MB.

## Pitfalls (measured)
- uv venvs share hardlinks: two .venv trees of 211 + 200 MB were 211 + 8 MB together. Tree MB counts each inode once.
- Idle = newest file mtime, never a dir mtime: a declutter move touched every ticket dir.
- A dir named `venv` is not always a venv (Blender's bundled stdlib has one): only dirs with pyvenv.cfg go.
- Copies younger than 24 h stay (486 MB on 2026-10-21): re-run the next day.
- A deleted venv leaves `<tree>.freeze.txt` so `pc undo` prints a recreate command with requirements.
