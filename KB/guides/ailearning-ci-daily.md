# The learning site's nightly suite and what makes it red
Words: ailearning ci, nightly, red run

Agents run `npm run test:changed`, never the full suite; start no heavy run 00:50-01:50 (`ci-window && <cmd>`).

- Load ~14 from a night job doubled sheet-change first paint (504 vs ~130 ms) and failed two perf jobs: the runner
  waits for load < 4 and re-runs contention reds when quiet. Thresholds are never loosened.
- It works on a copy without `content/.render` and `out/`, and checks the crowding of changed lessons only: after a green run by hand,
  `ailearning-ci-daily --mark <slug>`.

Code: `~/agents/bin/ailearning-ci-daily`, `~/agents/bin/ci-autofix`
