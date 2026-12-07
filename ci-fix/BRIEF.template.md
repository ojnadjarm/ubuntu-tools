# ci-fix — one fix attempt for a red @LABEL@ CI run (launched by ci-autofix, T402)
The CI failed. Failure note (cluster line + log tail): @NOTE@ · full log: @LOG@
Cluster: @CAUSE@

1. Read the note and the log; `guide <words of the error>`; read `$AGENT_WORK/decisions/<project>.md` if it exists.
2. Find the cause in @REPO@. Work only inside @REPO@. Commit only the files you changed (`git commit -- <paths>`, message `ci-fix: <what>`) and push; never `reset`/`checkout`/`stash`.
3. Smallest fix; a flaky test gets a deterministic wait or a race fix, never a skip, retry loop or longer timeout. Owner decisions in the ledger beat the test.
4. Verify only the failing test or step (e.g. `npm run test:changed`, the one e2e job); never the full `npm run ci` or the CI runner: ci-autofix re-runs the CI after you exit, and pushes if still red, so no `notify-owner`.
5. Overwrite `REPORT.md`: cause, files changed, the check you ran and its result, or why no safe fix exists. CPU/load contention, not code: start it with `Cause: contention`.
