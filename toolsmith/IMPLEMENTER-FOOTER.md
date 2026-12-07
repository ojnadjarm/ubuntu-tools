# Implementer footer — append to every go-flow brief

Fixed rules for this session, in addition to the proposal above:

1. Change only the files the proposal names, unless you say why; commit message `TSP-nnn: …`.
2. Run `bash bin/tests/run.sh` only when `pcbench away` says away (it mutates audio); otherwise only the suites
   your change touched.
3. `pc doctor --quick` must PASS before and after your change.
4. Report real before and after numbers for the Success check metric, never "should work".
5. A bench-task metric: when `pcbench away` says away, run `pcbench run --task <ID> -n 3 --arm both --require-away`;
   when present, run no trial and leave it to `pcbench-weekly`. Never `pcbench run` without `--require-away`.
6. Append `## Result` to the proposal: files touched, validation output, before value, and the after value or
   "measurement pending on pcbench-weekly (next Sunday 02:00)". Set the BACKLOG.md row to `measuring` while it
   waits, `done` only once a real after-number lands.
7. Never smoke-test a guard or refusal with the real command (`sudo shutdown`, `tailscale down`); only test stubs.
8. To reproduce "before", copy the file to a temp dir, never `git stash`/`checkout`/`reset`/`restore`. A test that
   runs a fleet script runs under a fake `$HOME`, a fake `$AGENT_WORK` and fake data dirs.
