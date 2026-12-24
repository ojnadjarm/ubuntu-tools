# The nightly backup to the USB stick: check, restore, turn off
Words: backup, restore, restic, usb stick, lost laptop

Not for git code (pushed repos are their own backup). Protected projects are never backed up.

```bash
fleet-backup --check                     # restic, password, stick mounted, repo readable, nothing forbidden in it
fleet-backup list                        # snapshots
fleet-backup restore latest ~/finance/x.csv /tmp/r   # lands at /tmp/r$HOME/finance/x.csv
fleet-backup purge [--apply]             # take never-back-up paths out of old snapshots; dry run without --apply
tail ~/agents/state/fleet-backup/run.log # ok / skip / FAIL lines

pc units disable fleet-backup.timer --user --apply       # off; it prints the undo id
pc units enable fleet-backup.timer --user --now --apply

# A new machine: mount the stick, restore everything, copy by hand
sudo apt install restic; cd "/media/<user>/<stick-label>/fleet-backup"    # README.txt there has the same steps
restic -r restic --password-file restic-key.txt restore latest --target ~/restore
```

- Always in it: finance, invoices, memory, decisions, state, the project managers' briefs and state pages. Then the newest of the rest while it fits. Only the last snapshot stays (his word,
  26-12-04).
- Never in it: keys, tokens, passwords. One list, `never()` in `bin/fleet-backup`, plus `state/fleet-backup/never.local`. On a new machine make
  the logins and tokens again. `config.env` goes in with its values removed.
- Stick absent: the run ends well (`skip` in the log) and `backup_age` grows.

Code: `bin/fleet-backup`
