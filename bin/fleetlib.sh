#!/usr/bin/env bash
# fleetlib.sh — shared library for the fleet CLIs (agent-*, agents-*, notify-owner,
# maintenance-run). Source it (`. "$HOME/agents/bin/fleetlib.sh"`), never execute it.
# Sourcing loads the harness environment once; PATH and locking are opt-in calls, because
# maintenance-run and sentinel-check deliberately keep the PATH they inherited.
#
# API — one line per function:
#   fleet_path              export the hermetic fleet PATH (a systemd user shell inherits almost none)
#   fleet_lock <file> <fd>  exclusive non-blocking flock on <file> through <fd>; 1 when another run holds it
#   agent_name_check <cli> <name>  2 unless <name> is an existing ~/agents/<name>/BRIEF.md
#   claude_token <who>      export CLAUDE_CODE_OAUTH_TOKEN from the vault for a headless run; 1 + one line = shared login
[[ ${BASH_SOURCE[0]} != "$0" ]] || { echo 'usage: . "$HOME/agents/bin/fleetlib.sh"   (a library to source; run, it does nothing)'; exit 0; }
# shellcheck source=/dev/null
[ -n "${HARNESS_ENV_LOADED:-}" ] || . "$HOME/agents/bin/env.sh"
# FLEET_BACKUPS_DIR or LIAISON_PAPERS unset = env.sh loaded before T1597/T1603 added the material keys: load it again.
[ -n "${FLEET_BACKUPS_DIR:-}" ] && [ -n "${LIAISON_PAPERS:-}" ] || [ ! -r "$HOME/agents/bin/env.sh" ] || . "$HOME/agents/bin/env.sh"

# bin/guards goes first: it refuses the FLEET.md §5 orders (git commit/push, reboot outside
# the window, tailscale down) for headless runs and forwards everything else. The owner's
# interactive shell never sources this, so his own git and reboot are untouched.
fleet_path() {
  export PATH="$HARNESS_HOME/bin/guards:$HOME/.local/bin:$HARNESS_HOME/bin:/usr/local/bin:/usr/bin:/bin"
}

fleet_lock() {
  case "${2:-}" in ''|*[!0-9]*) echo "fleet_lock: <fd> must be a number" >&2; return 2 ;; esac
  eval "exec $2>\"\$1\"" || return 2
  flock -n "$2"
}

# agent_name_check <cli> <name> — reject an option, a path or an unknown agent before any
# systemd or filesystem action; the caller exits 2 on a non-zero return.
agent_name_check() {
  local cli="$1" name="${2:-}"
  case "$name" in
    ''|-*|*/*|.|..) echo "$cli: expected an agent name, got '${name}'" >&2; return 2 ;;
  esac
  [ -r "$HARNESS_HOME/$name/BRIEF.md" ] ||
    { echo "$cli: no $HARNESS_HOME/$name/BRIEF.md" >&2; return 2; }
}

# claude_token <who> — the headless run's own Claude token from the vault's unit door (T2304), asked outside
# agents.slice; a token already in the environment stays. Door down, refused or empty: one stderr line, return 1.
claude_token() {
  [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && return 0
  local t
  # Inside an agent the door refuses by design (T2332): do not ask it, so no failed fleet-vault-claude@ unit.
  if grep -q '/agents\.slice/' "${FLEET_CGROUP:-/proc/self/cgroup}" 2>/dev/null; then
    echo "$1: no Claude agents token from the vault (inside agents.slice, not asked); this run uses the shared login" >&2
    return 1
  fi
  local sock=${FLEET_VAULT_CLAUDE_SOCKET:-/run/fleet-vault-claude.sock}
  # Under a test file (T2333, contract 5.6) the real door is never asked, whatever env -i dropped: only a sandbox socket.
  if [ "$sock" = /run/fleet-vault-claude.sock ] || [ "$sock" -ef /run/fleet-vault-claude.sock ]; then
    local p=$$ a k v hit=
    while [ -z "$hit" ] && [ "${p:-0}" -gt 1 ] 2>/dev/null; do
      while IFS= read -r -d '' a; do
        case ${a##*/} in *.test.sh|*.test.py|*.test.js|test_*.py|test_*.js) hit=${a##*/}; break ;; esac
      done <"/proc/$p/cmdline" 2>/dev/null
      while read -r k v; do [ "$k" = PPid: ] && break; done <"/proc/$p/status" 2>/dev/null; p=$v; v=
    done
    if [ -n "$hit" ]; then
      echo "$1: no Claude agents token from the vault (under test $hit, real door not asked); this run uses the shared login" >&2
      return 1
    fi
  fi
  t=$(timeout 10 python3 -I -c 'import socket, sys
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); b = b""
while c := s.recv(4096): b += c
sys.stdout.write(b.decode("ascii", "replace").strip())' "$sock" 2>/dev/null)
  if [[ $t =~ ^[A-Za-z0-9_-]{20,}$ ]]; then
    export CLAUDE_CODE_OAUTH_TOKEN="$t"
    return 0
  fi
  echo "$1: no Claude agents token from the vault (door down, refused or empty); this run uses the shared login" >&2
  return 1
}
