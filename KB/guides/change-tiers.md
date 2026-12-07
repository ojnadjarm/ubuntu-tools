# Test at the change's tier: change-class, mci auto, the nightly safety net

Index: test at the change's tier: `change-class` maps a git diff to its highest class (docs, ui, content, logic, schema, engine, security, full) and its checks; `mci auto` runs that class's Moodle steps (lang skips PHPUnit), Mooblox `vitest related`/`test:changed`, fleet `run.sh --only`; `tier-nightly` 03:30 (Mooblox perf gate on HEAD, `mci full` on the day's plugins) + fleet-ci-daily are the safety net (T1399); skill /moodle-ci · triggers: change class, change tier, tiers, which tests, skip tests, minor change, lang string, button text, perf gate, test:changed, vitest related, mci auto, nightly full, safety net, run.sh --only, Class: engine · verified 2026-10-26

Not for releases: `mci full`, `npm run test:all` and a full `run.sh` stay the release gate.

## Pitfalls
- `vitest related` and tsc fail in a copy without `moodle/local/mooblox` (the client imports `character.json`): archive the whole repo.
- A copy without the repo's `.gitignore` classifies `node_modules/` as 7,189 unknown files: `full`.
- `version.php` is docs on purpose (every Mooblox deploy bumps it); the db/ files of the same diff carry schema.
- `tier-nightly` covers only plugins run through `mci`; a plugin tested with `mtest` alone waits for the next mci run.
- The Saturday `agent@code-review` swarm (03:00-06:36) is invisible to `heavy` and `ci-window`: vitest 77 s vs 31 s, 5 gate misses (12-05).
- A phpcs stub that reads stdin hangs `mci.test.sh`.

Pointer: `~/agents/bin/change-class` (`--help`), rules in `~/agents/.change-classes`
