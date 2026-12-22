# Test at the change's tier: change-class, mci auto, the nightly safety net

Index: test what you changed: `change-class` maps a git diff to its highest class (docs, ui, content, logic, schema, engine, security) and names the tests of each changed file; `mci auto` runs that class's Moodle steps, Mooblox `vitest related`/`test:changed`, fleet `run.sh --only`; `tier-nightly` 03:30 runs the full suite of every project of ours that changed, fleet-ci-daily the fleet's (T1399, T2855); skill /moodle-ci · triggers: change class, change tier, tiers, which tests, skip tests, minor change, lang string, button text, test:changed, vitest related, mci auto, nightly full, safety net, run.sh --only, Class: engine · verified 2026-12-22

Not for releases: `mci full`, `npm run test:all` and `run.sh --all` stay the release gate.

## Pitfalls
- `vitest related` and tsc fail in a copy without `moodle/local/mooblox` (the client imports `character.json`): archive the whole repo.
- `version.php` is docs on purpose (every Mooblox deploy bumps it); the db/ files of the same diff carry schema.
- `tier-nightly` tests HEAD, a plugin in the dev env whose copy equals HEAD: with none it runs the style checks only and says so. `--dry-run` shows tonight's list.
- The Saturday `agent@code-review` swarm (03:00-06:36) is invisible to `heavy` and `ci-window`: vitest 77 s vs 31 s, 5 gate misses (12-05).
- A phpcs stub that reads stdin hangs `mci.test.sh`.

Pointer: `~/agents/bin/change-class` (`--help`), rules in `~/agents/.change-classes`
