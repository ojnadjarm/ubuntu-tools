# Run something that may eat all memory without losing the session
Words: oom, out of memory, MemoryMax

A test, benchmark or experiment that can grow without bound (pty readers, `script`, `tmux attach`, renderers, model loads,
fuzzers). Not for CPU or idle runaways: guide sentinel-runaway.

- Cap a ballooning experiment in its own scope: `systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 -p
  OOMPolicy=continue <cmd>` (rc 137, caller alive). Without `MemorySwapMax=0` it swaps instead of dying; with the default
  `OOMPolicy=stop` the whole scope dies, `claude` included.
- `systemd-run` expands `$VAR` in the command line: wrapping a shell command needs `--expand-environment=no`.

Code: `~/.config/systemd/user/{tmux-spawn-.scope.d,-.slice.d,agents.slice.d}/`; `bin/tests/run.sh` and `agent-verify`
already run each test in such a scope.
