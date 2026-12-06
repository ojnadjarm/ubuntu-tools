#!/usr/bin/env bash
# T381: brief-lint flags a missing CHECK (T1754: the only required rule; T401: warns on /dev/zero fed to script/tmux); agent-verify writes green/red check.json into a temp AGENT_WORK only.
set -uo pipefail
BIN="$HOME/agents/bin"
FIX="$BIN/tests/fixtures/brief-check"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
export AGENT_WORK="$WORK" MEMORY_HOME="$WORK/memory"
. "$HOME/agents/bin/tests/lib/assert.sh"
ITEMS=$'Goal (*intent*): x\nWhere: x\nOut of scope: x\nClaim: x\nReport: x\nMemory: memory load x · Guides: none\n'  # T2382: the 8 items

# 1. lint: green (rules via _common include) and red pass; bare misses the CHECK; a CHECK alone passes (T1754).
"$BIN/brief-lint" "$FIX/T901-green.md" "$FIX/T902-red.md" >/dev/null && ok 'lint passes complete briefs' || nok 'lint complete' 'rc != 0'
out=$("$BIN/brief-lint" "$FIX/T903-bare.md"); rc=$?
[ "$rc" = 1 ] && grep -q 'missing goal (copy/intent), where, out of scope, claim, report, guides, check$' <<<"$out" && ok 'lint flags the missing CHECK on bare brief' || nok 'lint bare' "rc=$rc $out"
printf 'CHECK: true\n' >"$WORK/T906-check-only.md"
out=$("$BIN/brief-lint" "$WORK/T906-check-only.md"); rc=$?
[ "$rc" = 1 ] && [ "$out" = "FAIL $WORK/T906-check-only.md: missing goal (copy/intent), where, out of scope, claim, report, guides" ] && ok 'lint fails a brief with a CHECK and none of the other items (T2382)' || nok 'lint check only' "rc=$rc $out"
[ "$("$BIN/brief-lint" --summary "$FIX"/T90*.md)" = 'pass 2/3 · goal (copy/intent) 2/3 · where 2/3 · out of scope 2/3 · claim 2/3 · report 2/3 · guides 2/3 · check 2/3' ] \
  && ok 'summary counts' || nok 'summary' "$("$BIN/brief-lint" --summary "$FIX"/T90*.md)"

# 2. verify green: rc 0, backticks stripped, json ok=true under the temp AGENT_WORK.
"$BIN/agent-verify" "$FIX/T901-green.md" >/dev/null; rc=$?
j="$WORK/evidence/T901/check.json"
[ "$rc" = 0 ] && python3 -c "import json,sys;d=json.load(open('$j'));sys.exit(not(d['ok'] and d['rc']==0 and d['check']=='echo hello && true' and d['stdout_tail']=='hello'))" \
  && ok 'green check.json' || nok 'green' "rc=$rc"

# 3. verify red: rc 1, json ok=false rc=3 with stderr.
"$BIN/agent-verify" "$FIX/T902-red.md" >/dev/null; rc=$?
j="$WORK/evidence/T902/check.json"
[ "$rc" = 1 ] && python3 -c "import json,sys;d=json.load(open('$j'));sys.exit(not(d['ok'] is False and d['rc']==3 and d['stderr_tail']=='boom'))" \
  && ok 'red check.json' || nok 'red' "rc=$rc"

# 4. no CHECK line: rc 2, nothing written; timeout gives rc 124.
"$BIN/agent-verify" "$FIX/T903-bare.md" 2>/dev/null; rc=$?
[ "$rc" = 2 ] && [ ! -e "$WORK/evidence/T903" ] && ok 'no CHECK → rc 2, no evidence' || nok 'no CHECK' "rc=$rc"
printf 'CHECK: sleep 5\n' > "$WORK/T904-slow.md"
"$BIN/agent-verify" --timeout 1 "$WORK/T904-slow.md" >/dev/null; rc=$?
[ "$rc" = 1 ] && grep -q '"rc": 124' "$WORK/evidence/T904/check.json" && ok 'timeout → rc 124 recorded' || nok 'timeout' "rc=$rc"
# T412: a timeout kills the whole process group, so a backgrounded grandchild does not survive.
printf 'CHECK: sleep 300 & echo $! > %s/T905.pid; wait\n' "$WORK" > "$WORK/T905-bg.md"
"$BIN/agent-verify" --timeout 2 "$WORK/T905-bg.md" >/dev/null; rc=$?
pid=$(cat "$WORK/T905.pid" 2>/dev/null); sleep 0.2
alive=0; [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && { alive=1; kill "$pid"; }
[ "$rc" = 1 ] && [ "$alive" = 0 ] && grep -q '"rc": 124' "$WORK/evidence/T905/check.json" \
  && ok 'timeout kills the process group (0 survivors)' || nok 'timeout group' "rc=$rc survivors=$alive"

# 5. decisions ledger (T396, dropped T1754: the memory cards carry the decisions): a brief naming a project without its ledger is quiet, rc 0.
out=$("$BIN/brief-lint" "$FIX/T910-noref.md"); rc=$?
[ "$rc" = 0 ] && ! grep -q 'decisions ledger' <<<"$out" \
  && ok 'lint gives no decisions-ledger warning' || nok 'decisions quiet' "rc=$rc $out"
out=$("$BIN/brief-lint" "$FIX/T911-ref.md"); rc=$?
[ "$rc" = 0 ] && ! grep -q WARN <<<"$out" && ok 'lint quiet when the ledger is named' || nok 'decisions quiet' "rc=$rc $out"

# 6. /dev/zero into script/tmux (T401): brief and --tests DIR warn, rc stays 0; the real tests folder is clean.
out=$("$BIN/brief-lint" "$FIX/T912-devzero.md"); rc=$?
[ "$rc" = 0 ] && grep -q "^WARN .*T912-devzero.md:2: /dev/zero feeds script/tmux" <<<"$out" \
  && ok 'lint warns on /dev/zero in a brief' || nok 'devzero brief' "rc=$rc $out"
mkdir "$WORK/tests"; z='/dev/'zero
printf 'cat %s | tmux attach -t a\nhead -c 9 %s > f\n' "$z" "$z" > "$WORK/tests/x.test.sh"
out=$("$BIN/brief-lint" --tests "$WORK/tests"); rc=$?
[ "$rc" = 0 ] && [ "$out" = "WARN $WORK/tests/x.test.sh:1: /dev/zero feeds script/tmux; use </dev/null or \`sleep inf |\`" ] \
  && ok 'lint --tests warns once, rc 0' || nok 'devzero tests' "rc=$rc $out"
out=$("$BIN/brief-lint" --tests); [ -z "$out" ] && ok 'bin/tests has no /dev/zero feed' || nok 'bin/tests devzero' "$out"

# 6a. time limits (T1631, owner 2026-11-11: no time limits in briefs): each one warns, rc stays 0; a negated mention is quiet.
out=$("$BIN/brief-lint" "$FIX/T913-timelimit.md"); rc=$?
[ "$rc" = 0 ] && [ "$(grep -c '^WARN .*T913-timelimit.md: sets a time limit' <<<"$out")" = 3 ] \
  && grep -q '"Time box"' <<<"$out" && grep -q '"You have 1 hour"' <<<"$out" && grep -q '"At 45 min, report what you have and stop"' <<<"$out" \
  && ok 'lint warns on 3 time limits, rc 0' || nok 'time limit warn' "rc=$rc $out"
out=$("$BIN/brief-lint" "$FIX/T914-notimelimit.md"); rc=$?
[ "$rc" = 0 ] && ! grep -q WARN <<<"$out" && ok 'lint quiet on "no time limit, time box"' || nok 'time limit quiet' "rc=$rc $out"

# 6b. change tiers (T1399): a CHECK at the full tier (perf gate, whole run.sh) without `Class: engine` warns, rc stays 0.
tb() { printf '# %s\nFILE-CLAIMS, test changes noted. Report: max 5 lines.\n%s%sCHECK: %s\n' "$1" "$ITEMS" "$2" "$3" >"$WORK/$1.md"; "$BIN/brief-lint" "$WORK/$1.md"; }
out=$(tb T1 '' 'cd ~/m/client && npm run test:perf'); rc=$?
[ "$rc" = 0 ] && grep -q "^WARN .*T1.md: CHECK runs test:perf but the brief has no \`Class: engine\` line" <<<"$out" && ok 'tier: test:perf without Class warns' || nok 'tier perf' "rc=$rc $out"
out=$(tb T2 '' 'bash ~/agents/bin/tests/run.sh -j 8'); grep -q 'CHECK runs tests/run.sh without --only' <<<"$out" && ok 'tier: full run.sh warns' || nok 'tier run.sh' "$out"
out=$(tb T3 '' 'bash ~/agents/bin/tests/run.sh --only x.test.sh'); ! grep -q 'CHECK runs' <<<"$out" && ok 'tier: run.sh --only is quiet' || nok 'tier only' "$out"
out=$(tb T4 $'Class: engine\n' 'npm run test:all'); ! grep -q 'CHECK runs' <<<"$out" && ok 'tier: Class: engine is quiet' || nok 'tier engine' "$out"

# 7. --backlog (T913): fields, one CHECK each, consecutive ids, --min CHECKs, top-K Files disjoint, heavy calls niced.
bl() {  # bl FILE: five clean tickets T801..T805; a grep naming make.sh is not a call
  for k in 1 2 3 4 5; do
    printf '## %s. T80%s Title\n- Size S · auto-ok\n- Files: ~/x/t%s.sh (new), ~/x/d%s/ (after T80%s)\n- Success: ok\n' "$k" "$k" "$k" "$k" "$k"
    printf 'CHECK: nice -n 19 bash ~/x/t%s.sh && grep -q make.sh ~/x/t%s.sh && ci-window && blender -b\n\n' "$k" "$k"
  done > "$1"; }
B="$WORK/bl.md"; bl "$B"
out=$("$BIN/brief-lint" --backlog "$B" --min 5 --top 5); rc=$?
[ "$rc" = 0 ] && [ "$out" = 'backlog: 5 tickets, 0 problems' ] && ok 'backlog clean → rc 0' || nok 'backlog clean' "rc=$rc $out"
out=$("$BIN/brief-lint" --backlog "$B"); rc=$?
[ "$rc" = 1 ] && grep -qx 'backlog: 5 CHECKs < 20' <<<"$out" && ok 'backlog --min default 20 named' || nok 'backlog min' "rc=$rc $out"
sed -i 's#^- Files: ~/x/t5.sh (new)#- Files: ~/x/d2/f.sh#' "$B"
out=$("$BIN/brief-lint" --backlog "$B" --min 5); rc=$?
[ "$rc" = 1 ] && grep -qx "#2 T802 and #5 T805: both claim $HOME/x/d2/f.sh" <<<"$out" && ok 'backlog overlap #2/#5 (dir covers child) named' || nok 'backlog overlap' "rc=$rc $out"
"$BIN/brief-lint" --backlog "$B" --min 5 --top 4 >/dev/null && ok 'backlog overlap outside --top ignored' || nok 'backlog top' 'rc != 0'
bl "$B"; sed -i 's#^CHECK: nice -n 19 bash ~/x/t3.sh#CHECK: cd ~/x \&\& bin/tests/run.sh --only t3 | grep -q ok \&\& nice -n 19 bash ~/x/t3.sh#; s#ci-window && blender -b##' "$B"
out=$("$BIN/brief-lint" --backlog "$B" --min 5); rc=$?
[ "$rc" = 1 ] && [ "$(grep -c 'without' <<<"$out")" = 1 ] && grep -qx '#3 T803: CHECK calls run.sh without `nice -n 19` or `ci-window &&`' <<<"$out" \
  && ok 'backlog un-niced run.sh named (1 hit)' || nok 'backlog nice' "rc=$rc $out"
bl "$B"; sed -i '/^- Files: ~\/x\/t4.sh/d; s/^## 5. T805/## 5. T807/; /CHECK: nice -n 19 bash ~\/x\/t1.sh/p' "$B"
out=$("$BIN/brief-lint" --backlog "$B" --min 5); rc=$?
[ "$rc" = 1 ] && grep -qx '#4 T804: missing Files' <<<"$out" && grep -qx '#5 T807: id not consecutive after T804' <<<"$out" \
  && grep -qx '#1 T801: 2 CHECK lines, want 1' <<<"$out" && grep -qx 'backlog: 5 tickets, 3 problems' <<<"$out" \
  && ok 'backlog missing Files, id gap, 2 CHECKs named' || nok 'backlog fields' "rc=$rc $out"
bl "$B"; sed -i 's#^- Files: ~/x/t1.sh (new), .*#- Files: ~/x/a1 (after T5, T6), ~/x/av (`--recheck [--since 7d]`), ~/x/{p,q}/S.md#;
  s#^- Files: ~/x/t2.sh (new), .*#- Files: ~/x/a2 (after T5, T6), ~/x/av, ~/x/q/S.md#;
  s#^- Size S · auto-ok$#- Size S#; s#^- Success: ok#- Success: auto-ok#;
  s#^CHECK: nice -n 19 bash ~/x/t3.sh#CHECK: timeout 600 run.sh \&\& sudo blender -b \&\& nice ffmpeg -i a#; s#ci-window && blender -b##' "$B"
out=$("$BIN/brief-lint" --backlog "$B" --min 5); rc=$?
[ "$rc" = 1 ] && grep -qx "#1 T801 and #2 T802: both claim $HOME/x/av" <<<"$out" && grep -qx "#1 T801 and #2 T802: both claim $HOME/x/q/S.md" <<<"$out" \
  && ! grep -q 'T6)' <<<"$out" && [ "$(grep -c '#3 T803: CHECK calls' <<<"$out")" = 3 ] && [ "$(grep -c 'missing gate' <<<"$out")" = 5 ] \
  && grep -qx 'backlog: 5 tickets, 10 problems' <<<"$out" \
  && ok 'backlog notes/braces parsed, timeout/sudo/bare nice flagged, gate only on Size' || nok 'backlog T913 fixes' "rc=$rc $out"

# 8. project status (T2076): a brief naming a project folder the orchestrator runs (no PO) must name its
#    ~/agents/po-<p>/state/BACKLOG.md; a mapped project with no status folder fails; PO, protected and harness folders are quiet.
S="$WORK/agents"; P="$WORK/proj"; mkdir -p "$MEMORY_HOME" "$S/po-zeb/state" "$S/po-one/state" "$S/po-own/state" "$S/po-own/inbox"
printf '%s zeb\n%s gam\n%s gam\n%s own\n%s own\n%s sec protected\nseat:zeb zeb\n' \
  "$P/zeb" "$P/gam/one" "$P/gam/two" "$P/ownd" "$S/po-own" "$P/sec" >"$MEMORY_HOME/domains.map"
printf '# zeb: backlog\n' >"$S/po-zeb/state/BACKLOG.md"
printf '# one: backlog\nFolders: %s, %s/film\n' "$P/gam/one" "$S/skills/film" >"$S/po-one/state/BACKLOG.md"
printf '# own\n' >"$S/po-own/BRIEF.md"; printf '# own: backlog\nFolders: %s\n' "$P/ownd" >"$S/po-own/state/BACKLOG.md"
st() { printf '# %s\n%s\n%sCHECK: true\n' "$1" "$2" "$ITEMS" >"$WORK/$1.md"; HARNESS_HOME="$S" "$BIN/brief-lint" "$WORK/$1.md"; }
out=$(st T920 "Edit $P/zeb/src/a.py."); rc=$?
[ "$rc" = 1 ] && grep -qx "FAIL $WORK/T920.md: missing status $S/po-zeb/state/BACKLOG.md" <<<"$out" \
  && ok 'status: project folder without its status path fails' || nok 'status zeb miss' "rc=$rc $out"
out=$(st T921 "Edit $P/zeb/src/a.py. Status: ~${S#"$HOME"}/po-zeb/state/BACKLOG.md"); rc=$?
[ "$rc" = 0 ] && ok 'status: named status path passes' || nok 'status zeb named' "rc=$rc $out"
out=$(st T922 "Edit $S/skills/film/x.py and $P/gam/one/y."); rc=$?
[ "$rc" = 1 ] && grep -qx "FAIL $WORK/T922.md: missing status $S/po-one/state/BACKLOG.md" <<<"$out" \
  && ok 'status: Folders: line maps a folder (also under the harness) to its project' || nok 'status folders' "rc=$rc $out"
out=$(st T923 "Edit $P/gam/one/y. Status: $S/po-one/state/BACKLOG.md"); rc=$?
[ "$rc" = 0 ] && ok 'status: Folders project named passes' || nok 'status folders named' "rc=$rc $out"
out=$(st T924 "Edit $P/gam/two/y."); rc=$?
[ "$rc" = 1 ] && grep -qx "FAIL $WORK/T924.md: missing status (no project status covers $P/gam/two: make $S/po-<p>/state/ from po-template, guide product-owner-agents)" <<<"$out" \
  && ok 'status: mapped project with no status folder fails' || nok 'status none' "rc=$rc $out"
out=$(st T925 "Edit $P/sec/b, $S/bin/c and $S/po-zeb/state/RUNS.md."); rc=$?
[ "$rc" = 0 ] && ok 'status: protected and harness folders are quiet (PO folders: brief-lint.test.sh, T2382)' || nok 'status quiet' "rc=$rc $out"
# T2078: a folder named only inside the Out of scope item is fenced off, not worked on.
out=$(st T926 $'2. **Where**: ~/x.\n4. **Out of scope, never touch**: '"$P/zeb"$',\n   '"$P/gam/two"$'.\n5. **Claim**: none.'); rc=$?
[ "$rc" = 0 ] && ok 'status: folders only in Out of scope pass' || nok 'status out of scope' "rc=$rc $out"
out=$(st T927 $'2. **Where**: '"$P/zeb/src"$'.\n4. **Out of scope**: '"$P/zeb"'.'); rc=$?
[ "$rc" = 1 ] && grep -qx "FAIL $WORK/T927.md: missing status $S/po-zeb/state/BACKLOG.md" <<<"$out" \
  && ok 'status: the same folder in Where still needs its status' || nok 'status where and out of scope' "rc=$rc $out"

[ "$bad" = 0 ] && echo "all brief-check cases pass" || echo "FAILURES"
exit "$bad"
