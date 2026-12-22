# The nightly run of all fleet tests and what to do when it is red
Words: fleet ci, nightly, red suite, recheck

A red suite is not a broken machine (doctor WARN, not FAIL). Load noise: re-run reds serially (`fleet-ci-daily --recheck`)
before calling ci-fix. A ticket still runs its own changed tests; this catches what nobody's ticket ran.
Mechanics (rerun scope, skip-unchanged inputs, serial tail, suite lock): `fleet-ci-daily --help`, `bin/tests/run.sh`.

- Units are copied, not linked: after editing `~/agents/units/fleet-ci-daily.*`, `cp` them to `~/.config/systemd/user/`
  and `systemctl --user daemon-reload`.
- Skip-unchanged only sees inputs a skill names as `skills/<x>` or `agents/bin/<file>`; a tool reached by bare name on
  PATH is not an input, so its change waits for Sunday or `FLEET_CI_FULL=1`.
- A real cpp-ci, mv or scratchpad game-ci build beside the suite makes it FAIL on the real-ledger guard.

Code: `bin/fleet-ci-daily`, `bin/ci-autofix`, `units/fleet-ci-daily.*`, `bin/tests/fleet-ci-daily.test.sh`.
