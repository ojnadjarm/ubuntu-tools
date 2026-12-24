# pc-harness

An agent-agnostic harness for one Linux desktop: a `pc` CLI that drives the machine, a fleet of
scheduled agents run by systemd user timers, a shared contract every agent reads, and adapters
that wire it to whichever agent CLI is installed.

- **The contract:** `AGENTS.md` (`FLEET.md` is a symlink to it). Every agent reads it.
- **The machine:** `KB/toolbox.md`, `KB/quirks.md`, `KB/runbooks/`, `KB/guides/`; `KB/machine.md` holds the hand notes about yours (`pc status --facts` prints the rest).

## Layout

| Path | What |
|---|---|
| `AGENTS.md`, `RUNNER.md` | the fleet contract; how an agent is built and run |
| `bin/` | every command; `bin/tests/` the selftests, `bin/guards/` the refused-order shims |
| `adapters/<agent>/` | what is specific to one agent CLI (`run`, `install`, `uninstall`, `README.md`) |
| `units/` | systemd user units and timers `install.sh` installs |
| `KB/` | toolbox, quirks, audit, runbooks, `guides/` (search with `guide <words>`) |
| `<agent>/` | one persistent agent: `BRIEF.md` + `agent.env` (`hello/` is the template) |
| `dashboard/` | the status page (`server.py`, `static/`, `tests/`) |
| `eye-relay/` | links of the orchestrator unit to the Dark Eye bridge (retired) |
| `kits/` | `explainer` (narrated learning-unit engine) and `cutaway` (its art-style kit), each with a starter |
| `code-review/` | the fleet code review |
| `skills/`, `hooks/`, `lib/` | fleet skills, the audit hook, shared Python helpers |

## Install

```bash
git clone <this repo> ~/agents
~/agents/install.sh          # or: make -C ~/agents install
```

`install.sh` is idempotent — a second run prints `no changes`. It:

1. checks prerequisites (`python3`, `jq`, `systemd --user`; `tmux` and `ydotoold` are advisory);
2. creates `~/.config/pc-harness/config.env` from `config.example.env` if it is missing;
3. symlinks the harness commands into `~/.local/bin` (not the `pc-*` subcommands, which `pc` dispatches);
4. installs `units/*` into `~/.config/systemd/user/`, reloads systemd and enables exactly the
   agents whose `agent.env` says `ENABLED=yes`, on their `SCHEDULE=`;
5. runs `adapters/$HARNESS_AGENT/install` to wire the agent CLI in use;
6. finishes with `pc doctor --quick`.

`uninstall.sh` reverses steps 3, 4 and 5 and keeps `secrets/`, `log/`, `backups/` and
`config.env`. Reinstalling after it restores the same roster.

**Prerequisites this repo does not install** (they are system-wide, one per machine):
Docker and the `docker` group, `ydotoold`, Tailscale, and the GNOME "Window Calls" extension.

## Configuration

Everything person- or machine-specific lives in `~/.config/pc-harness/config.env`
(fallback `~/agents/config.env`, both untracked). `config.example.env` lists every key with its
default. `bin/env.sh` loads it, and variables already exported by the caller win over the file.

## Multiple people on one machine

The harness is `systemd --user` and `$HOME` throughout: each person clones it into their own
home, runs `install.sh`, and gets their own `config.env`, their own ntfy topic and their own
timers. Nothing is shared but the system prerequisites above. No instruction file names a
person: *the owner* is whoever the `config.env` belongs to, and `notify-owner` pushes to him.

## Adapters

One directory per agent CLI in `adapters/`, selected by `HARNESS_AGENT` in `config.env`:

| Adapter | State | Notes |
|---|---|---|
| `claude` | complete | hooks merged into `~/.claude/settings.json`, skills symlinked, `@AGENTS.md` include |
| `generic` | complete | runs `$HARNESS_AGENT_CMD` with the prompt in `$PROMPT` |

Each adapter provides `run` (the `agent-exec` I/O contract), `install`, `uninstall` and a
`README.md` naming the flags it uses and what is lost against the Claude adapter. `bin/agent-exec`
is the only place that knows an adapter exists; `agent-run` and the units are agent-agnostic.

## Commands

`pc <verb>` runs `bin/pc-<verb>`; `pc help` lists the verbs and `KB/pc-cli.md` documents them. Every other command has its line in
`KB/toolbox.md`, and `--help` for the usage.

## Running agents

Runner mechanics: `RUNNER.md`.

- Long jobs: a background run of your agent from an interactive session, or `agent-run <name>` headless.
  `agent-run` calls `agent-exec`, which dispatches to `adapters/$HARNESS_AGENT/run`.
- `agents-stop` stops every `agent@*` unit and fleet timer (`agent@*`, `sentinel-check`, `moodle-keep-weekly`), kills
  background agent runs and pushes once. Timers are stopped, not disabled. `agents-start` (= `agents-stop --resume`)
  re-enables the roster in `KB/orchestrator.md`. The interactive tmux session (`$ORCHESTRATOR_TMUX_SESSION`, `claude`
  by default) is never touched.
- A persistent agent runs headless from a systemd user timer via `~/agents/bin/agent-run`, working directory
  `~/agents/<name>/`, instructions in its `BRIEF.md`, scratch files in `state/`. It ends every run by writing
  `REPORT.md` (what it did, what it found, what needs the owner); the runner puts the run metadata on top.
- `AGENTS.md` is the whole contract.

## Updating the repo

An agent commits only its claimed files (AGENTS.md §5.1). Before a full commit by hand:

```bash
cd ~/agents
git add -n -A | wc -l                        # what would be added
bash bin/tests/no-person-hardcoded.test.sh   # no home path, user, host or IP in tracked files
git add -A && git status                     # review what is staged
git ls-files | grep -E '^(secrets|log|backups|browser|state|research)/' ; echo "^ must print nothing"
git commit && git push
```

`.gitignore` keeps out credentials (`secrets/`, `config.env`), run artefacts (`log/`, `backups/`,
`browser/`, `state/`, every agent's `logs/`, `state/`, `REPORT.md`), working papers (`briefs/`,
`research/`, `KB/orchestrator.md`), `KB/machine.md`, build output
(`node_modules/`, `kits/**/dist/`, `kits/**/out/`) and `__pycache__/`.
Agent working papers (briefs, research, evidence, archive, owner material) live outside the repo in `$AGENT_WORK`
(default `~/agent-work`, guide `agent-work-layout`).

---

# Your agents

1. **What runs by itself**
   - `sentinel-check` (bash, every 15 min), `moodle-keeper`, `moodle-keep-weekly`, `sentinel-digest`,
     `maintenance`.
   - By hand only: `code-review` (a swarm that reviews the fleet's code, fixes what it can prove with a test and a
     backup, retires unused tools with a one-line restore; one push with the counts and the findings link).
   - The roster of record — every agent, its schedule, its task and when it contacts you — is the table
     in `~/agents/KB/orchestrator.md`; each agent's own brief is `~/agents/<name>/BRIEF.md`.

2. **Where to look**
   - **Status page (phone): `http://$HARNESS_TAILNET_FQDN:19998`** (also `http://$HARNESS_LAN_IP:19998` on the LAN) — one screen: verdict,
     power, disk, docker + Moodle URLs, network, agents, last 24 h, live charts. Full netdata
     is on :19999 or https :8499 (tailnet only, T1559).
   - `agents-status` — every agent: enabled, schedule, next run, last run, exit code, duration.
   - `~/agents/<name>/REPORT.md` — what that agent did on its last run (5 lines).
   - `agents-log --since 24h` — audit log of every tool call agents made.
   - `~/agents/<name>/logs/` — full output per run.

3. **How to stop everything**
   - `agents-stop` — the kill switch: nothing scheduled runs until you resume. `agents-start` brings
     back exactly the agents listed in `~/agents/KB/orchestrator.md`. One agent only: `agent-disable <name>`.
   - Exactly what each of those stops and starts: `RUNNER.md` "Commands".

4. **Where the rest is**
   - Roster: `~/agents/KB/orchestrator.md`; orchestrator rules: `~/agents/ORCHESTRATOR.md`. Rules every agent follows: `~/agents/AGENTS.md`.
   - Machine facts and runbooks: `~/agents/KB/`. Desktop control: `~/agents/README-pc-control.md`.
   - How an agent is built and added: `~/agents/RUNNER.md` (`~/agents/hello/` is the template).
