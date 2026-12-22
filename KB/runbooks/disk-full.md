# Runbook: disk over 85 % (pc status FAIL resources.disk_root)

1. Where: `df -h /` then `sudo ncdu -x /` (or `du -xhd1 / 2>/dev/null | sort -h | tail`).
2. Usual suspects, cheapest first:
   - `docker system df` -> `docker image prune -f` and `docker builder prune -f`. Never `--volumes`, never
     `docker volume prune`: the Moodle databases live there, also those of stopped sites.
   - journald: `journalctl --disk-usage` -> `sudo journalctl --vacuum-size=500M`.
   - apt cache: `sudo apt clean`.
   - `~/.cache` (playwright browsers, npm): `du -xhd1 ~/.cache | sort -h | tail`.
3. `~/agent-work/backups` is the owner's (contract 5.4): tell him its size, never delete there.
4. Verify: `pc status --check` exit 0, and tell the owner what was deleted with `notify-owner`.
