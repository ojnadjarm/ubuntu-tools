# Clear a stuck apport crash so apport-autoreport.service stops failing

Index: list /var/crash reports and archive a stuck set (ledgered move + reset-failed, `pc undo`) so apport-autoreport.service stops failing; whoopsie SSL upload failure is the root cause here (T490) · triggers: crash, apport, whoopsie, /var/crash, apport-autoreport, crash report, sigill, segfault, uploaded · skill: CLI pc crashes · verified 2026-10-20

Not for debugging the crash itself: read the `.crash` with `gdb` before archiving.

## Pitfalls
- Root cause here: whoopsie's upload fails with `SSL connect error`, so no `.uploaded` is written and the unit fails on every queued crash.
- Archiving one set changes `/var/crash`, which re-runs the unit at once on the others: archive every `queued` report, then read the unit back.
- A program that crashes on a known upstream bug: mark it ignored instead of archiving each dump
  (`python3 -I -c "import apport.report as a; r=a.Report(); r['ExecutablePath']='<exe>'; r.mark_ignore()"`; a package upgrade re-enables it).

Pointer: `~/agents/bin/pc-crashes`
