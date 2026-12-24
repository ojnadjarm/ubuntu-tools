# Toolbox: what this machine already has

What exists, so nobody builds it twice. `pc explain <thing>` and `guide <words>` search it; usage is in each `--help`.

## Desktop and machine: `pc`
`pc help` lists the verbs (`KB/pc-cli.md` is the same, generated). They only read without `--apply`, and `pc undo <id>` takes a change back.
- Scripts run from systemd or cron source `~/agents/bin/env.sh` first (session bus, Wayland, ydotool socket).
- Finding things on screen, in order: `pc see`/`pc tree` → `pc a11y-click` → `pc win` → `pc click-text`/`pc find`
  (OCR) → coordinates off a screenshot; a non-GUI route (`gsettings`, `gdbus`, `wpctl`, `pactl`, `playerctl`, `nmcli`,
  the app's CLI) before any of them.
- A web page: `page` shoots it, checks its layout or runs your steps, at every size at once; a long script of your own:
  `pc explain browser` (the global `playwright-core` + the headless shell), never `playwright install`.

## Commands in `~/agents/bin`

Files, tickets and checks:
- `claims` — who is editing which file; `ticket-id` — free ticket ids; `protected` — the projects nobody commits in.
- `changed-lines` — a look at the lines a change adds: private values, long comments, a visible browser. Runs no test.
- `push-ready` — can this repo be pushed? `change-class` — how risky a diff is; `test-changes` — tests a change weakened.
- `brief-lint` — a ticket id used twice, a project that has its own manager; `agent-verify` — runs a brief's `CHECK:` line.
- `work-repo-guard` — the git hooks that keep us from committing in his work repos; `deploy-lock` — one deployer per live site;
  `pr-daily-branch` — one integration branch a day of open dev PRs.

Running things:
- `heavy run -- <cmd>` — long or CPU-hungry work at the lowest priority; `wait-for` — wait for a process, a line in a file or a condition.
- `agent-run`, `agent-now`, `agent-enable`, `agent-disable`, `agents-status`, `agents-log`, `agents-stop`, `agents-start` — the timer agents;
  `agent-exec` — one agent turn; `model-route` — which model and effort a task gets; `plan-usage` — how much of the plan is used.
- `harness context` — the text a new session starts with; `idle-compact` — compacts an idle session before its cache expires.
- `orchestrator-handover`, `orchestrator-login-watch`, `orchestrator-update-restart` — the main session's unit.
- `fleet-ci-daily`, `tier-nightly`, `ailearning-ci-daily` — the test suites at night; `ci-autofix` — one fixer per cause when they are red.
- `code-review`, `code-review-sandbox`, `code-review-netproxy` — the review swarm (/weekly-code-review).

Him, the managers, Discord:
- `notify-owner` — his phone; `owner-todo` — the steps only he can take; `chat` — agents ask each other (#harness).
- `memory` — what we know about him and the projects; `secret` — the vault; `guide` — how we did it before.
- `po-ask`, `po-new`, `po-run`, `po-work`, `po-status`, `po-context`, `po-push`, `po-picks`, `po-gate` — the project managers.
- `outbox-post`, `discord-bot`, `discord-liaison`, `discord-hire` — Discord: a reply, the bot, the liaison, a new project's manager.
- `invoice`, `finance-month` — his invoices and his monthly bank page.

Web, media, lessons:
- `drop-link` — a checked https link for him; `plan-publish` — a page on the dashboard; `sites` — the local copy of his public sites.
- `page` — a web page on phone and PC at once: layout PASS or FAIL, your own clicks and checks, one joined picture; `playwright-mcp` — the browser behind /browser.
- `concept-img`, `genai` — an AI concept image, only when someone asked for one; `glb-info` — what is inside a 3D file.
- `film-scaffold`, `film` — the steps of a film in a code-art style; `new-lesson`, `lesson-board` — ailearning lessons.
- `voice-progress` — his pronunciation drill; `ctxrot` — the context-rot curve (/context-rot).

The machine and Moodle:
- `sentinel-check`, `sentinel-runaway`, `sentinel-waits` — the 15-minute health check and what it stops; `sentinel-digest-gather` — the daily numbers.
- `boot-check.sh` — first thing after a boot; `maintenance-run` — the update window; `machine-inventory` — what we changed on this install.
- `fleet-backup` — the nightly backup to the stick; `power-profile-auto` — power profile by charger.
- `moodle-envs`, `moodle-login-check`, `moodle-keep`, `moodle-cron` — the Moodle sites; `compose-services` — what a stack starts.

## Practices
- Text before pixels: a screenshot only when no text tool answers.
- Never ask him what a sensor answers: `pc status`, the journals, `pactl`.
- No sound, speech or light on the TV without his go (`--allow-sound`).
- Kill by pid, never `killall`/`pkill -f` on a shared binary (electron, node): services share it.
- Leave no residue: processes started by hand, null sinks (`pactl unload-module`), scratch downloads and profiles.
- Several images to compare: one sheet, one Read: `montage a.png b.png -tile 2x -geometry +2+2 sheet.jpg`.
