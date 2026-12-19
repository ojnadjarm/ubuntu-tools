#!/usr/bin/env bash
# pc-tmp on a fixture PC_TMP_ROOT with a fake history.md, claims board, ledger, one held fd and one held cwd: only the 4 eligible paths go; --if-over gates on a stub df; a chmod 000 dir fails loud; stub watchman daemons: gone or idle > 1 h TMPDIR under the root TERMed, fresh, default, outside and unset kept.
set -uo pipefail
BIN="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
R=$(mktemp -d); HOLDER=; CWDER=
trap '[ -s "$R/wm.pids" ] && kill $(cut -d" " -f1 "$R/wm.pids") 2>/dev/null; [ -n "$HOLDER" ] && kill "$HOLDER" 2>/dev/null; [ -n "$CWDER" ] && kill "$CWDER" 2>/dev/null; chmod -R u+rwx "$R" 2>/dev/null; rm -rf "$R"' EXIT
. "$HOME/agents/bin/tests/lib/assert.sh"

case $R in /tmp/*) ok 'sandbox: fixture root under /tmp';; *) nok sandbox "$R"; exit 1;; esac
export PC_TMP_ROOT="$R/root" PC_TMP_HISTORY="$R/history.md" PC_TMP_CLAIMS="$R/claims.md" PC_LEDGER="$R/changes.jsonl" PROTECTED_PROJECTS=acme
S="$R/root/claude-$(id -u)/-home-x/sess/scratchpad"; V="$R/root/claude-$(id -u)/-home-x-moodle-envs-acme/sess/scratchpad"
for d in tmp.old tmp.new tmp.held remotion-webpack-bundle-a; do mkdir -p "$R/root/$d"; echo x >"$R/root/$d/f"; done
for d in T100 T101 T102 T103 T104-x mov young cwd.held char3d-x Char3D-y ACME-z t714int; do mkdir -p "$S/$d/sub"; echo x >"$S/$d/sub/f"; done
mkdir -p "$V/T100" "$V/mov"; echo x >"$V/T100/f"; echo x >"$V/mov/f"; echo x >"$R/root/cc1.ltrans0.o"
printf -- '- 2026-10-01 T100: done\n- 2026-10-01 T102 (w1): done\n- 2026-10-01 T103: done\n- 2026-10-01 T104: done\n- 2026-10-01 T999: see T101\n' >"$PC_TMP_HISTORY"
printf -- '- T102 · /x · 2026-10-01 10:00\n' >"$PC_TMP_CLAIMS"

age() { find "$1" -exec touch -h -d "-$2 hours" {} +; }
age "$R/root" 30
age "$R/root/tmp.new" 2; age "$R/root/cc1.ltrans0.o" 2; age "$S/T103" 2; age "$S/young" 2
touch "$S/T104-x/sub/f"
sleep 600 9<"$R/root/tmp.held/f" & HOLDER=$!
(cd "$S/cwd.held/sub" && exec sleep 600) & CWDER=$!
for _ in 1 2 3 4 5 6 7 8 9 10; do [ -e "/proc/$HOLDER/fd/9" ] && [ "$(readlink "/proc/$CWDER/cwd")" = "$S/cwd.held/sub" ] && break; sleep 0.1; done

dry=$("$BIN/pc-tmp")
is 'header' "$(head -1 <<<"$dry" | tr -s ' ')" 'KIND PATH MB AGE REASON'
is 'dry run lists the 4 eligible' "$(awk 'NR > 1 && $1 != "would:" && $1 != "kept" {print $1, $2}' <<<"$dry" | sed "s#$R/root/##" | sort | tr '\n' ';')" \
  "build remotion-webpack-bundle-a;scratch claude-$(id -u)/-home-x/sess/scratchpad/T100;scratch-idle claude-$(id -u)/-home-x/sess/scratchpad/mov;test-dir tmp.old;"
is 'held fd and cwd counted as kept' "$(grep -c '^kept (o[p]en fd/cwd): 2$' <<<"$dry")" 1
is 'dry run deletes nothing' "$(find "$R/root" -name f | wc -l)" 18
[ ! -e "$PC_LEDGER" ] && ok 'dry run writes no ledger' || nok 'dry run ledger' 'written'

mkdir -p "$R/stub"; printf '#!/bin/sh\nprintf "Used\\n%%s\\n" "$STUB_USED"\n' >"$R/stub/df"; chmod +x "$R/stub/df"
under=$(PATH="$R/stub:$PATH" STUB_USED=1073741824 "$BIN/pc-tmp" --apply --if-over 2G); rc=$?
is 'under the limit: nothing line, exit 0' "$rc|$under" '0|nothing: /tmp 1.0 GB < 2.0 GB'
is 'under the limit deletes nothing' "$(find "$R/root" -name f | wc -l)" 18
[ ! -e "$PC_LEDGER" ] && ok 'under the limit writes no ledger' || nok 'under ledger' 'written'
over=$(PATH="$R/stub:$PATH" STUB_USED=3221225472 "$BIN/pc-tmp" --if-over 2G)
is 'over the limit: the sweep lists the 4 eligible' "$(awk 'NR > 1 && $1 != "would:" && $1 != "kept" {n++} END {print n}' <<<"$over")|$(tail -1 <<<"$over" | cut -d' ' -f1)" '4|would:'
PATH="$R/stub:$PATH" STUB_USED=1 "$BIN/pc-tmp" --if-over 2X >/dev/null 2>&1; is 'bad size exits 2' "$?" 2

out=$("$BIN/pc-tmp" --apply)
is 'last line is the rollback note' "$(tail -1 <<<"$out")" 'rollback: none, scratch only'
left=$(cd "$R/root" && find . -name f -o -name '*.o' | LC_ALL=C sort | tr '\n' ' ')
is 'only the 4 eligible removed' "$left" \
  "./cc1.ltrans0.o ./claude-$(id -u)/-home-x-moodle-envs-acme/sess/scratchpad/T100/f ./claude-$(id -u)/-home-x-moodle-envs-acme/sess/scratchpad/mov/f ./claude-$(id -u)/-home-x/sess/scratchpad/ACME-z/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/Char3D-y/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/T101/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/T102/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/T103/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/T104-x/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/char3d-x/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/cwd.held/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/t714int/sub/f ./claude-$(id -u)/-home-x/sess/scratchpad/young/sub/f ./tmp.held/f ./tmp.new/f "
is 'one ledger entry' "$(jq -r '.rollback + "|" + .before' "$PC_LEDGER")" 'none, scratch only|4 paths, 4 MB'
is 'ledger after counts deleted and failed' "$(jq -r '"\(.after)|\(.verified)"' "$PC_LEDGER")" 'deleted 4, failed 0|true'

W="$R/root"; mkdir -p "$R/stubw" "$W/tmp.wgone" "$W/tmp.widle" "$W/tmp.wfresh"; age "$W/tmp.widle" 2; export WM_PIDS="$R/wm.pids"; : >"$WM_PIDS"
printf '#!/bin/bash\necho "$$ ${TMPDIR-}" >>"$WM_PIDS"; cd /; while :; do sleep 0.2; done\n' >"$R/stubw/watchman"; chmod +x "$R/stubw/watchman"
for t in "$W/tmp.wgone" "$W/tmp.widle" "$W/tmp.wfresh" "$W" "$R/outside"; do TMPDIR=$t setsid "$R/stubw/watchman" </dev/null >/dev/null 2>&1 & done
env -u TMPDIR setsid "$R/stubw/watchman" </dev/null >/dev/null 2>&1 &
for _ in $(seq 50); do [ "$(wc -l <"$WM_PIDS")" -ge 6 ] && break; sleep 0.1; done; rm -rf "$W/tmp.wgone"
pid() { awk -v t="$1" '$2 == t {print $1}' "$WM_PIDS"; }
alive() { local p; p=$(pid "$1"); [ -n "$p" ] && [ -d "/proc/$p" ] && ! grep -q '^State:.*Z' "/proc/$p/status" 2>/dev/null; }
dry=$("$BIN/pc-tmp")
is 'daemon: dry run lists the gone and idle TMPDIR watchman' "$(awk '$1 == "daemon" {print $2, $4}' <<<"$dry" | sed "s#$W/##" | sort | tr '\n' ';')" 'tmp.wgone gone;tmp.widle 2h;'
grep -q "watchman $(pid "$W/tmp.widle"), TMPDIR idle 2h > 1h" <<<"$dry" && ok 'daemon: reason names the pid' || nok reason "$dry"
alive "$W/tmp.widle" && ok 'daemon: dry run kills nothing' || nok 'dry kill' 'idle stub gone'
n=$(wc -l <"$PC_LEDGER"); out=$("$BIN/pc-tmp" --apply); rc=$?
is 'daemon: apply exits 0 and counts both' "$rc $(grep -o 'deleted [0-9]*, failed [0-9]*' <<<"$out")" '0 deleted 2, failed 0'
! alive "$W/tmp.wgone" && ! alive "$W/tmp.widle" && ok 'daemon: gone and idle TMPDIR watchman stopped' || nok stop 'still running'
k=; for t in "$W/tmp.wfresh" "$W" "$R/outside" ''; do alive "$t" && k+=1; done
is 'daemon: fresh, default, outside-root and unset TMPDIR kept' "$k" 1111
is 'daemon: one more ledger entry' "$(( $(wc -l <"$PC_LEDGER") - n ))" 1

for d in orbit-test-a run-tests.b night-probe-c t999-d tmpabc orbit-test-young keep-me; do mkdir -p "$R/root/$d"; echo x >"$R/root/$d/f"; done
echo x >"$R/root/t714-f.log"
for d in orbit-test-a run-tests.b night-probe-c t999-d tmpabc keep-me t714-f.log; do age "$R/root/$d" 30; done; age "$R/root/orbit-test-young" 2
dry=$("$BIN/pc-tmp")
is 'test-dir: dry run lists the 5 leaked test dirs' "$(awk '$1 == "test-dir" {print $2}' <<<"$dry" | sed "s#$R/root/##" | sort | tr '\n' ';')" \
  'night-probe-c;orbit-test-a;run-tests.b;t999-d;tmpabc;'
out=$("$BIN/pc-tmp" --apply); rc=$?
is 'test-dir: apply removes the 5' "$rc $(grep -o 'deleted [0-9]*, failed [0-9]*' <<<"$out")" '0 deleted 5, failed 0'
k=; for d in orbit-test-young keep-me t714-f.log; do [ -e "$R/root/$d" ] && k+=1; done
is 'test-dir: young, unmatched and plain-file entries kept' "$k" 111

dry=$("$BIN/pc-tmp"); kept=$(sed -n 's/^kept (o[p]en fd\/cwd): //p' <<<"$dry")
is 'job: a fixture root without PC_TMP_JOBS reads no job store' "$(grep -c '^job' <<<"$dry")" 0
J="$R/jobs"; now=$(date +%s)
job() { mkdir -p "$J/$1"; printf '{"id":"%s","status":"%s"%s}\n' "$1" "$2" "${3:+,\"ended\":$3}" >"$J/$1/job.json"; }
job old done $((now - 50 * 3600)).5; job new done $((now - 2 * 3600)); job run running; job sup superseded $((now - 50 * 3600)); job lck failed $((now - 50 * 3600))
mkdir -p "$J/old/app/target/debug" "$J/old/src/target" "$J/old/web/node_modules/x" "$J/old/.venv" "$J/old/frames" "$J/old/few" "$J/new/node_modules" "$J/run/node_modules" "$J/sup/shots" "$J/lck/node_modules"
: >"$J/old/app/target/CACHEDIR.TAG"; : >"$J/old/.venv/pyvenv.cfg"; echo x >"$J/old/src/target/main.rs"; echo x >"$J/old/frames/final.mp4"; echo x >"$J/old/out.mp4"
for i in $(seq 50); do echo x >"$J/old/frames/$i.png"; echo x >"$J/sup/shots/$i.JPG"; echo x >"$J/old/$i.png"; done
for i in 1 2 3; do echo x >"$J/old/few/$i.png"; done; : >"$J/lck/lock"
sleep 600 8<"$J/lck/lock" & LCK=$!
for _ in 1 2 3 4 5 6 7 8 9 10; do [ -e "/proc/$LCK/fd/8" ] && break; sleep 0.1; done
export PC_TMP_JOBS="$J"
dry=$("$BIN/pc-tmp")
is 'job: dry run lists the old jobs'"'"' caches and frame dirs' "$(awk '$1 ~ /^job/ {print $1, $2}' <<<"$dry" | sed "s#$J/##" | LC_ALL=C sort | tr '\n' ';')" \
  'job old/.venv;job old/app/target;job old/web/node_modules;job-frames old/frames;job-frames sup/shots;'
is 'job: a job with a held lock is kept' "$(sed -n 's/^kept (o[p]en fd\/cwd): //p' <<<"$dry")" "$((${kept:-0} + 1))"
out=$("$BIN/pc-tmp" --apply); rc=$?; kill "$LCK" 2>/dev/null
is 'job: apply removes the 5' "$rc $(grep -o 'deleted [0-9]*, failed [0-9]*' <<<"$out")" '0 deleted 5, failed 0'
is 'job: frames gone, the rest of the job kept' "$(cd "$J" && find . -type f ! -name job.json ! -name '[0-9]*.png' | LC_ALL=C sort | tr '\n' ' ')" \
  './lck/lock ./old/frames/final.mp4 ./old/out.mp4 ./old/src/target/main.rs '
is 'job: few frames and the job root keep theirs' "$(find "$J/old/few" "$J/old" -maxdepth 1 -name '*.png' | wc -l)" 53
k=; for d in new/node_modules run/node_modules lck/node_modules; do [ -d "$J/$d" ] && k+=1; done
is 'job: young, running and locked jobs untouched' "$k" 111
unset PC_TMP_JOBS

# T2238: a test suite's mkdtemp without cleanup leaves a family of <prefix><6 random chars> entries.
for i in $(seq -w 1 22); do mkdir -p "$R/root/wt-x-aB3d$i/s"; echo x >"$R/root/wt-x-aB3d$i/s/f"; done
for i in $(seq -w 1 19); do mkdir -p "$R/root/few-aB3d$i"; done
for i in $(seq -w 1 25); do echo x >"$R/root/frame0000$i"; done
for p in "$R"/root/wt-x-* "$R"/root/few-* "$R"/root/frame*; do age "$p" 3; done
touch "$R/root/wt-x-aB3d22/s/f"
python3 -I -c 'import socket, sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])' "$R/root/wt-x-aB3d20/s/sock"; touch -h -d "-3 hours" "$R/root/wt-x-aB3d20/s/sock"
(cd "$R/root/wt-x-aB3d21/s" && exec sleep 600) & LKH=$!
python3 -I -c 'import time; time.sleep(600)' --user-data-dir="$R/root/wt-x-aB3d19" >/dev/null 2>&1 & LKC=$!
for _ in 1 2 3 4 5 6 7 8 9 10; do [ "$(readlink "/proc/$LKH/cwd")" = "$R/root/wt-x-aB3d21/s" ] && grep -qF wt-x-aB3d19 "/proc/$LKC/cmdline" && break; sleep 0.1; done
dry=$("$BIN/pc-tmp")
is 'leak: one row for the family of 18 idle members' "$(awk '$1 == "leak" {print $2, $4}' <<<"$dry" | sed "s#$R/root/##" | tr '\n' ';')" 'wt-x-XXXXXX 3h;'
grep -q '18 entries wt-x-XXXXXX idle > 2h, kept: 3 open, 1 young' <<<"$dry" && ok 'leak: reason counts entries, held and young' || nok 'leak reason' "$dry"
out=$("$BIN/pc-tmp" --apply); rc=$?
is 'leak: apply exits 0 and counts the family as one path' "$rc $(grep -o 'deleted [0-9]*, failed [0-9]*' <<<"$out")" '0 deleted 1, failed 0'
is 'leak: the held, named, socket and young members stay' "$(cd "$R/root" && ls -d wt-x-* | tr '\n' ' ')" 'wt-x-aB3d19 wt-x-aB3d20 wt-x-aB3d21 wt-x-aB3d22 '
is 'leak: a family of 19 and a non-random suffix stay' "$(ls -d "$R"/root/few-* "$R"/root/frame* | wc -l)" 44
kill "$LKH" "$LKC" 2>/dev/null

# T2453: a finished ticket's top-level folder (t<n>, T<n>…; done line with or without a clock time) and a game-ci Wine prefix idle > 24 h.
printf -- '- 2026-10-01 T500: done\n- 2026-10-01 T501: done\n- 2026-10-01 T503: done\n- 2026-10-01 T504: done\n- 2026-10-01 T505: done\n- 2026-10-01 T506: done\n- 2026-10-01 17:15 T507 x: done\n' >>"$PC_TMP_HISTORY"
printf -- '- T503 · /x · 2026-10-01 10:00\n' >>"$PC_TMP_CLAIMS"
for d in t500 T501-w t502 T503 t504 T506-acme t507 game-ci-wine.Ab12 game-ci-wine.Cd34; do mkdir -p "$R/root/$d/s"; echo x >"$R/root/$d/s/f"; done
echo x >"$R/root/T505.png"
for d in t500 T501-w t502 T503 T506-acme t507 game-ci-wine.Ab12 T505.png; do age "$R/root/$d" 30; done; age "$R/root/t504" 2; age "$R/root/game-ci-wine.Cd34" 2
dry=$("$BIN/pc-tmp")
is 'ticket: dry run lists the done, unclaimed, idle ticket folders and the old Wine prefix' \
  "$(awk '$1 == "ticket" || $1 == "test-dir" {print $1, $2}' <<<"$dry" | sed "s#$R/root/##" | LC_ALL=C sort | tr '\n' ';')" \
  'test-dir game-ci-wine.Ab12;ticket T501-w;ticket t500;ticket t507;'
grep -q 'T501 done, no claim, idle 30h > 24h' <<<"$dry" && ok 'ticket: reason names the ticket' || nok 'ticket reason' "$dry"
out=$("$BIN/pc-tmp" --apply); rc=$?
is 'ticket: apply removes the 4' "$rc $(grep -o 'deleted [0-9]*, failed [0-9]*' <<<"$out")" '0 deleted 4, failed 0'
is 'ticket: not done, claimed, young, protected, plain-file and young prefix stay' \
  "$(cd "$R/root" && ls -d t50* T50* game-ci-wine.* | LC_ALL=C sort | tr '\n' ' ')" 'T503 T505.png T506-acme game-ci-wine.Cd34 t502 t504 '

# --if-inodes-over gates on df's IUse%, alone or with --if-over (either limit passed runs the sweep).
mkdir -p "$R/stubi"; printf '#!/bin/sh\ncase "$*" in *ipcent*) printf "IUse%%%%\\n %%s%%%%\\n" "$STUB_IPCT";; *) printf "Used\\n%%s\\n" "$STUB_USED";; esac\n' >"$R/stubi/df"; chmod +x "$R/stubi/df"
n=$(wc -l <"$PC_LEDGER")
under=$(PATH="$R/stubi:$PATH" STUB_IPCT=10 "$BIN/pc-tmp" --apply --if-inodes-over 30); rc=$?
is 'inodes under the limit: nothing line, exit 0' "$rc|$under" '0|nothing: /tmp inodes 10% < 30%'
under=$(PATH="$R/stubi:$PATH" STUB_IPCT=10 STUB_USED=1073741824 "$BIN/pc-tmp" --apply --if-over 2G --if-inodes-over 30)
is 'both under: one nothing line' "$under" 'nothing: /tmp 1.0 GB < 2.0 GB, inodes 10% < 30%'
is 'under the limits writes no ledger' "$(wc -l <"$PC_LEDGER")" "$n"
over=$(PATH="$R/stubi:$PATH" STUB_IPCT=40 STUB_USED=1073741824 "$BIN/pc-tmp" --if-over 2G --if-inodes-over 30)
is 'inodes over, size under: the sweep runs' "$(tail -1 <<<"$over" | cut -d' ' -f1)" 'would:'
PATH="$R/stubi:$PATH" STUB_IPCT=1 "$BIN/pc-tmp" --if-inodes-over x >/dev/null 2>&1; is 'bad percent exits 2' "$?" 2

L="$R/root/tmp.locked"; mkdir -p "$L/d" "$R/root/tmp.free"; echo x >"$L/d/f"; echo x >"$R/root/tmp.free/f"
age "$L" 30; age "$R/root/tmp.free" 30; chmod 000 "$L/d"
if [ -r "$L/d" ]; then ok 'skip: chmod 000 is readable (root), rm failure not testable'; else
  out=$("$BIN/pc-tmp" --apply 2>"$R/err"); rc=$?
  is 'an rm -rf that leaves a path exits 1' "$rc" 1
  is 'stdout counts deleted and failed' "$(grep -o 'deleted [0-9]*, failed [0-9]*' <<<"$out")" 'deleted 1, failed 1'
  is 'ledger after names the failure, verified false' "$(tail -1 "$PC_LEDGER" | jq -r '"\(.after)|\(.verified)"')" "deleted 1, failed 1: $L|false"
  is 'stderr names the failed path' "$(cat "$R/err")" "pc tmp: still present after rm -rf: $L"
fi

# F10: the watchman scan reads each /proc/<pid>/comm without a fork, so execve calls stay flat as pids grow.
execs() { local n=$1 i P="$R/proc$1"; for i in $(seq "$n"); do mkdir -p "$P/$i"; echo bash >"$P/$i/comm"; done
  PC_PROC="$P" PC_TMP_ROOT="$R/proot" strace -f -qq -e trace=execve -o "$R/ex$n" "$BIN/pc-tmp" >/dev/null 2>&1; grep -c 'execve(' "$R/ex$n"; }
mkdir -p "$R/proot"; few=$(execs 20); many=$(execs 500)
is 'proc scan: execve count flat from 20 to 500 pids' "$many" "$few"

PC_TMP_ROOT=/usr "$BIN/pc-tmp" >/dev/null 2>&1; is 'root outside /tmp refused' "$?" 2
exit $bad
