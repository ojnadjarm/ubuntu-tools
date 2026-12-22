# Run a render, build or encode without taking his CPU (`heavy run`)
Words: render, build, encode, slow machine, cpu, nice, later tonight

Every render, encode, build or full suite started by hand goes through `heavy run`; timed runs through `heavy at`
(never a hand-typed `systemd-run --on-calendar`). Not a time gate: in the CI window use `ci-window && heavy run -- …`.
Verbs and flags: `heavy --help`.

- `nice` alone does not yield to sibling cgroups: agents and the owner's apps sit in sibling cgroups, so a niced render
  still took its cgroup's full share. `CPUWeight=idle` sits on both `fleet.slice` and `fleet-heavy.slice` (a dash
  means hierarchy; without the parent unit it ran at weight 100, equal to app.slice).
- The user manager delegates only `cpu memory pids`, so `IOWeight=10` is a no-op; nice 19 still drops I/O to priority 7.
- `systemd-run --on-calendar` timers are transient (`/run/user/$UID`), gone on reboot even with `Persistent=true`.
- `heavy at --apply` refuses while a transient `heavy-T<n>` exists: `systemctl --user stop heavy-T<n>.timer` first.
- Scope output is logged under the scope, not `heavy-T<n>.service`: `journalctl --user -t heavy -g <text>`.

Code: `bin/heavy`, `units/fleet*.slice`, `bin/tests/heavy.test.sh`.
