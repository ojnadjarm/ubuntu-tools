#!/usr/bin/env bash
# T588: claude/merge-settings.py, claude/uninstall and claude/run against fixtures (fixtures/adapters/) in a throwaway HOME.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib/assert.sh"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
A="$ROOT/adapters"
F="$ROOT/bin/tests/fixtures/adapters"
REAL_HOME="$HOME"
real_sha() { sha256sum "$REAL_HOME/.claude/settings.json" 2>/dev/null | cut -d' ' -f1; }
real_before="$(real_sha)"

tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
H="$tmp/home"
mkdir -p "$H/.claude" "$H/agents/skills"
export HOME="$H" HARNESS_HOME="$H/agents" HARNESS_CONTEXT_DIR="$H/.claude" HARNESS_CONFIG=/nonexistent
unset SETTINGS_OUT CODEX_SKILLS_DIR HARNESS_ENV_LOADED
S="$H/.claude/settings.json"
cp "$F/settings.json" "$S"

# Selftest: every write below lands in the fixture HOME, never the real ~/.claude.
case "$(readlink -f "$S")" in
  "$(readlink -f "$REAL_HOME")"/.claude/*) echo "FAIL selftest: fixture settings.json is under the real ~/.claude"; exit 1;;
esac
ok "selftest: fixture settings.json is outside the real ~/.claude"

# merge-settings.py install: owner hooks and keys untouched, ours added once, rerun is a no-op.
HH='$HOME/agents'
owner() { jq -c '{allow: .permissions.allow, deny0: .permissions.deny[0], model, effortLevel, stop: .hooks.Stop,
  pre: [.hooks.PreToolUse[] | select(any(.hooks[]; .command | test("owner-pre")))]}' "$1"; }
own_before="$(owner "$S")"
out="$(python3 "$A/claude/merge-settings.py" install "$S" "$A/claude/settings.fragment.json" "$HH")"
is "merge-settings.py install reports the write" "$out" "settings installed: $S"
is "merge-settings.py install keeps the owner's hooks and keys byte-identical" "$(owner "$S")" "$own_before"
pairs="$(jq -r --arg h "$HH" '.hooks | to_entries[] | .key as $e | .value[] .hooks[] | "\($e)\t\(.command | sub("@HARNESS_HOME@"; $h))"' \
  "$A/claude/settings.fragment.json" | sort -u)"
n=0; once=0
while IFS=$'\t' read -r e c; do
  n=$((n+1))
  [ "$(jq --arg e "$e" --arg c "$c" '[.hooks[$e][] .hooks[] | select(.command == $c)] | length' "$S")" = 1 ] && once=$((once+1))
done <<<"$pairs"
[ "$n" -gt 0 ] && is "merge-settings.py install adds each of our $n event hooks once" "$once" "$n" \
  || nok "merge-settings.py fragment has hook commands" "found 0"
deny="$(jq '.permissions.deny | length' "$S")"
is "merge-settings.py install appends our deny rules after the owner's" "$deny" \
  "$((1 + $(jq '.permissions.deny | length' "$A/claude/settings.fragment.json")))"
sha1="$(sha256sum "$S" | cut -d' ' -f1)"
out="$(python3 "$A/claude/merge-settings.py" install "$S" "$A/claude/settings.fragment.json" "$HH")"
is "merge-settings.py second install prints no changes" "$out" "no changes"
is "merge-settings.py second install is a no-op (sha256)" "$(sha256sum "$S" | cut -d' ' -f1)" "$sha1"

# claude/uninstall: removes only ours (settings back to the fixture byte for byte, our skill links, the include).
mkdir -p "$H/agents/skills/fleetskill" "$H/.claude/skills/mine"
echo x >"$H/agents/skills/fleetskill/SKILL.md"
echo y >"$H/.claude/skills/mine/SKILL.md"
ln -s "$H/agents/skills/fleetskill" "$H/.claude/skills/fleetskill"
printf '# mine\n\n<!-- pc-harness: the fleet contract, added by adapters/claude/install -->\n@~/agents/AGENTS.md\n' >"$H/CLAUDE.md"
"$A/claude/uninstall" >"$tmp/uninstall.out" 2>&1
is "claude/uninstall exits 0" "$?" 0
cmp -s "$S" "$F/settings.json" && ok "claude/uninstall restores the owner's settings.json byte for byte" \
  || nok "claude/uninstall restores the owner's settings.json byte for byte" "$(diff "$F/settings.json" "$S" | head -5)"
[ ! -e "$H/.claude/skills/fleetskill" ] && [ -f "$H/.claude/skills/mine/SKILL.md" ] \
  && ok "claude/uninstall unlinks our skill and keeps the owner's" || nok "claude/uninstall skills" "$(ls "$H/.claude/skills")"
is "claude/uninstall drops only the @AGENTS.md include" "$(cat "$H/CLAUDE.md")" "# mine"
echo '{' >"$S"
"$A/claude/uninstall" >"$tmp/uninstall.out" 2>&1
is "claude/uninstall exits 1 when merge-settings.py fails" "$?" 1
cp "$F/settings.json" "$S"

# claude/run (T1546-G1): a stub `claude` sees no PASSWORD/TOKEN/SECRET name unless AGENT_ENV_KEEP lists it.
mkdir -p "$tmp/bin"
printf '#!/usr/bin/env bash\nenv | cut -d= -f1 | sort >"%s"\necho %s\n' "$tmp/stub.env" \
  "'{\"type\":\"result\",\"result\":\"done\"}'" >"$tmp/bin/claude"
chmod +x "$tmp/bin/claude"
echo hi >"$tmp/prompt"
stub_run() { env PATH="$tmp/bin:$PATH" PROMPT_FILE="$tmp/prompt" MODEL=stub RAW_OUT="$tmp/raw" META_OUT="$tmp/meta" \
  X_PASSWORD=1 X_TOKEN=1 MY_SECRET_KEY=1 X_PLAIN=1 "$@" "$A/claude/run"; }
is "claude/run with the stub prints the result" "$(stub_run)" done
is "claude/run drops PASSWORD/TOKEN/SECRET names" "$(grep -cE 'PASSWORD|TOKEN|SECRET' "$tmp/stub.env")" 0
grep -qx X_PLAIN "$tmp/stub.env" && ok "claude/run keeps other names" || nok "claude/run keeps other names" "X_PLAIN missing"
stub_run AGENT_ENV_KEEP="X_PASSWORD MY_SECRET_KEY" >/dev/null
is "claude/run keeps the names in AGENT_ENV_KEEP" "$(grep -E 'PASSWORD|TOKEN|SECRET' "$tmp/stub.env" | tr '\n' ' ')" \
  "MY_SECRET_KEY X_PASSWORD "
# T2132: a vault lease (FLEET_LEASE_*, agent-exec) is a revocable handle, not a value: it reaches the agent.
stub_run FLEET_LEASE_DISCORD_BOT_TOKEN=lease1 >/dev/null
grep -qx FLEET_LEASE_DISCORD_BOT_TOKEN "$tmp/stub.env" && ok "claude/run keeps FLEET_LEASE_ names" || nok "claude/run keeps FLEET_LEASE_ names" "lease scrubbed"
is "claude/run still drops other TOKEN names beside a lease" "$(grep -E 'PASSWORD|TOKEN|SECRET' "$tmp/stub.env" | grep -vc '^FLEET_LEASE_')" 0

is "the real ~/.claude/settings.json is untouched" "$(real_sha)" "$real_before"
exit $bad
