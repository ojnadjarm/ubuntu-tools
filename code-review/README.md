# How the weekly code review works

What to run: skill `/weekly-code-review`. Code: `bin/code-review` over `lib/code_review/`, `bin/code-review-sandbox`,
`bin/code-review-netproxy`, and here `swarm.js`, `LANES.md`. Design: `~/agent-work/research/2026-09-24/T74/architecture.md`.

- Chain: timer → `agent-run code-review` → `agent-exec` → `adapters/claude/run` → `AGENT_WRAP`
  (`code-review-sandbox --post --`) → `claude -p BRIEF.md` → `code-review prep` → `Workflow(swarm.js, args.json)` →
  `result.json` → `code-review finish` → session exits → outside the sandbox: `code-review cleanup` + `code-review deliver`.
- **Allowlist sandbox**: `$HOME` read-only; writable only `~/agents` (real) or the fixture, `~/.claude/skills`, the
  session's projects dir, `$FLEET_BACKUPS_DIR/{code-review,retired}` and `$TOOLSMITH_PAPERS` (T1597). Read-only again over them: `.git`, AGENTS.md,
  FLEET.md, research, backups, and everything `code-review containment` lists (the CLI, sandbox, netproxy, guards,
  runner, swarm files, its tests). tmpfs over secrets, asr-corpus, `.ssh`, `.gnupg`, gh config, keyrings,
  `/run/user/$UID`, `/tmp`; `/dev/null` over the docker and system D-Bus sockets; own pid namespace.
- **Network**: `--unshare-net`; `code-review-netproxy serve` (outside) tunnels CONNECT only to :443 of anthropic.com,
  claude.ai, claude.com; `relay` inside listens on 127.0.0.1:18474 and `HTTPS_PROXY` points there. GitHub, ssh, the Eye
  bridge and every LAN service are unreachable.
- Shims are bound over the real binaries (any PATH): systemctl, systemd-run, busctl, docker, notify-owner,
  plan-publish, eye; `pc` refuses only `--apply` and `undo`.
- Focus (T447): `prep` gives each area `focus` (files with mtime after the last finished run's prep, then a stable
  sha1 quarter of the rest) and `sweep`; every 4th finished run is a full sweep; a focused area with no files gets no lanes.
- `swarm.js`: areas × 5 lenses (real data, correctness, perf, **value**, replace) → dedup by key and by meaning against
  earlier findings (`seen_before`) → 2 refuters, a third only on a split or no answer (T433; removals get all 3 and need 3/3 and must answer "what would a future agent lose?";
  a failed refuter is no vote, retried once; if the missing votes could still flip it, the verdict is `unverified`, back next week)
  → per area, retire lanes first, then fix lanes, serial; a finding on an item retired this run becomes `deferred`.
- Fix lane: `claim` → `backup` → `tests <id> before` → failing test → fix → guide → `tests <id> after` → `unclaim`.
  A fix counts only if `tests … after` wrote `VERIFIED` (no new failure, nothing deleted outside `retire`);
  `finish` restores any "fixed" item without it and reports it `unverified`.
- **Usefulness, never usage counts**: `retire --why broken|duplicate|superseded|obsolete`; duplicate/superseded also
  need `--by <item>` and a side-by-side `--proof`; no references (units, crontabs, docs, code); not claimed.
- Output: `REPORT.md` 5 lines, `~/agent-work/code-review/runs/<run>/findings.md` ($CODE_REVIEW_PAPERS, T1603) (secrets redacted), `outbox.json`; `deliver` publishes
  with `plan-publish` and sends one push per run (`pushed`/`delivered` markers).
- Commit step (TSP-085): `deliver` first commits each verified fix in `~/agents` (`code-review <run> F<nn>: <title>`,
  `-- <paths>`) and pushes once; a path two fixes share, edited after `VERIFIED` or with foreign lines is skipped and named.

## What broke it before

- Found 0 in a push called "run error": read `logs/<run>.log`. It was once the session limit, once a dropped connection; try
  `resumeFromRunId` before paying for a new run.
- A sandbox that lists what is forbidden was escaped three ways (user D-Bus, the docker socket, ssh-agent). Only a list of what is allowed plus
  `--unshare-net` holds: keep new paths out of the writable set.
- `~/.claude` stays writable (the login refresh writes there); new entries are logged to `state/claude-new-entries.log`.
- A test beside a live run once took its proxy socket: every refuter failed, and no answer counted as a refutation.
- `claude -p` kills background tasks after 600 s: `agent.env` sets `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`.
- The Workflow call returns at once with a run id: wait for its notification.
- `lib/code_review/common.py` reads `CR_HOME`, `CR_DATE` and `CR_NOW` at import: one process serves one home.
- The effectiveness fixture compares some files byte for byte, so a right fix of another real bug there shows as FAIL: read the finding.
