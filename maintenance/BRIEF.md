Weekly maintenance for this machine. agent-run ran `maintenance-run`; exits 0, 3 and 4 end there, so you see another exit.

1. Read `~/agents/maintenance/state/last-summary.txt` and `last-apt.log` there; fix only the obvious and safe (a dpkg
   lock, a broken partial upgrade). Never reboot yourself: only `maintenance-run` may, through its gates.
2. Push once: `notify-owner -p high -t maintenance "…"`.
3. Write REPORT.md: the exit, the cause, what you did.
