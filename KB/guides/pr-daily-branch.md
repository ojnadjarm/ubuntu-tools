# Daily integration branch: every open PR of a repo merged into one branch for a single review

Index: `pr-daily-branch <clone> [--test CMD] [--apply]`: one branch per day (`liaison/diaria-<date>`) from main with every open dev PR merged `--no-ff` in a side worktree, resumable after a conflict, tests, plain push (never forced), then one PR to review (T1435) · triggers: daily branch, rama diaria, integration branch, unmerged PRs, open PRs piling up, merge all PRs, collab PR review · skill: CLI pr-daily-branch · verified 2026-11-09

Not for stacking a PR on another (branch from that PR) or updating one PR (merge `origin/main` into it). When to run it per project: `discord-liaison/projects.json` rule `daily`.

## Pitfalls
- After a conflict (exit 3) resolve in the kept worktree, `git commit --no-edit`, re-run with the printed `--name`: without it a re-run after 00:00 UTC starts the next day's branch.
- Every PR bumps the same service-worker cache constant (#11 `ten-v7`, #12 `ten-v8`): keep the higher name and the union of the asset lists; say so in the daily PR.
- Adding a PR later: re-run with `--name`, then retitle with `gh api -X PATCH repos/<owner>/<repo>/pulls/<n> -f title=…`: `gh pr edit` fails with the "Projects (classic)" GraphQL error.
- Merging the daily PR marks its PRs merged; merging them one by one leaves the daily PR empty: close it.

Pointer: `bin/pr-daily-branch`
