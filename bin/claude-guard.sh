# claude-guard.sh: in an interactive shell, `claude --continue|--resume` in ~ while the orchestrator lives attaches to its tmux session (T2583).
# Source it from ~/.bashrc after the interactive check; a plain copy would lack the unit's role file, Remote Control, eye channel and seat.
claude() {
  local a hit=
  if [ "$PWD" = "$HOME" ]; then
    for a in "$@"; do
      case "$a" in -p|--print) hit=; break ;; -c|--continue|-r|--resume|--resume=*) hit=1 ;; esac
    done
  fi
  if [ -n "$hit" ]; then
    local s; s=$(. "$HOME/agents/bin/env.sh" >/dev/null 2>&1; printf %s "${ORCHESTRATOR_TMUX_SESSION:-claude}")
    if tmux has-session -t "=$s" 2>/dev/null; then
      echo "claude: the orchestrator runs in tmux session '$s'; attaching to it (detach: Ctrl-b d; a second copy anyway: command claude $*)" >&2
      if [ -n "${TMUX:-}" ]; then tmux switch-client -t "=$s"; else tmux attach-session -t "=$s"; fi
      return
    fi
  fi
  command claude "$@"
}
