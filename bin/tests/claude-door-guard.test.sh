#!/usr/bin/env bash
# T2333: no test can reach the real Claude door: under a test file claude_token never asks /run/fleet-vault-claude.sock,
# even through env -i; a sandbox FLEET_VAULT_CLAUDE_SOCKET is still asked, and a launcher outside any test asks as before.
# Sandbox only (AGENTS.md §5.6): fleetlib is copied with the real path swapped for a fake door in a temp dir; the real
# path is never opened, no real token, unit or model.
set -uo pipefail
A="$HOME/agents"
. "$A/bin/tests/lib/assert.sh"
REAL=/run/fleet-vault-claude.sock
W=$(mktemp -d); pids=()
trap 'kill "${pids[@]}" 2>/dev/null; rm -rf "$W"' EXIT
mkdir -p "$W/agents/bin"
sed "s|$REAL|$W/real.sock|g" "$A/bin/fleetlib.sh" >"$W/agents/bin/fleetlib.sh"
cp "$A/bin/env.sh" "$W/agents/bin/"
FAKE="sk-ant-oat01-fixture$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
printf '0::/user.slice/user-%s.slice/user@%s.service/app.slice/x.scope\n' "$UID" "$UID" >"$W/cg-out"

# Fake doors: one fake token per connection, each connection logged to <sock>.log.
cat >"$W/door.py" <<'EOS'
import socket, sys
sock, val = sys.argv[1], sys.argv[2].encode()
s = socket.socket(socket.AF_UNIX); s.bind(sock); s.listen(8)
while True:
    c, _ = s.accept()
    open(sock + ".log", "a").write("conn\n")
    c.sendall(val + b"\n"); c.close()
EOS
for d in real sandbox; do python3 -I "$W/door.py" "$W/$d.sock" "$FAKE" & pids+=($!); done
for _ in $(seq 50); do [ -S "$W/real.sock" ] && [ -S "$W/sandbox.sock" ] && break; sleep 0.1; done
ln -s "$W/real.sock" "$W/link.sock"
conns() { cat "$W/$1.sock.log" 2>/dev/null | wc -l; }

# ask [VAR=value...]: claude_token in a clean env (as the launchers' tests run them); prints "rc token-or-none".
ask() {
  env -i HOME="$W" PATH=/usr/bin:/bin HARNESS_CONFIG=/nonexistent HARNESS_HOME="$W/agents" FLEET_CGROUP="$W/cg-out" "$@" \
    bash -c '. "$HOME/agents/bin/fleetlib.sh"; claude_token probe; rc=$?
      [ "${CLAUDE_CODE_OAUTH_TOKEN:-}" = "$0" ] && echo "$rc token" || echo "$rc none"' "$FAKE" 2>"$W/err"
}

# 0. Selftest: the copy holds no real door path; the stand-in door answers a raw connect.
is "selftest: the fleetlib copy never names $REAL" "$(grep -c "$REAL" "$W/agents/bin/fleetlib.sh")" 0
python3 -I -c 'import socket, sys; s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); s.recv(99)' "$W/real.sock"
is "selftest: the stand-in door logs a raw connect" "$(conns real)" 1
[ "$(conns real)" = 1 ] || exit 1
: >"$W/real.sock.log"

# 1. Under a test file, no socket set: the door is not asked, one stderr line names the test.
is "under a test, default door: not asked, no token" "$(ask) $(conns real)" "1 none 0"
is "under a test: the line names this test file" "$(grep -c 'under test claude-door-guard.test.sh, real door not asked' "$W/err")" 1

# 2. The real path set by hand, or a symlink to it: still not asked.
is "under a test, socket = real path: not asked" "$(ask FLEET_VAULT_CLAUDE_SOCKET="$W/real.sock") $(conns real)" "1 none 0"
is "under a test, socket = symlink to it: not asked" "$(ask FLEET_VAULT_CLAUDE_SOCKET="$W/link.sock") $(conns real)" "1 none 0"

# 3. A sandbox door the test set is asked as before.
is "under a test, sandbox socket: asked, token arrives" "$(ask FLEET_VAULT_CLAUDE_SOCKET="$W/sandbox.sock") $(conns sandbox)" "0 token 1"

# 4. A launcher with no test file among its ancestors (setsid -f: reparented away) asks the door as before.
setsid -f bash -c 'env -i HOME="$1" PATH=/usr/bin:/bin HARNESS_CONFIG=/nonexistent HARNESS_HOME="$1/agents" \
  FLEET_CGROUP="$1/cg-out" bash -c ". \"\$HOME/agents/bin/fleetlib.sh\"; claude_token probe; echo \$? \${CLAUDE_CODE_OAUTH_TOKEN:+token}" \
  >"$1/prod.out" 2>&1; mv "$1/prod.out" "$1/prod.done"' run "$W"
for _ in $(seq 100); do [ -e "$W/prod.done" ] && break; sleep 0.1; done
is "no test ancestor: the door is asked, token arrives" "$(cat "$W/prod.done" 2>/dev/null) $(conns real)" "0 token 1"

exit $bad
