# Be told when something long ends (`wait-for`)
Words: wait, waiting, poll, background job, sleep loop, stuck, hang, timeout

You started something long (a build, a render, a subagent's log) and need to be told when it ends: `wait-for` in a background
Bash call (`run_in_background`); the call returning is the notification. It has no timeout by design (owner 2026-09-23).
Nothing else to do meanwhile (most sub-agents and headless runs): the same call in the foreground with Bash `timeout: 600000`.
Without it Bash cuts the call at 120 s, and the wait becomes a row of `sleep 118` turns.
Not for the desktop: windows, focus or on-screen text are `pc wait-for`.

- Pass `--job <pid>` when you have it: `--file` alone sees a dead job only after a 15-min stall. If you start X, `X & p=$!`.
- `--until` runs `bash -c` every poll (default 10 s): keep the condition cheap, raise `--every` for heavy checks.
- A `Type=oneshot` unit is `activating`, not `active`, while it runs: `! systemctl is-active` holds at once. Wait on
  `--pid "$(systemctl --user show -p MainPID --value X.service)"`.
- A wrapper's exit code hides wait-for's (`wait-for …; tail -1 f` exits as `tail`): read its last line or `echo rc=$?` right after.
Code: `bin/wait-for`, `bin/sentinel-waits`; an unbracketed `pgrep -f`/`pkill -f` in `--until` is refused
(`bin/tests/wait-for.test.sh`).
