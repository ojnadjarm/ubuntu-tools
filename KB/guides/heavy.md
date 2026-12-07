# Run a render, build or encode without taking the owner's CPU

Index: `heavy run [--ticket T<n>] -- <cmd>`: renders, builds, encodes and suites in fleet-heavy.slice at CPUWeight=idle + nice 19 (nice/ionice fallback without a user bus), wall/cpu line + log/heavy.jsonl; nightly units carry Slice=fleet-heavy.slice (T775) · triggers: heavy, render, build, encode, owner needs the CPU, cpu, idle, CPUWeight, slice, fleet-heavy.slice, systemd-run, scope, nice, ionice, compile, blender, remotion, godot, test suite · verified 2026-10-20

Every render, encode, build or full suite started by hand goes through `heavy run`; timed runs through `heavy at`
(never a hand-typed `systemd-run --on-calendar`). Not a time gate: in the CI window use `ci-window && heavy run -- …`.
Verbs and flags: `heavy --help`.

## Pitfalls (measured)
- `nice` alone does not yield to sibling cgroups: agents and the owner's apps sit in sibling cgroups, so a niced render
  still took its cgroup's full share. `CPUWeight=idle` sits on both `fleet.slice` and `fleet-heavy.slice` (a dash
  means hierarchy; without the parent unit it ran at weight 100, equal to app.slice).
- The user manager delegates only `cpu memory pids`, so `IOWeight=10` is a no-op; nice 19 still drops I/O to priority 7.
- `systemd-run --on-calendar` timers are transient (`/run/user/$UID`), gone on reboot even with `Persistent=true`.
- `heavy at --apply` refuses while a transient `heavy-T<n>` exists: `systemctl --user stop heavy-T<n>.timer` first.
- Scope output is logged under the scope, not `heavy-T<n>.service`: `journalctl --user -t heavy -g <text>`.
- A perf gate shares the slice with renders: four render cores made every cpp pass ~1.85x slower and red (2026-11-28);
  gates wait with `heavy idle` and discard overlapped measurements (T2061).

Code and tests: `bin/heavy`, `units/fleet*.slice`, `bin/tests/heavy.test.sh`.
