# Changing an existing test: a declared step the lead reads (test-changes)

Index: changing an existing test is a declared step the lead reads: test-changes CLI (removed/weakened/skipped assertions, deleted/renamed tests vs a base or a ticket's commits), "Test changes" note format, agent-verify NEEDS REVIEW block, mci testchanges step + MCI_TEST_NOTE, stop hook line (T1591) · triggers: test changes, changed test, edited test, fake test, weakened assertion, skipped test, deleted test, markTestSkipped, frozen tests, sha256 tests, test review, needs review, MCI_TEST_NOTE, test-changes · skill /moodle-ci · verified 2026-11-17
Owner *intent* (2026-11-10): agents tend to "fake" tests, so a changed existing test needs a stated reason. Owner 2026-11-17
(ruling 1): "I just don't one a development that took 5 minutes becames 1 hour due to testing": test in proportion to the
change (`guide change-tiers`). The lead reads the note list; no second reviewer agent. New test files are free.

## Pitfalls
- `agent-verify` counts uncommitted test files only when the ticket claimed them, else only its `T<n>:` commits.
- Shell lines count as assertions only with `ok`/`nok`/`assert*`: a bare `[ … ]` before `&& ok` on the next line is not
  listed; read the diff of the file it names.
- `mci full` on a plugin that is its own fresh git repo: grunt red ("Permission denied" on `.git/objects`); `chmod -R u+w .git`.

Pointer: `bin/test-changes` (note format in `--help`), `agent-verify`, mci step `testchanges` (`MCI_TEST_NOTE`).
