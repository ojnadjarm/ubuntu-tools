# Merge a repo's open PRs into one branch for one review
Words: daily branch, open PRs

Not for stacking a PR on another (branch from that PR) or updating one PR (merge `origin/main` into it). When to run it per project: `discord-liaison/projects.json` rule `daily`.

- After a conflict (exit 3) resolve in the kept worktree, `git commit --no-edit`, re-run with the printed `--name`: without it a re-run after 00:00 UTC starts the next day's branch.
- PRs that bump the same service-worker cache number: keep the higher one and all the files of both lists.
- Adding a PR later: re-run with `--name`, then retitle with `gh api -X PATCH repos/<owner>/<repo>/pulls/<n> -f title=…`: `gh pr edit` fails with the "Projects (classic)" GraphQL error.
- Merging the daily PR marks its PRs merged; merging them one by one leaves the daily PR empty: close it.

Code: `bin/pr-daily-branch`
