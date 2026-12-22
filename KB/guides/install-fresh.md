# Prove install.sh on a clean Ubuntu container
Words: install, uninstall, new machine

Prove install.sh changes in the fresh-box test, never by running uninstall.sh on the host. For `--links` alone,
`bin/tests/bin-links.test.sh` is faster; `install.sh --plan` previews without a container. Flags (`--suite`, `--skills`,
`--gamedev`, `SUITE_ONLY`): the head of `bin/tests/install-fresh.sh`. Image build needs network once; images
`install-fresh:<ver>` stay cached (~0.7 GB).

- A config.env value with a space must be quoted (it is sourced by bash).
- Untracked files a clone lacks fail in the box only (`line N:` errors): bin/quiet-gate broke 7 tests, `bin/tests/lib/`
  6 more; the owner must `git add` them.
- On 26.04 `could not enable claude-orchestrator.service` is expected (no claude/tmux in the image).
- `moodle52-cron`, `moodle45-cron` stay out of `units/` by decision (per-env container names, T474).
- On 24.04 `localsearch` and `tinysparql` do not exist (tracker3 instead): drop them from the apt line there.

Code: `install.sh`, `uninstall.sh`, `bin/tests/install-fresh.sh`, `bin/DEPS.tsv`, `bin/tests/deps-manifest.test.sh`.
