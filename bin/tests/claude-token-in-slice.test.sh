#!/usr/bin/env bash
# T2332: a launcher already inside agents.slice does not ask the vault's Claude door (it would only be refused and leave a
# failed fleet-vault-claude@ unit); outside, claude_token asks as before. Sandbox only (AGENTS.md §5.6): HOME is a temp dir,
# `claude` is a stub, the door a fake socket with a fake token, the cgroup a fake file; no real token, broker, unit or model.
set -uo pipefail
A="$HOME/agents"
. "$A/bin/tests/lib/assert.sh"
SB=$(mktemp -d); door_pid=
trap '[ -n "$door_pid" ] && kill "$door_pid" 2>/dev/null; rm -rf "$SB"' EXIT
mkdir -p "$SB/agents/bin" "$SB/agents/adapters/claude" "$SB/work"
cp "$A/bin/agent-exec" "$A/bin/fleetlib.sh" "$A/bin/env.sh" "$SB/agents/bin/"
cp -r "$A/bin/guards" "$SB/agents/bin/guards"
cp "$A/adapters/claude/run" "$SB/agents/adapters/claude/run"
FAKE="sk-ant-oat01-fixture$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
want=$(printf %s "$FAKE" | sha256sum | cut -c1-64)
printf '0::/user.slice/user-%s.slice/user@%s.service/agents.slice/run-p1-i2.scope\n' "$UID" "$UID" >"$SB/cg-in"
printf '0::/user.slice/user-%s.slice/user@%s.service/app.slice/tmux-spawn-x.scope\n' "$UID" "$UID" >"$SB/cg-out"

cat >"$SB/agents/bin/claude" <<'EOS'
#!/usr/bin/env bash
# Stub: no model, no network; records the token's sha256 (never the value) or "none".
if [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then printf %s "$CLAUDE_CODE_OAUTH_TOKEN" | sha256sum | cut -c1-64 >"$HOME/claude-token.sha"
else echo none >"$HOME/claude-token.sha"; fi
echo '{"type":"result","result":"done"}'
EOS
chmod +x "$SB/agents/bin/claude"

# The fake door: one fake token per connection, each connection logged.
cat >"$SB/door.py" <<'EOS'
import os, socket, sys
sock, val = sys.argv[1], sys.argv[2].encode()
s = socket.socket(socket.AF_UNIX); s.bind(sock); s.listen(8)
while True:
    c, _ = s.accept()
    open(os.path.join(os.path.dirname(sock), "door.log"), "a").write("conn\n")
    c.sendall(val + b"\n"); c.close()
EOS
python3 -I "$SB/door.py" "$SB/door.sock" "$FAKE" & door_pid=$!
for _ in $(seq 50); do [ -S "$SB/door.sock" ] && break; sleep 0.1; done
printf 'say ok\n' >"$SB/p.md"
senv=(env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents"
      FLEET_VAULT_CLAUDE_SOCKET="$SB/door.sock")
conns() { cat "$SB/door.log" 2>/dev/null | wc -l; }

# 0. Selftest: the door is the fixture socket and answers; claude is the stub.
is "selftest: the fixture door answers the fake token" \
  "$(python3 -I -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); print(s.recv(4096).decode().strip())' "$SB/door.sock" | sha256sum | cut -c1-64)" \
  "$(printf '%s\n' "$FAKE" | sha256sum | cut -c1-64)"
got=$("${senv[@]}" bash -c '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; command -v claude' 2>/dev/null)
is "selftest: claude resolves to the sandbox stub" "$got" "$SB/agents/bin/claude"
[ "$got" = "$SB/agents/bin/claude" ] || exit 1
: >"$SB/door.log"

# token <cgroup file>: "<return> <token sha or none>"; stderr to $SB/err.log
token() {
  "${senv[@]}" FLEET_CGROUP="$1" bash -c '. "$HOME/agents/bin/fleetlib.sh"; claude_token t2332; r=$?
    if [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then echo "$r $(printf %s "$CLAUDE_CODE_OAUTH_TOKEN" | sha256sum | cut -c1-64)"; else echo "$r none"; fi' \
    2>"$SB/err.log"
}

# 1. Inside agents.slice: no connection, no token, the one fallback line, return 1.
is "inside the slice: return 1, no token" "$(token "$SB/cg-in")" "1 none"
is "inside the slice: the door is not asked" "$(conns)" 0
is "inside the slice: exactly one fallback line" "$(grep -c '^t2332: no Claude agents token from the vault .*shared login' "$SB/err.log")" 1

# 2. Outside agents.slice: unchanged, one connection, the token.
is "outside the slice: return 0, the token" "$(token "$SB/cg-out")" "0 $want"
is "outside the slice: one connection" "$(conns)" 1
is "outside the slice: no fallback line" "$(grep -c 'shared login' "$SB/err.log")" 0

# 3. agent-exec inside the slice: exit 0, no connection, stub runs on the shared login, one line.
: >"$SB/door.log"; rm -f "$SB/claude-token.sha"
"${senv[@]}" HARNESS_AGENT=claude FLEET_CGROUP="$SB/cg-in" bash "$SB/agents/bin/agent-exec" --prompt-file "$SB/p.md" \
  --cwd "$SB/work" --name demo --raw-out "$SB/raw.json" --meta-out "$SB/meta.json" >/dev/null 2>"$SB/err.log"; rc=$?
is "agent-exec inside the slice: exit 0, no token, no connection" "$rc $(cat "$SB/claude-token.sha" 2>/dev/null) $(conns)" "0 none 0"
is "agent-exec inside the slice: one fallback line" "$(grep -c '^agent-exec demo: no Claude agents token from the vault .*shared login' "$SB/err.log")" 1

# 4. The value is in no output of the runs.
ev "no log or record holds the token" '! grep -rqF "$FAKE" "$SB/err.log" "$SB/raw.json" "$SB/meta.json" "$SB/work"'
exit $bad
