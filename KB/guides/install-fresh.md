# Prove install.sh / uninstall.sh on a fresh machine (Ubuntu container with systemd)

Index: prove install.sh + uninstall.sh end to end on fresh Ubuntu 24.04/26.04 containers (systemd PID 1, --network none, tracked files only, fixture config.env): exit 0, harness context, pc status --json, guide, 0 links + 0 units after uninstall (T456) · triggers: install.sh, uninstall.sh, fresh install, fresh machine, new machine, container, docker systemd, portability, clean install, uninstall residue, ubuntu 26.04 · skill: CLI bin/tests/install-fresh.sh · verified 2026-10-20

Prove install.sh changes in the fresh-box test, never by running uninstall.sh on the host. For `--links` alone,
`bin/tests/bin-links.test.sh` is faster; `install.sh --plan` previews without a container. Flags (`--suite`, `--skills`,
`--gamedev`, `SUITE_ONLY`): the head of `bin/tests/install-fresh.sh`. Image build needs network once; images
`install-fresh:<ver>` stay cached (~0.7 GB).

## Pitfalls (measured)
- A config.env value with a space must be quoted (it is sourced by bash).
- Untracked files a clone lacks fail in the box only (`line N:` errors): bin/quiet-gate broke 7 tests, `bin/tests/lib/`
  6 more; the owner must `git add` them.
- systemd exits silently without the cgroup remount; `--cap-add SYS_ADMIN` alone is not enough, the docker-default
  AppArmor profile blocks it (hence `apparmor=unconfined`).
- `systemctl is-system-running --wait` right after `docker run` fails with "Failed to connect to bus": poll until
  `running|degraded`.
- `docker exec` sets no `USER`: scripts must default it (`id -un`).
- On 26.04 `could not enable claude-orchestrator.service` is expected (no claude/tmux in the image).
- `moodle52-cron`, `moodle45-cron` stay out of `units/` by decision (per-env container names, T474).
- docker `--tmpfs /tmp` is noexec, so run.sh puts TMPDIR under `/run/user/<uid>`; a bwrap `--tmpfs /run` then hides the
  test's own `mktemp -d` dir unless it binds it back.
- run.sh's nested TMPDIR makes tmux socket paths > 108 bytes: keep TMUX_TMPDIR in a short `mktemp -d /tmp/tmx.XXXXXX`.
- Plain `docker cp` of a node dir fails on the `bin/corepack` symlink: stream with `tar | docker cp -`.
- vmaf drops to 1 thread under load (170 s timeout at host load 39): the box SKIPs mv-quality.
- `--gamedev` hits the vcpkg cache only in the release matching the host (vcpkg hashes gcc and its cmake into every ABI).
  flip-evaluator has no cp314 wheel (needs g++, cmake, python3-dev); without `vcpkg fetch cmake` an offline configure dies
  "unable to find a build program corresponding to Ninja". Cold box: ~2,300 CPU s for the cpp files.
- deps scanner (`bin/tests/lib/deps_scan.py`) misses a command held in a variable or only named in a string.
- On 24.04 `localsearch` and `tinysparql` do not exist (tracker3 instead): drop them from the apt line there.

Code and tests: `install.sh`, `uninstall.sh`, `bin/tests/install-fresh.sh`, `bin/DEPS.tsv`, `bin/tests/deps-manifest.test.sh`.
