# Free space in ~/agent-work (`pc disk`)
Words: disk full, disk space, duplicates, old venvs

Not for /tmp (`pc tmp`). It runs daily by itself: `pc-disk-reclaim.timer` (03:40, ledger ids in `pc units log pc-disk-reclaim.service`).

```bash
pc disk dupes ~/agent-work                  # groups, extra copies, MB
pc disk reclaim ~/agent-work                # dry run: ACTION PATH MB REASON
nice -n 19 ionice -c3 pc disk reclaim ~/agent-work --apply   # one pc undo id per action
```
`PC_DISK_MIN_MB` (default 5) lowers the dupe floor: 0.25 MB found 383 MB vs 107 MB.

- Copies younger than 24 h stay (486 MB on 2026-10-21): re-run the next day.
- A deleted venv leaves `<tree>.freeze.txt` so `pc undo` prints a recreate command with requirements.
