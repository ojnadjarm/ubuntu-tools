# Runaway processes the sentinel kills, and forgotten headless browsers

Index: what sentinel-runaway kills or restarts (rules 1-6) and how rule 6 closes a hot headless Chrome no Playwright call drives (T113) · triggers: sentinel, runaway, kill, cpu, hot, idle, browser, chrome, headless, playwright, webgl, swiftshader, leak, gpu-process · skill /browser · verified 2026-11-09
A process burned CPU or memory for hours and the sentinel missed it (add or tune a rule), or a `runaway killed|would kill|
restarted` line in `sentinel/state/sentinel.log`. Not for stuck `until/while … sleep` loops: guide wait-for-and-stuck-loops.

## Pitfalls
- Call `browser_close` at the end of every browser task: an idle headless Chrome sat 2.5 days on a WebGL page at 100-165 %
  of a core. A headed browser is the owner's and is never closed.
- A headless Chrome driven by a node script logs no Playwright call: at ≥ 50 % for 30 min it is closed too.
- Fixtures use pids above `pid_max` (FLEET §5.6) and pin the clock with `SENTINEL_RUNAWAY_NOW` + `sync_uptime`: two `date`
  calls made the strike fixtures flake 1 run in 5-20 (T115).

Pointer: `bin/sentinel-runaway` (rules 1-6), `bin/tests/sentinel-runaway.test.sh`.
