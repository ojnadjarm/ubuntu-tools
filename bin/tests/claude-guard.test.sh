#!/usr/bin/env bash
# T2583: bin/claude-guard.sh — `claude --continue|--resume` in ~ while the orchestrator lives attaches to its tmux session.
# Fixture HOME; tmux and claude are stubs that log their argv, so no real session or claude is reached.
set -uo pipefail
G="$HOME/agents/bin/claude-guard.sh"; ENV="$HOME/agents/bin/env.sh"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
. "$HOME/agents/bin/tests/lib/assert.sh"

FH="$W/home"; mkdir -p "$FH/agents/bin" "$FH/elsewhere" "$W/stub"
ln -s "$ENV" "$FH/agents/bin/env.sh"
cat >"$W/stub/tmux" <<EOF
#!/bin/sh
echo "tmux \$*" >>"$W/log"
[ "\$1" = has-session ] && { [ -e "$W/live" ] && [ "\$3" = "=\$(cat "$W/live")" ]; exit; }
exit 0
EOF
printf '#!/bin/sh\necho "claude $*" >>"%s/log"\n' "$W" >"$W/stub/claude"
chmod +x "$W/stub/tmux" "$W/stub/claude"

# run <dir> <args…> — the guarded `claude` in a fresh shell; prints the last logged call.
run() {
  local d=$1; shift; : >"$W/log"
  env -i HOME="$FH" PATH="$W/stub:/usr/bin:/bin" ${TMUX_FX:+TMUX="$TMUX_FX"} \
    bash -c '. "$1"; cd "$2"; shift 2; claude "$@"' _ "$G" "$d" "$@" 2>"$W/err"
  tail -n1 "$W/log"
}

echo claude >"$W/live"
is 'live: --continue in ~ attaches'        "$(run "$FH" --continue)" 'tmux attach-session -t =claude'
is 'live: -c in ~ attaches'                "$(run "$FH" -c)" 'tmux attach-session -t =claude'
is 'live: --resume in ~ attaches'          "$(run "$FH" --resume)" 'tmux attach-session -t =claude'
is 'live: -r <id> in ~ attaches'           "$(run "$FH" -r abc)" 'tmux attach-session -t =claude'
is 'live: --resume=<id> in ~ attaches'     "$(run "$FH" --resume=abc)" 'tmux attach-session -t =claude'
grep -q 'command claude' "$W/err" && ok 'attach prints the bypass' || nok 'attach prints the bypass' "$(cat "$W/err")"
grep -q '^claude ' "$W/log" && nok 'attach never starts claude' "$(cat "$W/log")" || ok 'attach never starts claude'
is 'live, inside tmux: switches client'    "$(TMUX_FX=/tmp/x,1,0 run "$FH" --continue)" 'tmux switch-client -t =claude'

is 'live: another folder is untouched'     "$(run "$FH/elsewhere" --continue)" 'claude --continue'
is 'live: -p is untouched'                 "$(run "$FH" -p --continue hi)" 'claude -p --continue hi'
is 'live: --print after -c is untouched'   "$(run "$FH" -c --print hi)" 'claude -c --print hi'
is 'live: plain claude in ~ is untouched'  "$(run "$FH")" 'claude '
is 'live: other flags in ~ are untouched'  "$(run "$FH" --model opus)" 'claude --model opus'
is 'live: command claude bypasses'         "$(: >"$W/log"; env -i HOME="$FH" PATH="$W/stub:/usr/bin:/bin" \
  bash -c '. "$1"; cd "$HOME"; command claude --continue' _ "$G"; tail -n1 "$W/log")" 'claude --continue'

rm "$W/live"
is 'no orchestrator: --continue runs claude' "$(run "$FH" --continue)" 'claude --continue'

# The session name comes from config.env, as the unit reads it.
mkdir -p "$FH/.config/pc-harness"; echo 'ORCHESTRATOR_TMUX_SESSION=orch-fx' >"$FH/.config/pc-harness/config.env"
echo orch-fx >"$W/live"
is 'config.env session name is honoured'   "$(run "$FH" --continue)" 'tmux attach-session -t =orch-fx'

# Non-interactive shells (agents, units) never source it: the function exists only where sourced.
is 'unsourced shell runs claude'           "$(: >"$W/log"; env -i HOME="$FH" PATH="$W/stub:/usr/bin:/bin" \
  bash -c 'cd "$HOME"; claude --continue'; tail -n1 "$W/log")" 'claude --continue'

exit $bad
