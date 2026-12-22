# Projects agents may not touch, and how to add one
Words: protected project, work project, work repo, never touch, git commit, git push, blocked push, hooks

A project is not ours to change (the work project, a future institutional one): agents never git-write its repos, never stop/start/
recreate its containers, never reap its files, and its failed units are "protected", not fleet failures.
Adding one is config only, no code. Not for owner data (`~/agent-work/owner`, backups: `PC_DISK_PROTECT`).

| Layer | Where | Role |
|---|---|---|
| Data | `config.env` `PROTECTED_PROJECTS` + `PROTECTED_<NAME>_{REPOS,PATHS,CONTAINERS,UNITS,WORDS}` | the only place names live |
| Matcher | `bin/pclib.sh` `protected_match`/`protected_entries`/`protected_ere` | pure bash; `PC_NOT_OURS` = the unit ERE |
| Clients | `bin/protected` CLI, `bin/protectedlib.py` (Python, fails closed) | for hooks, Python and other shells |
| Consumers | work-repo-guard + git-guard/guard.sh + PreToolUse hook (repo), pc docker (container), pc tmp/pc disk/tier-nightly (path, text), pc status/pc failures/pc stale/orchestrator-pulse (unit), os-survey, pc mem (text/container) | each refuses or labels by asking |

Kinds: `repo` (git roots), `path` (repos + PATHS), `container` (globs on container, compose project, env dir), `unit`
(systemd globs), `text` (words in free text, any case; default the name). Fallback: with `PROTECTED_PROJECTS` empty,
legacy `WORK_REPO_ROOTS` is project `work` (repos only).

```bash
# Add a project (e.g. an institutional one), in ~/.config/pc-harness/config.env:
#   PROTECTED_PROJECTS="<project> <name>"
#   PROTECTED_<NAME>_REPOS="~/<repo-root>"   PROTECTED_<NAME>_CONTAINERS="<name>*"   PROTECTED_<NAME>_UNITS="<name>*"
protected list                                  # project, kind, entries
protected match container <name>-db-1           # prints the project; exit 1 when not protected
work-repo-guard install --apply                 # new REPOS roots need the git include once
work-repo-guard status
CLAUDECODE=1 git -C <repo> hook run pre-commit  # safe proof: exit 1, names the project
bash ~/agents/bin/tests/protected.test.sh
```
Carry the guard to another Claude install (do not install from here):
1. Copy `bin/pclib.sh`, `bin/env.sh`, `bin/protected`, `bin/work-repo-guard`, `git-guard/` (hooks are symlinks to `guard.sh`) and
   `hooks/bash-rules.py` + `hooks/bash-rules.tsv` + `hooks/work_repo_git.py`, keeping the `bin/`, `git-guard/`, `hooks/` siblings.
2. Write the `PROTECTED_*` keys into that machine's `~/.config/pc-harness/config.env` (or point `HARNESS_CONFIG` at a file).
3. Run `work-repo-guard install --apply` there (gitconfig includeIf → core.hooksPath).
4. Register `hooks/bash-rules.py` as a `PreToolUse` hook with matcher `Bash` in that install's `~/.claude/settings.json`.

- Tests with a temp HOME have no config.env: they must set a fixture (`PROTECTED_PROJECTS=… PROTECTED_<N>_…`).
- The git guard stops Claude and git hooks here; other agent CLIs are not covered. He types `!git commit` inside a Claude session and is refused
  too: his own terminal is not. `git commit --dry-run` runs no hook, so prove the guard with the `hook run` line above.
- Text words must not be common: legacy `work` has none, or every `agent-work` path would be skipped by pc tmp.
- Docker rows match `container` globs exactly (`4.5` is not `4.55`); text EREs are lowercase, match lowercased values.

Code: `bin/pclib.sh`, `bin/protected`, `git-guard/`.
