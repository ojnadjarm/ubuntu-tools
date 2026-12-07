# Wait on a background job, and how the sentinel catches stuck wait loops

Index: wait on a background job with wait-for; how sentinel-waits kills stuck sleep loops (T67) · triggers: wait, waiting, sleep loop, until, while, poll, polling, background job, pid, log match, sentinel, reaper, stuck, runaway, orphan, background, agent, hang, hung, frozen, never ends, timeout, wait loop, dash front, hook latency · verified 2026-11-09
You started something long (a build, a render, a subagent's log) and need to be told when it ends: `wait-for` in a background
Bash call (`run_in_background`); the call returning is the notification. It has no timeout by design (owner 2026-09-23).
Not for the desktop: windows, focus or on-screen text are `pc wait-for`.

## Pitfalls
- Pass `--job <pid>` when you have it: `--file` alone sees a dead job only after a 15-min stall. If you start X, `X & p=$!`.
- `--until` runs `bash -c` every poll (default 10 s): keep the condition cheap, raise `--every` for heavy checks.
- A `Type=oneshot` unit is `activating`, not `active`, while it runs: `! systemctl is-active` holds at once. Wait on
  `--pid "$(systemctl --user show -p MainPID --value X.service)"`.
- A wrapper's exit code hides wait-for's (`wait-for …; tail -1 f` exits as `tail`): read its last line or `echo rc=$?` right after.
- A deliberate loop fixture (reaper tests) goes in a script file run with `bash f.sh`: the PreToolUse hook denies it inline.

Pointer: `bin/wait-for`, `bin/sentinel-waits`; hand-written sleep loops are denied by `hooks/sleep-loop-block.py`, an
unbracketed `pgrep -f`/`pkill -f` in `--until` is refused (`bin/tests/wait-for.test.sh`).
