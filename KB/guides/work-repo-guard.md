# Block agent git commit/push in work repos (work-repo-guard)

Index: `work-repo-guard status|install [--apply]`: agents (CLAUDECODE, HARNESS_AGENT, OPENCODE…) cannot commit, push, merge or rebase in protected repos (PROTECTED_<NAME>_REPOS, legacy WORK_REPO_ROOTS): ~/.gitconfig includeIf → fleet core.hooksPath (pre-commit/pre-push/reference-transaction, chains the repo's own hooks) plus a PreToolUse Bash deny in sleep-loop-block; owner by hand unaffected (T1251) · triggers: work repo, work project, git commit, git push, block commit, block push, git hooks, hooksPath, includeIf, no-verify, husky, agent git guard · skill: CLI work-repo-guard · verified 2026-11-09
Agents never commit, push, merge or rebase in the owner's work repos (roots: `PROTECTED_<NAME>_REPOS`; `guide
protected-projects`); the owner at his own terminal keeps full git. Adding a root: edit it, then `work-repo-guard install --apply`.

## Pitfalls
- Known gap: `push --no-verify`, `-c core.hooksPath=…`, `GIT_CONFIG_GLOBAL=/dev/null`, a repo-local core.hooksPath (husky) and
  other agent CLIs pass layer 1 (git hooks); only Claude Bash is stopped by layer 2.
- Prove the guard with `CLAUDECODE=1 git -C <repo> hook run pre-commit`; `git commit --dry-run` runs no hook.
- The owner typing `!git commit` inside a Claude session carries CLAUDECODE and is refused; his own terminal is not.

Pointer: `git-guard/guard.sh`, `bin/work-repo-guard`, `bin/tests/work-repo-guard.test.sh`.
