# Clear crash reports that keep apport-autoreport failing (`pc crashes`)
Words: /var/crash, apport, whoopsie

Not for debugging the crash itself: read the `.crash` with `gdb` before archiving.

- Root cause here: whoopsie's upload fails with `SSL connect error`, so no `.uploaded` is written and the unit fails on every queued crash.
- Archiving one set changes `/var/crash`, which re-runs the unit at once on the others: archive every `queued` report, then read the unit back.
- A program that crashes on a known upstream bug: mark it ignored instead of archiving each dump
  (`python3 -I -c "import apport.report as a; r=a.Report(); r['ExecutablePath']='<exe>'; r.mark_ignore()"`; a package upgrade re-enables it).

Code: `~/agents/bin/pc-crashes`
