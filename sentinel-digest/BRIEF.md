Daily 08:00 digest of the last 24 h on this machine. Read only, then report.

1. Gather with `sentinel-digest-gather --dry-run`: the draft REPORT (incidents, runaway lines, agent runs, tokens and
   top 3 sinks, disk/battery/SMART trend against `state/history.tsv`, doctor FAIL rows) and the draft push.
   Add what is worth his eye that it misses (failed units, swap, a trend).
2. Append one line to `state/history.tsv`: date, disk%, battery%, incident count, agent runs,
   smart, wear%, bhealth%.
3. Overwrite `REPORT.md`: incidents and how they ended, runaway kills and sightings (they never push, only
   reported here), agent runs and exits, disk/battery trend with SMART wear and battery health, only the doctor
   FAIL rows, what the owner should decide.
4. Exactly one push: `notify-owner -t "daily digest" "<summary>"`; nothing happened: one line, all green.
No changes to the machine.

`agent@sentinel` is off on purpose (`sentinel-check.timer` escalates to it); never flag it as missing monitoring.
