#!/usr/bin/env bash
# T2304: headless Claude runs get the agents' own token from the vault's unit door (fleetlib claude_token, agent-exec,
# the claude adapter, the door script). Sandbox only (AGENTS.md §5.6): HOME is a temp dir, `claude` is a stub, the door is a fake socket with a fake token; no real token, broker, unit or model is reached.
set -uo pipefail
A="$HOME/agents"
. "$A/bin/tests/lib/assert.sh"
SB=$(mktemp -d); door_pid=
trap '[ -n "$door_pid" ] && kill "$door_pid" 2>/dev/null; rm -rf "$SB"' EXIT
mkdir -p "$SB/agents/bin" "$SB/agents/adapters/claude" "$SB/agents/adapters/generic" "$SB/work"
cp "$A/bin/agent-exec" "$A/bin/fleetlib.sh" "$A/bin/env.sh" "$SB/agents/bin/"
cp -r "$A/bin/guards" "$SB/agents/bin/guards"
cp "$A/adapters/claude/run" "$SB/agents/adapters/claude/run"
cp "$A/adapters/generic/run" "$SB/agents/adapters/generic/run" 2>/dev/null
FAKE="sk-ant-oat01-fixture$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
want=$(printf %s "$FAKE" | sha256sum | cut -c1-64)

cat >"$SB/agents/bin/claude" <<'EOS'
#!/usr/bin/env bash
# Stub: no model, no network; records whether the token arrived (its sha256, never the value) and TOKEN names.
if [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then printf %s "$CLAUDE_CODE_OAUTH_TOKEN" | sha256sum | cut -c1-64 >"$HOME/claude-token.sha"
else echo none >"$HOME/claude-token.sha"; fi
env | cut -d= -f1 | grep -E 'TOKEN|PASSWORD|SECRET' | sort >"$HOME/claude-env.names"
echo '{"type":"result","result":"done"}'
EOS
chmod +x "$SB/agents/bin/claude"

# The fake door: one fake token per connection, or nothing (mode file "empty"); every connection logged.
cat >"$SB/door.py" <<'EOS'
import os, socket, sys
sock, val, d = sys.argv[1], sys.argv[2].encode(), os.path.dirname(sys.argv[1])
s = socket.socket(socket.AF_UNIX); s.bind(sock); s.listen(8)
while True:
    c, _ = s.accept()
    open(os.path.join(d, "door.log"), "a").write("conn\n")
    if not os.path.exists(os.path.join(d, "empty")):
        c.sendall(val + b"\n")
    c.close()
EOS
python3 -I "$SB/door.py" "$SB/door.sock" "$FAKE" & door_pid=$!
for _ in $(seq 50); do [ -S "$SB/door.sock" ] && break; sleep 0.1; done
printf 'say ok\n' >"$SB/p.md"
# The launcher's own cgroup, outside agents.slice (T2332: inside, claude_token does not ask); the suite runs this file in it.
printf '0::/user.slice/user-%s.slice/user@%s.service/app.slice/x.scope\n' "$UID" "$UID" >"$SB/cg-out"

run() {  # run [VAR=value...]: agent-exec in the sandbox; stderr to $SB/stderr.log
  rm -f "$SB/claude-token.sha"
  env -i HOME="$SB" PATH=/usr/bin:/bin TERM=dumb HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" \
    HARNESS_AGENT=claude FLEET_VAULT_CLAUDE_SOCKET="$SB/door.sock" FLEET_CGROUP="$SB/cg-out" X_TOKEN=1 "$@" \
    bash "$SB/agents/bin/agent-exec" --prompt-file "$SB/p.md" --cwd "$SB/work" --name demo \
    --raw-out "$SB/raw.json" --meta-out "$SB/meta.json" >"$SB/stdout.log" 2>"$SB/stderr.log"
}

# 0. Selftest: the stub runs, never the real claude; the door is the fixture socket.
got=$(env -i HOME="$SB" PATH=/usr/bin:/bin HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" bash -c \
  '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; command -v claude' 2>/dev/null)
is "selftest: claude resolves to the sandbox stub" "$got" "$SB/agents/bin/claude"
[ "$got" = "$SB/agents/bin/claude" ] || exit 1

# 1. Door up: the token reaches claude's env, nothing prints the value.
run; rc=$?
is "door up: agent-exec exits 0" "$rc" 0
is "door up: the token reaches the run's env (sha256)" "$(cat "$SB/claude-token.sha" 2>/dev/null)" "$want"
is "door up: the adapter keeps CLAUDE_CODE_OAUTH_TOKEN and still drops X_TOKEN" "$(tr '\n' ' ' <"$SB/claude-env.names")" "CLAUDE_CODE_OAUTH_TOKEN "
is "door up: no fallback line" "$(grep -c 'shared login' "$SB/stderr.log")" 0

# 2. A token already in the environment (a nested run) stays; the door is not asked.
: >"$SB/door.log"; run CLAUDE_CODE_OAUTH_TOKEN="$FAKE"
is "inherited token: used as is, door not asked" "$(cat "$SB/claude-token.sha") $(wc -l <"$SB/door.log")" "$want 0"

# 2b. AGENT_MCP=1 (T2513): the vault token loads no claude.ai connectors, so the run uses the shared login.
: >"$SB/door.log"; run AGENT_MCP=1 CLAUDE_CODE_OAUTH_TOKEN="$FAKE"
is "AGENT_MCP=1: no token, door not asked, no fallback line" \
  "$(cat "$SB/claude-token.sha") $(wc -l <"$SB/door.log") $(grep -c 'shared login' "$SB/stderr.log")" "none 0 0"

# 3. Door answers nothing (refused, token missing): one line, shared login, exit 0.
touch "$SB/empty"; run; rc=$?
is "door empty: agent-exec still exits 0" "$rc" 0
is "door empty: claude gets no token (shared login)" "$(cat "$SB/claude-token.sha")" none
is "door empty: exactly one fallback line" "$(grep -c 'agent-exec demo: no Claude agents token from the vault .*shared login' "$SB/stderr.log")" 1
rm -f "$SB/empty"

# 4. Door down (no socket): same fallback, exit 0.
run FLEET_VAULT_CLAUDE_SOCKET="$SB/absent.sock"; rc=$?
is "door down: exit 0, no token, one fallback line" "$rc $(cat "$SB/claude-token.sha") $(grep -c 'shared login' "$SB/stderr.log")" "0 none 1"

# 5. Another adapter never asks the door.
: >"$SB/door.log"
env -i HOME="$SB" PATH=/usr/bin:/bin HARNESS_CONFIG=/nonexistent HARNESS_HOME="$SB/agents" HARNESS_AGENT=generic \
  HARNESS_AGENT_CMD='printf ok' FLEET_VAULT_CLAUDE_SOCKET="$SB/door.sock" \
  bash "$SB/agents/bin/agent-exec" --prompt-file "$SB/p.md" --cwd "$SB/work" --raw-out "$SB/r2" --meta-out "$SB/m2" >/dev/null 2>&1
is "generic adapter: the door is not asked" "$(wc -l <"$SB/door.log")" 0

# 6. The door script on a socketpair: a fixture credential to an allowed uid outside agents.slice; other uid refused.
mkdir -p "$SB/creds"; printf '%s\n' "$FAKE" >"$SB/creds/fleet.claude-agents-token"
door() {  # door <clients>: the door's answer to this process, as sha256 or "empty"
  python3 -I - "$A/vault/fleet-vault-claude" "$SB/creds" "$1" <<'EOS'
import hashlib, os, socket, subprocess, sys
a, b = socket.socketpair()
env = dict(os.environ, CREDENTIALS_DIRECTORY=sys.argv[2], FLEET_VAULT_CLIENTS=sys.argv[3])
p = subprocess.Popen(["python3", "-I", sys.argv[1]], stdin=b, env=env, stderr=subprocess.DEVNULL)
b.close(); p.wait(10); out = b""
while c := a.recv(4096): out += c
print(hashlib.sha256(out).hexdigest() if out else "empty")
EOS
}
if grep -q '/agents.slice/' /proc/self/cgroup; then mine=empty; else mine=$want; fi
is "door script: this user outside agents.slice gets the fixture (inside: refused)" "$(door "nobody,$(id -un)")" "$mine"
is "door script: a uid outside FLEET_VAULT_CLIENTS is refused" "$(door nobody)" empty

# 6b. A caller killed before the answer is no failure of the door: no failed unit, one line that says so.
gone=$(python3 -I - "$A/vault/fleet-vault-claude" "$SB/creds" "$(id -un)" <<'EOS'
import os, runpy, socket, sys
from unittest import mock
a, b = socket.socketpair()
a.close(); os.dup2(b.fileno(), 0)
os.environ.update(CREDENTIALS_DIRECTORY=sys.argv[2], FLEET_VAULT_CLIENTS=sys.argv[3])
main = runpy.run_path(sys.argv[1])["main"]
sys.stderr = sys.stdout
with mock.patch("vault.caller.Callers.agent_unit", return_value=None):
    print("rc", main())
EOS
) 2>/dev/null
is "door script: a caller that hung up is not a failure" "$(grep -c 'hung up' <<<"$gone") $(tail -1 <<<"$gone")" "1 rc 0"

# 7. The value is in no output, log or record of the runs.
ev "no output, log, raw or meta file holds the token" '! grep -rqF "$FAKE" "$SB/stdout.log" "$SB/stderr.log" "$SB/raw.json" "$SB/meta.json" "$SB/work"'

# 8. The other launchers ask the door.
ev "cryptodesk sandbox asks for chief and alert desk runs" 'grep -q "claude_token cryptodesk-smc" "$A/po-carlos/bin/cryptodesk-smc-sandbox"'
exit $bad
