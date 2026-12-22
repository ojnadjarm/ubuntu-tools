#!/usr/bin/env bash
# agent-verify on a temp HOME and AGENT_WORK: a brief's CHECK verdict, a private TMPDIR per CHECK, --ticket picks its own section's CHECK in a multi-CHECK file, which without a T<nn> name needs --ticket, sbin dirs appended to a PATH that lacks them, a stub watchman on the CHECK's TMPDIR stopped while foreign and default ones stay.
set -uo pipefail
BIN="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
REAL_HOME=$HOME
WORK=$(mktemp -d); trap '[ -s "$WORK/wm.pids" ] && kill $(cut -d" " -f1 "$WORK/wm.pids") 2>/dev/null; rm -rf "$WORK"' EXIT
. "$HOME/agents/bin/tests/lib/assert.sh"

export HOME="$WORK/home" AGENT_WORK="$WORK/aw"
E="$AGENT_WORK/evidence"; mkdir -p "$HOME" "$WORK/cwd" "$E"
[ "$HOME" != "$REAL_HOME" ] && [ "${AGENT_WORK#"$WORK"}" != "$AGENT_WORK" ] && ok 'sandbox: HOME and AGENT_WORK are temp dirs' \
  || { nok sandbox 'real HOME or AGENT_WORK'; exit 1; }
printf '# T9\nCHECK: `test -e "$AGENT_WORK/flag"`\n' >"$WORK/T9-x.md"
(cd "$WORK/cwd" && "$BIN/agent-verify" "$WORK/T9-x.md" >/dev/null); is 'brief: red verdict exits 1' $? 1
is 'brief: check.json written' "$(jq -r '"\(.ticket) \(.ok) \(.rc)"' "$E/T9/check.json")" 'T9 false 1'
touch "$AGENT_WORK/flag"
export TMPDIR="$WORK/tmp"; mkdir -p "$TMPDIR"
printf '# T11\nCHECK: d=$(mktemp -d); touch "$d/x"; echo "$TMPDIR" >"$AGENT_WORK/T11.tmpdir"; sleep 30\n' >"$WORK/T11-x.md"
"$BIN/agent-verify" --timeout 2 "$WORK/T11-x.md" >/dev/null
case "$(cat "$AGENT_WORK/T11.tmpdir")" in "$TMPDIR"/agent-verify.*) ok 'tmp: the CHECK gets a private TMPDIR';; *) nok tmp "$(cat "$AGENT_WORK/T11.tmpdir")";; esac
is 'tmp: a CHECK killed by the timeout leaves 0 dirs' "$(jq -r '"\(.rc) \(.tmp_left)"' "$E/T11/check.json") $(ls -A "$TMPDIR" | wc -l)" '124 0 0'
unset TMPDIR
B="$WORK/BACKLOG.md"
printf '# wave\n## 1. T12 first\nCHECK: exit 3\n\n## 2. T13 second, after T12\n- why\nCHECK: `touch "$AGENT_WORK/T13.ran"`\n## 3. T14 no check\n' >"$B"
"$BIN/agent-verify" "$B" --ticket T13 >/dev/null; is 'section: the ticket'"'"'s own CHECK runs, not the first' "$? $(jq -r '"\(.ok) \(.section)"' "$E/T13/check.json")" '0 true ## 2. T13 second, after T12'
[ -e "$AGENT_WORK/T13.ran" ] && ok 'section: its command ran' || nok section 'T13 not run'
err=$("$BIN/agent-verify" "$B" --ticket T15 2>&1 >/dev/null); is 'section: missing section exits 2' $? 2
is 'section: missing section names the count' "$err" "agent-verify: $B has 2 CHECKs and no section for T15"
[ ! -e "$E/T15" ] && ok 'section: missing section writes no evidence' || nok section 'T15 evidence written'
err=$("$BIN/agent-verify" "$B" 2>&1 >/dev/null); is 'mis-key: several CHECKs, no T<nn> in the name, no --ticket exits 2' $? 2
is 'mis-key: names the count and the headings' "$err" "agent-verify: $B has 2 CHECKs; pass --ticket T<n> (headings: T12 T13 T14)"
[ ! -e "$E/BACKLOG" ] && ok 'mis-key: writes no evidence' || nok miskey 'evidence/BACKLOG written'
"$BIN/agent-verify" "$WORK/T9-x.md" --ticket T16 >/dev/null; is 'single CHECK: unchanged with --ticket, no section key' "$? $(jq -r '"\(.ok) \(has("section"))"' "$E/T16/check.json")" '0 true false'
mkdir -p "$WORK/sbin"; printf '#!/bin/sh\nexit 0\n' >"$WORK/sbin/t17-sbin-tool"; chmod +x "$WORK/sbin/t17-sbin-tool"
printf '# T17\nCHECK: t17-sbin-tool\n' >"$WORK/T17-x.md"
PATH=/usr/bin:/bin AGENT_VERIFY_SBIN="$WORK/sbin" "$BIN/agent-verify" "$WORK/T17-x.md" >/dev/null; is 'sbin: a CHECK finds a tool in an sbin dir missing from PATH' $? 0
printf '# T18\nCHECK: case ":$PATH:" in *:/usr/sbin:/sbin:*) exit 0;; esac; exit 1\n' >"$WORK/T18-x.md"
PATH=/usr/bin:/bin "$BIN/agent-verify" "$WORK/T18-x.md" >/dev/null; is 'sbin: /usr/sbin and /sbin appended by default' $? 0
printf '# T19\nCHECK: test "$PATH" = "/usr/sbin:/usr/bin:/bin:/usr/local/sbin:/sbin"\n' >"$WORK/T19-x.md"
PATH=/usr/sbin:/usr/bin:/bin "$BIN/agent-verify" "$WORK/T19-x.md" >/dev/null; is 'sbin: a dir already on PATH is not added twice' $? 0
ST="$WORK/stub"; mkdir -p "$ST" "$WORK/foreign"; export WM_LOG="$WORK/wm.log" WM_PIDS="$WORK/wm.pids"; : >"$WM_PIDS"
printf '#!/bin/bash\ncase " $* " in *" shutdown-server "*) echo "shutdown ${TMPDIR-}" >>"$WM_LOG"; exit 0;; esac\necho "$$ ${TMPDIR-}" >>"$WM_PIDS"; cd /; while :; do sleep 0.2; done\n' >"$ST/watchman"; chmod +x "$ST/watchman"
w='setsid watchman </dev/null >/dev/null 2>&1 &'
printf '# T20\nCHECK: %s TMPDIR=%s %s env -u TMPDIR %s for _ in $(seq 50); do [ "$(wc -l <"$WM_PIDS")" -ge 3 ] \&\& break; sleep 0.1; done\n' "$w" "$WORK/foreign" "$w" "$w" >"$WORK/T20-x.md"
PATH="$ST:$PATH" "$BIN/agent-verify" "$WORK/T20-x.md" >/dev/null; is 'watchman: the CHECK started 3 stub daemons' "$? $(wc -l <"$WM_PIDS")" '0 3'
alive() { local p; p=$(awk -v t="$1" '$2 == t {print $1}' "$WM_PIDS"); [ -n "$p" ] && [ -d "/proc/$p" ] && ! grep -q '^State:.*Z' "/proc/$p/status" 2>/dev/null; }
own=$(awk '$2 ~ /agent-verify\./ {print $2}' "$WM_PIDS")
[ -n "$own" ] && ! alive "$own" && ok 'watchman: the daemon on the private TMPDIR is stopped' || nok watchman "own $own still running"
grep -qxF "shutdown $own" "$WM_LOG" 2>/dev/null && ok 'watchman: shutdown-server asked on the private TMPDIR' || nok shutdown "$(cat "$WM_LOG" 2>&1)"
alive "$WORK/foreign" && ok 'watchman: a foreign TMPDIR daemon is kept' || nok foreign 'stopped'
alive '' && ok 'watchman: the default daemon is kept' || nok default 'stopped'
# T1591: changed existing tests are listed under NEEDS REVIEW and and recorded in check.json; the verdict is the CHECK's.
TR="$WORK/tcrepo"; mkdir -p "$TR/tests"; tg() { git -C "$TR" -c user.name=t -c user.email=t@t "$@"; }
printf '<?php\n$this->assertEquals(3, f());\n' >"$TR/tests/f_test.php"; tg init -q; tg add -A; tg commit -qm base
sed -i 's/assertEquals(3, f())/assertNotNull(f())/' "$TR/tests/f_test.php"; tg commit -qam 'T21: relax f'
printf '# T21\nCHECK: true\n' >"$WORK/T21-x.md"
out=$(cd "$TR" && "$BIN/agent-verify" "$WORK/T21-x.md"); rc=$?
is 'test changes: a changed test does not turn a green CHECK red' $rc 0
grep -q '^NEEDS REVIEW: test changes' <<<"$out" && grep -q 'weakened: \$this->assertEquals(3, f());' <<<"$out" \
  && ok 'test changes: NEEDS REVIEW list with the weakened assertion' || nok 'needs review' "$out"
is 'test changes: the list is in check.json' "$(jq -r '"\(.test_changes | test("weakened")) \(.ok)"' "$E/T21/check.json")" 'true true'
printf '# T22\nCHECK: true\n' >"$WORK/T22-x.md"
(cd "$TR" && "$BIN/agent-verify" "$WORK/T22-x.md" >/dev/null); is 'test changes: another ticket with no commits stays green' $? 0
is 'test changes: no key when none changed' "$(jq -r '.test_changes // "none"' "$E/T22/check.json")" none
"$BIN/agent-verify" >/dev/null 2>&1; is 'no brief exits 2' $? 2
exit $bad
