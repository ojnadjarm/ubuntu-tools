# Runaway guard: one ballooning child must not take the orchestrator pane down (OOMPolicy, MemoryMax scopes)

Index: one ballooning child must not stop the orchestrator pane: tmux-spawn scope OOMPolicy=continue drop-in, experiments under `systemd-run --user --scope -p MemoryMax=4G`, brief-lint warns on /dev/zero fed to script/tmux (T401); no heavy agent run 00:50–01:50, `ci-window` gates it (T407); run.sh and agent-verify cap each test/CHECK in its own scope, `FAIL <file> <s> oom` (T462) · triggers: oom, out of memory, oom killer, OOMPolicy, MemoryMax, memory cap, balloon, runaway memory, systemd-run scope, tmux-spawn, /dev/zero, script, swap, orchestrator died, ci window, night load, heavy run, quiet machine, load gate, loadavg, busy machine · skill: CLI brief-lint, CLI ci-window, CLI quiet-gate · verified 2026-10-21
A test, benchmark or experiment that can grow without bound (pty readers, `script`, `tmux attach`, renderers, model loads,
fuzzers). Not for CPU or idle runaways: guide sentinel-runaway.

## Pitfalls
- Cap a ballooning experiment in its own scope: `systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 -p
  OOMPolicy=continue <cmd>` (rc 137, caller alive). Without `MemorySwapMax=0` it swaps instead of dying; with the default
  `OOMPolicy=stop` the whole scope dies, `claude` included (T399: `script … </dev/zero` grew to 34 GB in a pane).
- `systemd-run` expands `$VAR` in the command line: wrapping a shell command needs `--expand-environment=no` (T462).
- oomd acts on pressure, which needs reclaim to stall: without `MemoryHigh` the kernel OOM kill wins first.
- A CPU weight shares bandwidth, it does not shorten wake latency: probe p95 838/835/57 µs at weight 100/50/idle. Only
  `CPUWeight=idle` cuts it. `IOWeight` is a no-op here (no io delegation, `none` scheduler).
- `systemctl --user cat tmux-spawn-.scope` says "No files found": a prefix drop-in is read from a live scope's `cat`.
- A pane started before a `Slice=` change keeps its old cgroup; only its property reads the new slice.
- `sudo oomctl` is the only reader of what oomd monitors (`pc status` row `oomd_monitored` WARNs at 0).
- Heavy runs, swarms and renders do not start 00:50–01:50: gate them with `ci-window && <cmd>`.

Pointer: `~/.config/systemd/user/{tmux-spawn-.scope.d,-.slice.d,agents.slice.d}/`; `bin/tests/run.sh` and `agent-verify`
already run each test in such a scope, `brief-lint --tests` warns on `/dev/zero` fed to `script`/`tmux`.
