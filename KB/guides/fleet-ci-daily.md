# Nightly fleet CI: the ~/agents test suite on a timer

Index: nightly fleet suite: `bin/tests/run.sh --all -j 8` at 02:10 after `ci-window --quiet`, log ~/agents/log/fleet-ci/<date>.txt, red → one ci-autofix attempt per cause per 24 h, re-run, high push only if still red; `pc doctor` row fleet-ci with cpu vs 7-night median (T459, T862); `--recheck` red files alone (T853); ci-window busy while CI_UNITS run (T848); skip-unchanged per-test inputs + `--plan` (T849); real creative-ledger guard (T861) · triggers: fleet ci, nightly tests, run.sh, test suite timer, fleet-ci-daily, red suite, ci-autofix, ci-fix, doctor fleet-ci, recheck, CI_UNITS, busy ci unit, skip-unchanged, plan, skip inputs, apt deps, DEPS.tsv, real ledger, nightly cpu · skill: CLI fleet-ci-daily · verified 2026-10-20

A red suite is not a broken machine (doctor WARN, not FAIL). Load noise: re-run reds serially (`fleet-ci-daily --recheck`)
before calling ci-fix. A ticket still runs its own changed tests; this catches what nobody's ticket ran.
Mechanics (rerun scope, skip-unchanged inputs, serial tail, suite lock): `fleet-ci-daily --help`, `bin/tests/run.sh`.

## Pitfalls (measured)
- Load noise (2026-10-19): at 1-min load 17.2 five wall-budget files went red (pc-io, pc-net, pc-mutter, pcbench,
  no-person-hardcoded) and green at load 0.5.
- A `$` in a unit's `ExecStart` must be `$$` and `%` must be `%%`: `$$(date +%%F)` reaches bash as `$(date +%F)`.
  `systemd-run` does not expand `%h` (exit 127): pass `$HOME` from the shell.
- Units are copied, not linked: after editing `~/agents/units/fleet-ci-daily.*`, `cp` them to `~/.config/systemd/user/`
  and `systemctl --user daemon-reload`.
- A new test that calls `quiet-gate` goes on `bin/tests/quiet-gated.txt`: inside the 8-job pool the machine is never
  quiet and `quiet-gate --wait` ate the whole 170 s per-file timeout (mv-fog, mv-draft-speed, 2026-10-20).
- Tests that reach the real `systemctl` through `ci-window` export `CI_UNITS=`, else they wait up to 1800 s on a live
  CI unit (T848).
- Shell tests source `bin/tests/lib/assert.sh` instead of their own `ok()`: own shapes broke run.sh's failure lines (T475).
- awk prints a bare `m + 0` with `%.6g`: an mtime came out `1.79243e+09`, ~5,000 s off (T717); print epochs with `printf "%.3f"`.
- Skip-unchanged only sees inputs a skill names as `skills/<x>` or `agents/bin/<file>`; a tool reached by bare name on
  PATH is not an input, so its change waits for Sunday or `FLEET_CI_FULL=1`.
- A real cpp-ci, mv or scratchpad game-ci build beside the suite makes it FAIL on the real-ledger guard (T861, T904).

Code and tests: `bin/fleet-ci-daily`, `bin/ci-autofix`, `units/fleet-ci-daily.*`, `bin/tests/fleet-ci-daily.test.sh`.
