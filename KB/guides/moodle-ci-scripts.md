# Run a Moodle plugin's PHPUnit / Behat and check only the phpcs violations a change adds

Index: run a Moodle plugin's PHPUnit/Behat in its container with init only when stale, and list only the phpcs violations a change adds (T389); skill /moodle-ci · triggers: phpunit, behat, init.php, stale, initialised for different version, class not found, testsuite, phpcs, codechecker, new violations, scope-only, diff, work project, moodle test · verified 2026-10-20
Not for: the full Bitbucket mirror (`/moodle-ci full`).

## Pitfalls
- Run tests through `mtest`, not `vendor/bin/phpunit path/x_test.php`: without `--testsuite` a test whose base class another file
  `require_once`s fails with `Class "..._testcase" not found` (5 of 18 single-file runs).
- A branch switch changes plugin versions and stales the phpunit env; the reinit is a full reinstall (200–230 s on 4.5, 114 s on 5.2).
- phpcs-delta: a moved pre-existing violation is not new; a violation on an edited line is (the scope-only rule).
- Behat `--parallel` caps at 8: the shared selenium 3.141.59 has no session limit, but throughput flattens (6.7 nav/s at 8, 9 at 16).
- After a parallel install the env has no single behat site: every later behat run uses the run sites.
- Machine load from other agents dominates timing: compare runs back to back.

Pointer: `~/.claude/skills/moodle-ci/scripts/mtest`
