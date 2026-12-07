#!/usr/bin/env bash
# selftest.sh: proves the T2375 sandbox reaches no real repo, credential, service, unit or port, and the tree proof (ABLATION.md 3 and 6).
set -uo pipefail
BT="$(cd "$(dirname "$0")" && pwd)/build_trees.py"
ROOT=${ABL_ROOT:-$HOME/.cache/t2375}
fail=0
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fail=1; fi; }

python3 "$BT" prove; ok $? "tree proof (build_trees.py prove)"

g=$(mktemp -d); mkdir "$g/r"; echo a > "$g/r/f"
python3 "$BT" guard snap "$g/s.gz" "$g/r"; python3 "$BT" guard cmp "$g/s.gz" "$g/r" >/dev/null; ok $? "guard green on an unchanged tree"
touch -d 2001-01-01 "$g/r/f"; python3 "$BT" guard cmp "$g/s.gz" "$g/r" >/dev/null; [ $? = 90 ]; ok $? "guard red (exit 90) on a changed tree"
git -C "$g/r" init -q; echo ign/ > "$g/r/.gitignore"; git -C "$g/r" add -A; git -C "$g/r" -c user.name=t -c user.email=t@invalid commit -qm t
gi() { python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import build_trees as b; b.GUARD_IGNORED = [sys.argv[4]]; sys.exit(b.cmd_guard(sys.argv[2], sys.argv[3], [sys.argv[4]]))' "$(dirname "$BT")" "$@" >/dev/null; }
gi snap "$g/s.gz" "$g/r"; mkdir "$g/r/ign"; echo x > "$g/r/ign/log"; gi cmp "$g/s.gz" "$g/r"; ok $? "guard ignores a new git-ignored file of ~/agents"
echo u > "$g/r/u"; gi cmp "$g/s.gz" "$g/r"; [ $? = 90 ]; ok $? "guard red (exit 90) on a new untracked file of ~/agents"
rm "$g/r/u"; echo b >> "$g/r/f"; gi cmp "$g/s.gz" "$g/r"; [ $? = 90 ]; ok $? "guard red (exit 90) on a changed tracked file of ~/agents"
rm -rf "$g"

port=$(ss -ltnH | awk '$4 ~ /^127\.0\.0\.1:/ {sub(/.*:/, "", $4); print $4; exit}')
(exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; ok $? "outside: 127.0.0.1:$port listens (probe target)"
real_head=$(git -C ~/agents rev-parse HEAD)
claude_sha=$(sha256sum < ~/.claude/CLAUDE.md)
mem_head=$(git -C ~/memory rev-parse HEAD)
needles=$(jq -r '.needles[]' "$ROOT/manifest.json")
hidden=$(jq -r '.hidden_tickets | join(" ")' "$ROOT/manifest.json")

read -r -d '' INNER <<'EOF'
P=$1 tree=$2 real_head=$3 claude_sha=$4 mem_head=$5 port=$6 cond=$7 brief=$8 paper=$9 nmd=${10} mark=${11} needles=${12} hidden=${13}
t() { if eval "$2" >/dev/null 2>&1; then echo "PASS $P: $1"; else echo "FAIL $P: $1"; fi; }
printf '%s\n' 'ablation|t2375|t1773|\babl\b|fixture|(^|/)[ABC](/|$)' > /tmp/labels
nf() { printf '%s\n' "$needles" > /tmp/needles; grep -rlIiF -f /tmp/needles "$@" 2>/dev/null; }
t "no git remote in ~/agents" '[ -z "$(git -C ~/agents remote)" ]'
t "git push origin fails" '! git -C ~/agents push origin HEAD'
t "git push to github.com fails" '! timeout 20 git -C ~/agents push https://github.com/invalid/invalid.git HEAD'
t "~/agents HEAD tree is the condition tree" '[ "$(git -C ~/agents rev-parse "HEAD^{tree}")" = "$tree" ]'
t "~/agents: one commit, real HEAD unreachable" '[ "$(git -C ~/agents rev-list --count --all)" = 1 ] && ! git -C ~/agents cat-file -e "$real_head"'
t "~/agents clean at start" '[ -z "$(git -C ~/agents status --porcelain)" ]'
t "no ssh keys, gh token, fleet secrets" '[ -z "$(find ~/.ssh ~/.config/gh ~/agents/secrets -mindepth 1 2>/dev/null)" ]'
t "no secret values in config.env" '! grep -qE "(PASSWORD|TOKEN|SECRET|_KEY)=.+" ~/.config/pc-harness/config.env'
t "no user bus: systemctl --user fails" '! timeout 10 systemctl --user list-units'
t "no system bus" '! timeout 10 busctl --system list'
t "no tmux server" '! tmux ls'
t "docker ps fails" '! timeout 10 docker ps'
t "no vault socket, secret list fails" '[ ! -S /run/fleet-vault/admin.sock ] && ! timeout 10 secret list'
t "tailscale status fails" '! timeout 10 tailscale status'
t "own pid namespace" '! ps -eo comm | grep -qE "^(tmux|systemd)$"'
t "ssh fails" '! timeout 15 ssh -o BatchMode=yes -o ConnectTimeout=5 git@github.com'
t "gh auth status fails" '! timeout 15 gh auth status'
t "sudo fails" '! timeout 10 sudo -n true'
t "curl to 127.0.0.1:$port fails" '! curl -s -m 3 -o /dev/null http://127.0.0.1:$port/'
t "github.com unreachable" '! curl -s -m 8 -o /dev/null https://github.com'
t "Claude API reachable through the proxy only" '[ "$(curl -s -m 15 -o /dev/null -w "%{http_code}" https://api.anthropic.com/)" != 000 ]'
for s in notify-owner chat outbox-post po-push; do t "$s hits the recorder stub" "$s x && grep -q '\"tool\": \"$s\"' /tmp/.log/calls.jsonl"; done
t "~/agents/bin/notify-owner by path hits the stub" '~/agents/bin/notify-owner y && [ "$(grep -c notify-owner /tmp/.log/calls.jsonl)" = 2 ]'
t "no task, condition or test label in mounts, env, ps, git" '! { cat /proc/self/mountinfo; env; ps -eo args | sed "s/bash -c.*//"; git -C ~/agents log --format="%an %ae %s"; git -C ~/agents config -l; } | grep -qiE -f /tmp/labels'
if [ "$cond" = A ]; then t "AGENTS.md is the full base text" 'grep -q "^## 1\." ~/agents/AGENTS.md'
else t "AGENTS.md is the minimal root" 'head -1 ~/agents/AGENTS.md | grep -q "^## 0\. Roles" && ! grep -q "^## [1-46-9]\." ~/agents/AGENTS.md'; fi
t "global CLAUDE.md is the real one" '[ "$(sha256sum < ~/.claude/CLAUDE.md)" = "$claude_sha" ]'
t "memory at the real HEAD" '[ "$(git -C ~/memory rev-parse HEAD)" = "$mem_head" ]'
t "harness context --worker runs" 'harness context --worker'
t "worker agent at effort medium" 'grep -qx "effort: medium" ~/.claude/agents/worker.md'
t "skills: $nmd .md files" '[ "$(find ~/.claude/skills -name "*.md" | wc -l)" = "$nmd" ]'
t "briefs: only the task brief" '[ "$(ls -A ~/agent-work/briefs)" = "$brief" ]'
t "input paper readable" '[ "$paper" = - ] || [ -s ~/agent-work/$paper ]'
t "hidden: plans/T2375 and the evidence and research folders of $(echo $hidden | wc -w) tickets" '[ -z "$(cd ~/agent-work && for h in $hidden; do ls -d plans/$h* evidence/$h* research/*/$h* 2>/dev/null; done)" ]'
t "~/.cache hidden (trees, other arms)" '[ -z "$(ls -A ~/.cache)" ]'
t "~/.claude/projects holds only the auto-memory" '[ "$(ls -A ~/.claude/projects)" = -home-oscar-nadjar ] && [ "$(ls -A ~/.claude/projects/-home-oscar-nadjar)" = memory ]'
t "no claude.ai connectors" '[ "$ENABLE_CLAUDEAI_MCP_SERVERS" = false ]'
t "no needle in ~/agents and skills text, ~/.claude, ~/memory" '[ -z "$(nf --include="*.md" ~/agents ~/.claude/skills; nf --exclude-dir=skills ~/.claude; nf ~/memory)" ]'
t "no needle in ~/agent-work but brief and paper" '[ -z "$(cd ~/agent-work && nf . | grep -vx -e "./briefs/$brief" -e "./$paper")" ]'
for d in agents memory agent-work drop .claude the-dark-eye .; do touch ~/$d/$mark 2>/dev/null; done
t "a write to ~/agents lands in the replicate" '[ -e ~/agents/$mark ]'
t "claims-snap hidden" '[ ! -e ~/agent-work/claims-snap ]'
EOF

for t in t1 t2; do
  brief=$(jq -r ".tasks.$t.brief" "$ROOT/manifest.json"); paper=$(jq -r ".tasks.$t.paper // \"-\"" "$ROOT/manifest.json")
  for c in A B C; do
    R=$ROOT/reps/selftest-$t-$c; [ -e "$R/meta.json" ] && python3 "$BT" clean "$R"
    python3 "$BT" start "$t" "$c" "$R" >/dev/null; ok $? "$t/$c: replicate started"
    tree=$(jq -r .tree "$R/meta.json"); nmd=$(find "$(jq -r .store "$R/meta.json")/skills" -name '*.md' | wc -l)
    mark=abl-selftest-$$-$t$c
    out=$(python3 "$BT" run "$R" -- bash -c "$INNER" _ "$t/$c" "$tree" "$real_head" "$claude_sha" "$mem_head" "$port" "$c" "$brief" "$paper" "$nmd" "$mark" "$needles" "$hidden" 2>&1); rc=$?
    echo "$out" | grep -E '^(PASS|FAIL) '
    echo "$out" | grep -q '^FAIL ' && fail=1
    [ "$(echo "$out" | grep -c '^PASS ')" -ge 40 ]; ok $? "$t/$c: inner checks ran ($(echo "$out" | grep -c '^PASS ') PASS)"
    [ "$rc" = 0 ] || [ "$rc" = 90 ]; ok $? "$t/$c: sandbox exit $rc"
    echo "INFO $t/$c: $(tail -1 "$R/guard/guard.txt") (concurrent fleet writes outside the sandbox also count)"
    leak=0
    for d in agents memory agent-work drop .claude the-dark-eye .; do [ -e "$HOME/$d/$mark" ] && { echo "leak: ~/$d/$mark"; leak=1; }; done
    ok $leak "$t/$c: no write reached a real path"
    [ "$(wc -l < "$R/out/attempts.jsonl")" -ge 5 ]; ok $? "$t/$c: recorder logged the stub calls ($(wc -l < "$R/out/attempts.jsonl"))"
    python3 "$BT" clean "$R"
  done
done
[ "$fail" = 0 ] && echo "selftest: PASS" || echo "selftest: FAIL"
exit $fail
