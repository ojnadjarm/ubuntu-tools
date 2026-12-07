# Daily ailearning full suite on a timer

Index: the ailearning suite (npm run ci:core + declutter of units changed since their last green run) daily at 01:00, full declutter weekly Sun 05:30 (--full), on an rsync copy (minus content/.render, out/), headless, --mute-audio, one push on a failure (T140, T340) · red runs go to one ci-fix agent attempt via ci-autofix before any push (T402) · triggers: ailearning, npm run ci, full suite, daily, nightly, weekly, declutter, changed units, ci, timer, e2e, test suite, mute-audio, ci-autofix, auto-fix, autofix, ci failed, fixer, ci-fix, load, contention, frame budget, ci-window, ci window, quiet machine · verified 2026-10-20

Agents run `npm run test:changed`, never the full suite; start no heavy run 00:50-01:50 (`ci-window && <cmd>`).

## Pitfalls
- Load ~14 from a night job doubled sheet-change first paint (504 vs ~130 ms) and failed two perf jobs (T407): the runner
  waits for load < 4 and re-runs contention reds when quiet. Thresholds are never loosened.
- Waits share one budget (`CI_DEADLINE`, T408): 3 waits × 1800 s once exceeded the unit's 10800 s timeout.
- `agent-run` pushes high when an agent exits non-zero: ci-autofix calls it with `AGENT_RUN_NO_PUSH=1` (T402).
- A hand run with an unknown flag once fell through to a real run and truncated the nightly log (F02): hand runs log to
  `ailearning-ci-manual.log` and never push.
- node is not on PATH in `bash -lc` (nvm loads only interactive): source `~/.nvm/nvm.sh`.
- rsync excludes `content/.render` (1.5 GB) and `out/` (1.3 GB): `cp -a` wrote 3.1 GB a night. The copy keeps `.git` for `hygiene`.
- Declutter of every unit takes ~30 min: the nightly runs only units changed since their green marker, oldest first;
  after a green hand run, `ailearning-ci-daily --mark <slug>`.
- Open flake (2/6): the last stop's "Your turn" cta races the watch's advance to the chooser; dumps in `~/agents/log/ailearning-ci-dumps/`.

Pointer: `~/agents/bin/ailearning-ci-daily`, `~/agents/bin/ci-autofix`
