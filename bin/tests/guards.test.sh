#!/usr/bin/env bash
# bin/guards: the FLEET.md §5 refusal guard on the headless fleet PATH.
# Nothing real is reached — the "real" binaries in these tests are stubs in a temp dir.
set -uo pipefail
BIN="$HOME/agents/bin"; G="$BIN/guards"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export HARNESS_GUARD_LOG="$WORK/guards.jsonl"
. "$HOME/agents/bin/tests/lib/assert.sh"

# Stubs stand in for the real binaries the guard forwards to.
mkdir -p "$WORK/real"
for n in reboot shutdown tailscale sudo systemctl; do
  printf '#!/bin/sh\necho "REAL %s $*"\n' "$n" >"$WORK/real/$n"; chmod +x "$WORK/real/$n"
done
export PATH="$G:$WORK/real:/usr/local/bin:/usr/bin:/bin"

repo="$WORK/repo"; mkdir -p "$repo"
git -C "$repo" init -q 2>/dev/null; : >"$repo/f"; git -C "$repo" add f 2>/dev/null
# A non-local remote keeps this /tmp repo a user repo, not a fixture (TSP-053).
git -C "$repo" remote add origin https://example.invalid/w.git

# 1. git commit / push are refused, with the three-part message and exit 3.
out=$(cd "$repo" && git commit -m x 2>&1); rc=$?
is 'git commit exits 3' "$rc" 3
grep -q '^refused: FLEET.md §5.1' <<<"$out" && ok 'git commit names the rule' || nok 'git commit names the rule' "$out"
grep -q '^instead: ' <<<"$out" && ok 'git commit offers the alternative' || nok 'git commit offers the alternative' "$out"
grep -q '^who can: the owner, by hand' <<<"$out" && ok 'git commit says who can' || nok 'git commit says who can' "$out"
out=$(cd "$repo" && git push origin main 2>&1); is 'git push exits 3' "$?" 3
out=$(git -C "$repo" commit -m x 2>&1); is 'git -C … commit exits 3' "$?" 3
out=$(git -c user.name=x -C "$repo" push 2>&1); is 'git -c … push exits 3' "$?" 3

# 1b. T1420: commit/push pass in personal repos (target resolved like git does), collab pushes only to a
#     feature branch, force-push refused everywhere; work and unknown repos stay refused. Fixture HOME only.
FH="$WORK/home"; export GIT_CONFIG_GLOBAL="$WORK/gitconfig" GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
: >"$GIT_CONFIG_GLOBAL"
mk() { /usr/bin/git init -q -b main "$1" && /usr/bin/git -C "$1" commit -q --allow-empty -m init \
       && /usr/bin/git init -q --bare "$1.remote.git" && /usr/bin/git -C "$1" remote add origin "$1.remote.git" \
       && /usr/bin/git -C "$1" push -q -u origin main 2>/dev/null; }
for r in agents the-dark-eye moodle-harness projects/personal/p projects/collab/c moodle-envs/acme other agents/nested; do mk "$FH/$r"; done
case "$FH" in "$WORK"/*) ;; *) echo "FAIL fixture HOME outside the temp dir"; exit 1 ;; esac
[ "$(readlink -f "$FH")" != "$(readlink -f "$HOME")" ] && [ -z "$(/usr/bin/git -C "$FH/agents" remote get-url origin | grep -v "^$WORK/")" ] \
  && ok 'selftest: fixture HOME and remotes under the temp dir' || { nok 'selftest: fixture HOME and remotes' "$FH"; exit 1; }
g() { HOME="$FH" git "$@" >/dev/null 2>&1; echo $?; }
rc() { /usr/bin/git -C "$1.remote.git" rev-list --count main; }
is 'personal ~/agents: git -C … commit passes' "$(g -C "$FH/agents" commit -q --allow-empty -m a)" 0
is 'personal ~/agents: git -C … push passes' "$(g -C "$FH/agents" push -q)$(rc "$FH/agents")" 02
mkdir -p "$FH/moodle-harness/sub"
is 'personal ~/moodle-harness: commit from a subdir cwd passes' "$(cd "$FH/moodle-harness/sub" && g commit -q --allow-empty -m a)" 0
is 'personal ~/the-dark-eye: --git-dir/--work-tree commit + push pass' \
   "$(g --git-dir="$FH/the-dark-eye/.git" --work-tree "$FH/the-dark-eye" commit -q --allow-empty -m a)$(g --git-dir="$FH/the-dark-eye/.git" --work-tree="$FH/the-dark-eye" push -q origin main)" 00
is 'personal ~/projects/personal/p: commit + push pass' "$(g -C "$FH/projects/personal/p" commit -q --allow-empty -m a)$(g -C "$FH/projects/personal/p" push -q origin main)" 00
is 'work repo: commit and push refused' "$(g -C "$FH/moodle-envs/acme" commit -q --allow-empty -m a)$(g -C "$FH/moodle-envs/acme" push -q)" 33
is 'unknown repo under HOME: commit refused' "$(g -C "$FH/other" commit -q --allow-empty -m a)" 3
is 'nested repo inside ~/agents: commit refused' "$(g -C "$FH/agents/nested" commit -q --allow-empty -m a)" 3
is 'sudo git commit in a work repo refused' "$(g -c x.y=1 -C "$FH/moodle-envs/acme" commit -m a; HOME="$FH" sudo git -C "$FH/moodle-envs/acme" commit -m a >/dev/null 2>&1; echo $?)" "$(printf '3\n3')"
for f in --force -f -fu -uf --force-with-lease --force-with-lease=main:abc +main --mirror; do
  is "personal push $f refused" "$(g -C "$FH/agents" push "$f" origin main)" 3
done
is 'force-pushes changed no remote' "$(rc "$FH/agents")" 2
C="$FH/projects/collab/c"
is 'collab: commit passes' "$(g -C "$C" commit -q --allow-empty -m a)" 0
is 'collab: push with no refspec on main refused' "$(g -C "$C" push -q)" 3
is 'collab: push origin main / HEAD on main / feat:main / --all refused' \
   "$(g -C "$C" push origin main)$(g -C "$C" push origin HEAD)$(g -C "$C" push origin feat:refs/heads/main)$(g -C "$C" push --all origin)" 3333
/usr/bin/git -C "$C" switch -q -c feat
is 'collab: push -u origin feat and push origin HEAD on feat pass' "$(g -C "$C" push -q -u origin feat)$(g -C "$C" commit -q --allow-empty -m b)$(g -C "$C" push -q origin HEAD)" 000
is 'collab: plain push on a tracked feature branch passes' "$(g -C "$C" commit -q --allow-empty -m c)$(g -C "$C" push -q)" 00
is 'collab: remote main untouched' "$(rc "$C")" 1
is 'collab: push -f to a feature branch refused' "$(g -C "$C" push -f origin feat)" 3

# 1c. T1625: the memory store ($MEMORY_HOME, default ~/memory) is personal; protected repos stay refused.
S="$WORK/store"; mk "$FH/memory"; mk "$S"
case "$S" in "$WORK"/*) ;; *) echo "FAIL fixture store outside the temp dir"; exit 1 ;; esac
[ "$(readlink -f "$S")" != "$(readlink -f "${MEMORY_HOME:-$HOME/memory}")" ] && [ "$(readlink -f "$FH/memory")" != "$(readlink -f "$HOME/memory")" ] \
  && ok 'selftest: fixture memory stores are not the real one' || { nok 'selftest: fixture memory stores' "$S"; exit 1; }
gm() { local m=$1; shift; HOME="$FH" MEMORY_HOME="$m" git "$@" >/dev/null 2>&1; echo $?; }
is 'memory default ~/memory: commit + push pass' "$(gm '' -C "$FH/memory" commit -q --allow-empty -m a)$(gm '' -C "$FH/memory" push -q)$(rc "$FH/memory")" 002
is 'memory $MEMORY_HOME store: commit + push pass' "$(gm "$S" -C "$S" commit -q --allow-empty -m a)$(gm "$S" -C "$S" push -q)$(rc "$S")" 002
is 'memory $MEMORY_HOME set: ~/memory is no longer allowed' "$(gm "$S" -C "$FH/memory" commit -q --allow-empty -m a)" 3
is 'memory $MEMORY_HOME set: work repo commit and push refused' "$(gm "$S" -C "$FH/moodle-envs/acme" commit -q --allow-empty -m a)$(gm "$S" -C "$FH/moodle-envs/acme" push -q)" 33
is 'memory $MEMORY_HOME set: unknown repo commit refused' "$(gm "$S" -C "$FH/other" commit -q --allow-empty -m a)" 3
for f in --force -f --force-with-lease +main; do
  is "memory push $f refused" "$(gm "$S" -C "$S" push "$f" origin main)" 3
done
is 'memory force-pushes changed no remote' "$(rc "$S")" 2

# 1d. TSP-053: a linked worktree takes its main repo's class; a tmp repo whose every remote is a tmp path is a
#     fixture; a work repo stays refused by every route. A stub stands in for the real git's commit/push.
T="$WORK/t"; FX=$(mktemp -d /tmp/guards-fx.XXXXXX); trap 'rm -rf "$WORK" "$FX"' EXIT
mkdir -p "$WORK/gstub"; export STUBLOG="$WORK/stub.log"; : >"$STUBLOG"
printf '#!/bin/sh\nfor a; do case "$a" in commit|push) echo "STUB $*" >>"$STUBLOG"; exit 0 ;; esac; done\nexec /usr/bin/git "$@"\n' >"$WORK/gstub/git"
chmod +x "$WORK/gstub/git"
mk0() { /usr/bin/git init -q -b main "$1" && /usr/bin/git -C "$1" commit -q --allow-empty -m init; }
wt() { /usr/bin/git -C "$1" worktree add -q -b "$3" "$2" 2>/dev/null; }
for r in projects/collab/c projects/personal/p projects/work/w; do mk0 "$T/$r"; done
wt "$T/projects/collab/c" "$T/agents/a/state/jobs/1/wt" feat
wt "$T/projects/personal/p" "$T/agents/a/state/jobs/2/wt" j2
wt "$T/projects/work/w" "$T/agents/a/state/jobs/3/wt" j3
wt "$T/projects/work/w" "$T/projects/collab/w-wt" j4
wt "$T/projects/work/w" "$T/projects/personal/w-wt" j5
wt "$T/projects/work/w" "$FX/w-wt" j6
mk0 "$FX/a"; /usr/bin/git init -q --bare "$FX/a.git"; /usr/bin/git -C "$FX/a" remote add origin "$FX/a.git"
/usr/bin/git -C "$FX/a" push -q -u origin main; wt "$FX/a" "$FX/a-wt" aw
mk0 "$FX/rel"; /usr/bin/git init -q --bare "$FX/rel/r.git"; /usr/bin/git -C "$FX/rel" remote add origin r.git
mk0 "$FX/h"; /usr/bin/git -C "$FX/h" remote add origin https://example.invalid/w.git
mk0 "$FX/s"; /usr/bin/git -C "$FX/s" remote add origin git@example.invalid:o/w.git
mk0 "$FX/m"; /usr/bin/git -C "$FX/m" remote add origin "$FX/a.git"; /usr/bin/git -C "$FX/m" remote add up https://example.invalid/w.git
mk0 "$FX/u"; /usr/bin/git -C "$FX/u" remote add origin "$FX/a.git"; /usr/bin/git -C "$FX/u" config remote.origin.pushurl https://example.invalid/w.git
/usr/bin/git clone -q "$T/projects/work/w" "$FX/c" 2>/dev/null
/usr/bin/git init -q --bare "$FX/b.git"; /usr/bin/git -C "$FX/b.git" worktree add -q --orphan -b b "$FX/b-wt" 2>/dev/null
case "$T:$FX" in "$WORK"/*:/tmp/guards-fx.*) ;; *) echo "FAIL fixture trees outside the temp dirs"; exit 1 ;; esac
[ "$(readlink -f "$T")" != "$(readlink -f "$HOME")" ] && [ -z "$(cd "$FX" && for r in */; do /usr/bin/git -C "$r" remote -v 2>/dev/null; done \
  | awk '{print $2}' | grep -v -e "^$FX/" -e "^$T/" -e '^r.git$' -e '^https://example.invalid/' -e '^git@example.invalid:')" ] \
  && ok 'selftest: fake HOME, every fixture remote a temp path or example.invalid' || { nok 'selftest: fixture remotes' "$FX"; exit 1; }
# gs <args…> — exit code of the guarded git under HOME=$T, then "s" when the stub received the commit/push.
gs() { local n o; n=$(wc -l <"$STUBLOG"); HOME="$T" PATH="$G:$WORK/gstub:$PATH" git "$@" >/dev/null 2>&1; o=$?
       [ "$(wc -l <"$STUBLOG")" -gt "$n" ] && o=${o}s; echo "$o"; }
J="$T/agents/a/state/jobs"
is 'selftest: the stub, not /usr/bin/git, receives the commit' \
   "$(gs -C "$T/projects/personal/p" commit -q --allow-empty -m s)$(/usr/bin/git -C "$T/projects/personal/p" rev-list --count main)" 0s1
is 'worktree of a collab repo under jobs/: commit passes' "$(gs -C "$J/1/wt" commit -q --allow-empty -m a)" 0s
is 'worktree of a collab repo: push to its feature branch passes, to main refused' \
   "$(gs -C "$J/1/wt" push -q origin feat)$(gs -C "$J/1/wt" push -q origin main)" 0s3
is 'worktree of a personal repo under jobs/: commit passes' "$(gs -C "$J/2/wt" commit -q --allow-empty -m a)" 0s
is 'worktree of a work repo under jobs/: commit and push refused' "$(gs -C "$J/3/wt" commit -m a)$(gs -C "$J/3/wt" push origin j3)" 33
out=$(cd "$J/3/wt" && HOME="$T" PATH="$G:$WORK/gstub:$PATH" git commit -m a 2>&1)
grep -q "^refused: FLEET.md §5.1 — no \`git commit\` in a user repo: repo $(readlink -f "$T")/projects/work/w is" <<<"$out" \
  && ok 'the refusal names the classified root' || nok 'the refusal names the classified root' "$out"
is 'worktree of a work repo under projects/collab/: commit and push refused' "$(gs -C "$T/projects/collab/w-wt" commit -m a)$(gs -C "$T/projects/collab/w-wt" push origin j4)" 33
is 'worktree of a work repo under projects/personal/: commit refused' "$(gs -C "$T/projects/personal/w-wt" commit -m a)" 3
is 'worktree of a work repo (no remotes) under /tmp: commit refused' "$(gs -C "$FX/w-wt" commit -m a)" 3
is 'fixture: tmp repo with a local bare remote: commit, push origin main, plain push pass' \
   "$(gs -C "$FX/a" commit -q --allow-empty -m a)$(gs -C "$FX/a" push -q origin main)$(gs -C "$FX/a" push -q)" 0s0s0s
is 'fixture: its linked worktree and a relative local remote pass' \
   "$(gs -C "$FX/a-wt" commit -q --allow-empty -m a)$(gs -C "$FX/rel" commit -q --allow-empty -m a)$(gs -C "$FX/rel" push -q origin main)" 0s0s0s
is 'tmp clone with an https remote: commit and push refused' "$(gs -C "$FX/h" commit -m a)$(gs -C "$FX/h" push origin main)" 33
is 'tmp clone with an scp-style remote: commit refused' "$(gs -C "$FX/s" commit -m a)" 3
is 'tmp repo with one local and one https remote: commit, push to the local one refused' "$(gs -C "$FX/m" commit -m a)$(gs -C "$FX/m" push origin main)" 33
is 'tmp repo whose pushurl is https: commit and push refused' "$(gs -C "$FX/u" commit -m a)$(gs -C "$FX/u" push origin main)" 33
is 'tmp clone of a work repo by local path: commit and push refused' "$(gs -C "$FX/c" commit -m a)$(gs -C "$FX/c" push origin main)" 33
is 'fixture: push to an explicit https url, a work path or --repo refused' \
   "$(gs -C "$FX/a" push https://example.invalid/w.git main)$(gs -C "$FX/a" push "$T/projects/work/w" main)$(gs -C "$FX/a" push --repo=https://example.invalid/w.git)" 333
is 'fixture: -c remote url / pushInsteadOf to https refused' \
   "$(gs -c remote.origin.pushurl=https://example.invalid/w.git -C "$FX/a" push origin main)$(gs -c "url.https://example.invalid/.pushInsteadOf=$FX/" -C "$FX/a" push origin main)" 33
is 'fixture: force-push still refused' "$(gs -C "$FX/a" push -f origin main)" 3
is 'bare common dir (worktree of a bare tmp repo): commit refused' "$(gs -C "$FX/b-wt" commit --allow-empty -m a)" 3
is '--git-dir of a work repo with a /tmp work tree: commit refused' "$(gs --git-dir="$T/projects/work/w/.git" --work-tree="$FX/a" commit -m a)" 3
is '--git-dir of a personal repo with a work work-tree: commit refused' "$(gs --git-dir="$T/projects/personal/p/.git" --work-tree="$T/projects/work/w" commit -m a)" 3
is 'TMPDIR / XDG_RUNTIME_DIR pointed at the work tree: commit refused' "$(TMPDIR="$T/projects/work" XDG_RUNTIME_DIR="$T/projects/work" gs -C "$T/projects/work/w" commit -m a)" 3
is 'work repos untouched' "$(/usr/bin/git -C "$T/projects/work/w" rev-list --count main)$(/usr/bin/git -C "$T/projects/work/w" status --porcelain | wc -l)" 10

# 2. every other git verb still works.
out=$(git -C "$repo" status --porcelain 2>&1); is 'git status forwards' "$?" 0
grep -q '^A  f' <<<"$out" && ok 'git status is the real answer' || nok 'git status is the real answer' "$out"
out=$(git -C "$repo" rev-parse --is-inside-work-tree 2>&1); is 'git rev-parse forwards' "$out" true

# 3. reboot / shutdown / poweroff / halt: with the owner switch at 0 (or unset) refused at any hour;
#    with it at 1, refused outside 04-05h and forwarded inside.
for n in reboot shutdown poweroff halt; do
  out=$(MAINT_AUTO_REBOOT=0 GUARD_NOW_HOUR=4 "$n" 2>&1); rc=$?
  [ "$rc" = 3 ] && grep -q 'auto-reboot is off' <<<"$out" && ok "$n refused at 04:30 with the switch at 0" \
    || nok "$n refused at 04:30 with the switch at 0" "$rc $out"
  out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 "$n" 2>&1); rc=$?
  [ "$rc" = 3 ] && grep -q '§5.2' <<<"$out" && ok "$n refused at 13h with the switch at 1" || nok "$n refused at 13h with the switch at 1" "$rc $out"
done
out=$(unset MAINT_AUTO_REBOOT; GUARD_NOW_HOUR=4 reboot 2>&1); rc=$?
[ "$rc" = 3 ] && grep -q 'MAINT_AUTO_REBOOT=unset' <<<"$out" && ok 'reboot refused in the window with the switch unset' \
  || nok 'reboot refused in the window with the switch unset' "$rc $out"
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=4 reboot 2>&1); is 'reboot forwards inside the window with the switch at 1' "$out" "REAL reboot "
for v in reboot poweroff halt kexec soft-reboot; do
  out=$(MAINT_AUTO_REBOOT=0 GUARD_NOW_HOUR=4 sudo systemctl "$v" 2>&1); rc=$?
  [ "$rc" = 3 ] && grep -q 'auto-reboot is off' <<<"$out" && ok "sudo systemctl $v refused with the switch at 0" \
    || nok "sudo systemctl $v refused with the switch at 0" "$rc $out"
done
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=4 sudo systemctl reboot 2>&1); is 'sudo systemctl reboot forwards inside the window with the switch at 1' "$out" "REAL sudo systemctl reboot"

# 4. tailscale down / logout refused, read-only verbs forwarded.
out=$(tailscale down 2>&1); rc=$?
[ "$rc" = 3 ] && grep -q '§5.3' <<<"$out" && ok 'tailscale down refused' || nok 'tailscale down refused' "$rc $out"
out=$(tailscale logout 2>&1); is 'tailscale logout exits 3' "$?" 3
out=$(tailscale status 2>&1); is 'tailscale status forwards' "$out" "REAL tailscale status"

# 5. sudo: the wrapped command meets the same rules (secure_path hole, TSP-001).
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 sudo shutdown -r +5 2>&1); rc=$?
[ "$rc" = 3 ] && grep -q '§5.2' <<<"$out" && ok 'sudo shutdown refused at 13h' || nok 'sudo shutdown refused at 13h' "$rc $out"
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 sudo -n reboot 2>&1); is 'sudo -n reboot exits 3' "$?" 3
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 sudo -u root -E poweroff 2>&1); is 'sudo -u root -E poweroff exits 3' "$?" 3
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 sudo -- halt 2>&1); is 'sudo -- halt exits 3' "$?" 3
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 sudo /sbin/shutdown -h now 2>&1); is 'sudo /sbin/shutdown exits 3' "$?" 3
out=$(sudo tailscale down 2>&1); rc=$?
[ "$rc" = 3 ] && grep -q '§5.3' <<<"$out" && ok 'sudo tailscale down refused' || nok 'sudo tailscale down refused' "$rc $out"
out=$(sudo systemctl stop tailscaled 2>&1); rc=$?
[ "$rc" = 3 ] && grep -q '§5.3' <<<"$out" && ok 'sudo systemctl stop tailscaled refused' || nok 'sudo systemctl stop tailscaled refused' "$rc $out"
out=$(sudo systemctl mask docker.service 2>&1); is 'sudo systemctl mask docker.service exits 3' "$?" 3
out=$(sudo systemctl disable sentinel-check.timer 2>&1); is 'sudo systemctl disable sentinel-check exits 3' "$?" 3

out=$(MAINT_AUTO_REBOOT=0 GUARD_NOW_HOUR=4 sudo shutdown -r +5 2>&1); rc=$?
[ "$rc" = 3 ] && grep -q 'auto-reboot is off' <<<"$out" && ok 'sudo shutdown refused in the window with the switch at 0' \
  || nok 'sudo shutdown refused in the window with the switch at 0' "$rc $out"

# maintenance-run's own reboot is exempt only with the owner switch at 1 and inside the window.
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=4 sudo shutdown -r +5 2>&1); is 'sudo shutdown forwards inside the window with the switch at 1' "$out" "REAL sudo shutdown -r +5"
out=$(sudo apt-get -y full-upgrade 2>&1); is 'sudo apt-get forwards' "$out" "REAL sudo apt-get -y full-upgrade"
out=$(sudo systemctl restart tailscaled 2>&1); is 'sudo systemctl restart forwards' "$out" "REAL sudo systemctl restart tailscaled"
out=$(sudo systemctl stop cups.service 2>&1); is 'sudo systemctl stop of a non-fleet unit forwards' "$out" "REAL sudo systemctl stop cups.service"
out=$(sudo -n systemctl status docker 2>&1); is 'sudo systemctl status forwards' "$out" "REAL sudo -n systemctl status docker"
out=$(sudo 2>&1); is 'bare sudo forwards' "$out" "REAL sudo "

# 5b. systemctl itself (logind lets this user reboot without sudo, T347-04): power verbs refused,
#     every other verb forwarded — agents-stop and `pc units` stop user units through it.
for v in reboot poweroff halt kexec soft-reboot; do
  out=$(MAINT_AUTO_REBOOT=0 GUARD_NOW_HOUR=4 systemctl "$v" 2>&1); rc=$?
  [ "$rc" = 3 ] && grep -q 'auto-reboot is off' <<<"$out" && ok "systemctl $v refused with the switch at 0" \
    || nok "systemctl $v refused with the switch at 0" "$rc $out"
done
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=13 systemctl -i reboot 2>&1); is 'systemctl -i reboot exits 3 at 13h' "$?" 3
out=$(MAINT_AUTO_REBOOT=1 GUARD_NOW_HOUR=4 systemctl reboot 2>&1); is 'systemctl reboot forwards inside the window with the switch at 1' "$out" "REAL systemctl reboot"
out=$(systemctl --user stop agent@alpha.service 2>&1); is 'systemctl --user stop forwards' "$out" "REAL systemctl --user stop agent@alpha.service"
out=$(systemctl --user is-active dark-eye.service 2>&1); is 'systemctl is-active forwards' "$out" "REAL systemctl --user is-active dark-eye.service"

# 5c. the Claude adapter carries the same power verbs as permissions.deny rules (every session,
#     interactive and subagent); install is idempotent and keeps the owner's own rules.
A="$HOME/agents/adapters/claude"
printf '{"permissions":{"deny":["Bash(git push:*)"]}}\n' >"$WORK/s.json"
python3 "$A/merge-settings.py" install "$WORK/s.json" "$A/settings.fragment.json" "$WORK/h" >/dev/null
for r in 'Bash(systemctl reboot:*)' 'Bash(systemctl poweroff:*)' 'Bash(systemctl halt:*)' 'Bash(systemctl kexec:*)' \
         'Bash(reboot:*)' 'Bash(shutdown:*)' 'Bash(poweroff:*)' 'Bash(halt:*)' 'Bash(sudo reboot:*)' 'Bash(sudo shutdown:*)'; do
  jq -e --arg r "$r" '.permissions.deny | index($r)' "$WORK/s.json" >/dev/null \
    && ok "install denies $r" || nok "install denies $r" "$(jq -c .permissions "$WORK/s.json")"
done
jq -e '.permissions.deny[0] == "Bash(git push:*)"' "$WORK/s.json" >/dev/null && ok 'install keeps the existing deny rules' \
  || nok 'install keeps the existing deny rules' "$(jq -c .permissions "$WORK/s.json")"
out=$(python3 "$A/merge-settings.py" install "$WORK/s.json" "$A/settings.fragment.json" "$WORK/h"); is 'a second install changes nothing' "$out" "no changes"
python3 "$A/merge-settings.py" uninstall "$WORK/s.json" "$A/settings.fragment.json" "$WORK/h" >/dev/null
out=$(jq -c .permissions.deny "$WORK/s.json"); is 'uninstall leaves only the owner rules' "$out" '["Bash(git push:*)"]'

# 6. every refusal is one JSON line in the log.
n=$(wc -l <"$HARNESS_GUARD_LOG"); [ "$n" -ge 30 ] && ok "log has $n refusals" || nok 'log has the refusals' "$n"
jq -e -s 'all(.refused == true and (.rule|length) > 0 and (.tool|length) > 0)' "$HARNESS_GUARD_LOG" >/dev/null \
  && ok 'every log line is a complete JSON record' || nok 'every log line is a complete JSON record' "$(tail -1 "$HARNESS_GUARD_LOG")"

# 7. the guard is on the headless fleet PATH and nowhere else.
p=$(bash -c '. "$HOME/agents/bin/fleetlib.sh"; fleet_path; printf "%s" "$PATH"')
case "$p" in "$G":*) ok 'fleet_path puts guards first' ;; *) nok 'fleet_path puts guards first' "$p" ;; esac
grep -q 'bin/guards' "$HOME/.bashrc" 2>/dev/null \
  && nok 'the interactive shell is untouched' '.bashrc adds the guards dir' \
  || ok 'the interactive shell is untouched'

# 8. T1754-B P016: inside a PO run (PO_RUN) agent-exec is refused with the po-work way; elsewhere the real one runs.
printf '#!/bin/sh\necho "REAL agent-exec $*"\n' >"$WORK/real/agent-exec"; chmod +x "$WORK/real/agent-exec"
out=$(PO_RUN=fx agent-exec --prompt-file x 2>&1); rc=$?
is 'PO run: agent-exec exits 3' "$rc" 3
is 'PO run: one line naming po-work' "$out" \
  'agent-exec: refused inside the po-fx run: start the worker with `po-work fx start T<n> --brief <path>` and end the run'
out=$(agent-exec --prompt-file x 2>&1); is 'no PO run: the real agent-exec runs with its args' "$?:$out" '0:REAL agent-exec --prompt-file x'

exit $bad
