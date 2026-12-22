# Which runaway processes the sentinel closes
Words: sentinel, killed, runaway, hot browser, headless chrome

A process burned CPU or memory for hours and the sentinel missed it (add or tune a rule), or a `runaway killed|would kill|
restarted` line in `sentinel/state/sentinel.log`. Not for stuck `until/while … sleep` loops: guide wait-for-and-stuck-loops.

- Call `browser_close` at the end of every browser task: an idle headless Chrome sat 2.5 days on a WebGL page at 100-165 %
  of a core. A headed browser is the owner's and is never closed.
- A headless Chrome driven by a node script logs no Playwright call: at ≥ 50 % for 30 min it is closed too.

Code: `bin/sentinel-runaway` (rules 1-6), `bin/tests/sentinel-runaway.test.sh`.
