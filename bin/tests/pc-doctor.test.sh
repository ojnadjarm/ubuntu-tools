#!/usr/bin/env bash
# live-sudo: the PC_DOCTOR_LIVE rows read the real machine
# PT15: `pc doctor` is night-safe (no window, no pixel, no probe left running) and its rows are
# machine-readable. Nothing here mutates the machine.
# Every row is judged on fixtures; PC_DOCTOR_LIVE=1 adds the live window, screenshot and
# sink checks, which read the real desktop (T444).
set -uo pipefail
BIN="$HOME/agents/bin"; PC="$BIN/pc"
. "$HOME/agents/bin/tests/lib/assert.sh"
yes() { [ -n "$2" ] && [ "$2" != false ] && ok "$1" || nok "$1" "$2"; }

# Rows that are known-open findings, not regressions of this ticket. Anything appearing here is
# a real break. PT13's `systemctl restart -- dark-eye` entry (recorded at system scope for a user
# unit, so it verified false) is now `pc undo ack`ed and no longer needs an exception here.
KNOWN=''
LIVE=${PC_DOCTOR_LIVE:-0}
"$BIN/pc-doctor" nosuchverb >/dev/null 2>&1; is 'a stray argument exits 2, no check runs' "$?" 2
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
SHOTS="$HOME/Pictures/Screenshots"

# --- fixture: every doctor run below is a copied doctor on a fixture BIN, HOME, runtime dir and
# /proc, with stub system tools on PATH, so the real machine's health never decides a row.
FB="$WORK/bin"; DS="$WORK/stubs"; FR="$WORK/run"
mkdir -p "$FB" "$DS" "$WORK/home" "$FR/pc-status" "$WORK/state" "$WORK/proc-none"
cp /proc/stat "$WORK/proc-none/stat"; : >"$FR/bus"; : >"$FR/wayland-0"; : >"$FR/ydotool"
# Copied as `doctor`, not pc-doctor, so the usage row sweeps only the fixture's pc-slow.
cp "$BIN/pc-doctor" "$FB/doctor"; cp "$BIN/pclib.sh" "$BIN/env.sh" "$FB/"
printf '#!/bin/sh\nexit "${FAKE_USAGE:-0}"\n' >"$FB/pc-slow"
cat >"$FB/pc" <<'EOF2'
#!/usr/bin/env bash
case "$1 ${2:-}" in
  'mode status') echo agent;;
  'status --check') echo 'PASS fixture';;
  'mutter extensions') echo '[{"uuid":"window-calls@fixture","state":"ACTIVE"}]';;
  'trace wakeups') echo '[{"pid":1}]';;
  *) echo '{}';;
esac
EOF2
printf '#!/bin/sh\necho "0 claims"\n' >"$FB/claims"
cat >"$DS/systemctl" <<'EOF2'
#!/usr/bin/env bash
case " $* " in *' start '*|*' stop '*|*' restart '*|*' reset-failed '*|*' enable '*|*' disable '*) echo "stub refuses: $*" >>"$FAKE_STATE/refused"; exit 99;; esac
case " $* " in *' is-active '*) echo active;; *' list-timers '*) echo '[]';; esac
EOF2
cat >"$DS/sudo" <<'EOF2'
#!/usr/bin/env bash
[ "$1" = -n ] && shift
echo "$*" >>"$FAKE_STATE/sudo-calls"
case "$1" in true) exit 0;; ls) exec "$@";; *) echo "stub refuses: sudo $*" >>"$FAKE_STATE/refused"; exit 99;; esac
EOF2
cat >"$DS/busctl" <<'EOF2'
#!/usr/bin/env bash
case " $* " in *' Ping'*) ;; *' GetAddress'*) echo 's "unix:path=/fixture/a11y"';; *' Powered'*) echo 'b true';; *) exit 1;; esac
EOF2
printf '#!/bin/sh\nexit 1\n' >"$DS/pgrep"
printf '#!/bin/sh\nexit 0\n' >"$DS/pactl"
printf '#!/bin/sh\nexit 0\n' >"$DS/journalctl"
printf '#!/bin/sh\nexit 0\n' >"$DS/bpftrace"
printf '#!/bin/sh\nexit 0\n' >"$DS/perf"
printf '#!/bin/sh\necho "[{\\"id\\":0}]"\n' >"$DS/pw-dump"
printf '#!/bin/sh\necho "{\\"BackendState\\":\\"Running\\"}"\n' >"$DS/tailscale"
printf '#!/bin/sh\ncase "$1" in info) echo 27.0;; esac\n' >"$DS/docker"
printf '#!/bin/sh\n[ "$*" = "-c import bcc" ] && exit 0\nexec %s "$@"\n' "$(command -v python3)" >"$DS/python3"
# The T2397 rows: one wifi interface with power save off, a flat pointer.
printf '#!/bin/sh\ncase "$*" in dev) printf "\\tInterface wlfix0\\n";; *power_save) echo "Power save: off";; esac\n' >"$DS/iw"
printf '#!/bin/sh\necho "'"'"'flat'"'"'"\n' >"$DS/gsettings"
chmod +x "$FB"/* "$DS"/*
# fdoc <doctor args…> — the fixture doctor; LEDGER= and FPROC= override the ledger and /proc.
fdoc() {
  HOME="$WORK/home" XDG_RUNTIME_DIR="$FR" WAYLAND_DISPLAY=wayland-0 YDOTOOL_SOCKET="$FR/ydotool" HARNESS_CONFIG=/dev/null \
    PC_LEDGER="${LEDGER:-$WORK/none.jsonl}" PC_PROC="${FPROC:-$WORK/proc-none}" PC_ALERT_SPOOL="$WORK/spool-none" \
    PC_ALERT_LOG="$WORK/alert-none.log" FAKE_STATE="$WORK/state" PATH="$DS:$PATH" "$FB/doctor" "$@"
}
# A doctor run costs ~0.5 CPU s, so each run below sets several independent knobs (/proc, ledger) and every assert reads only the row its own knob drives.
# drun <name> [doctor args…] — a serial (PC_DOCTOR_JOBS=1, less CPU) --quick --json run into $WORK/<name>.json.
drun() { local n=$1; shift; PC_DOCTOR_JOBS=1 fdoc --quick --json "$@" >"$WORK/$n.json" 2>/dev/null; }
# row <name|file> <row> — `<status>\t<detail>` of one row; st/dt split it without another jq.
row() { local f=$1; [[ $f == /* ]] || f=$WORK/$1.json; jq -r --arg n "$2" '.[]|select(.name==$n)|"\(.status)\t\(.detail)"' "$f"; }
st() { printf '%s' "${1%%$'\t'*}"; }
dt() { printf '%s' "${1#*$'\t'}"; }

# --- before (live only) -------------------------------------------------------
if [ "$LIVE" = 1 ]; then
  before_win=$("$PC" win list 2>/dev/null | md5sum)
  before_shots=$(ls "$SHOTS" 2>/dev/null | wc -l)
  before_null=$(pactl list modules short 2>/dev/null | grep -c module-null-sink)
fi

# --- 1. --quick --json is a valid report ------------------------------------
fdoc --quick --json >"$WORK/q.json" 2>"$WORK/q.err"; rc=$?
is 'stub selftest: the fixture doctor asked no stub to mutate' "$(cat "$WORK/state/refused" 2>/dev/null | wc -l)" 0
is 'stub selftest: sudo stub refuses anything but true/ls' "$(FAKE_STATE="$WORK/state" "$DS/sudo" -n reboot; echo $?)" 99
rm -f "$WORK/state/"*
yes '--quick --json parses' "$(jq -e 'type=="array" and length>5' "$WORK/q.json" 2>/dev/null)"
yes '--quick --json rows have status/name/detail/ms' \
  "$(jq -e 'all(.[]; (.status|test("^(OK|WARN|FAIL|SKIP)$")) and (.name|length>0) and (.ms|type=="number"))' "$WORK/q.json" 2>/dev/null)"
is '--quick exits 0 or 1, never a crash' "$([ $rc -le 1 ] && echo yes)" yes
is '--quick writes nothing to stderr' "$(wc -c <"$WORK/q.err")" 0

fails=$(jq -r '.[]|select(.status=="FAIL").name' "$WORK/q.json" 2>/dev/null | tr '\n' ' ')
unexpected=""
for f in $fails; do case " $KNOWN " in *" $f "*) ;; *) unexpected="$unexpected $f";; esac; done
[ -z "$unexpected" ] && ok "no FAIL row outside the known-open list (${fails:-none})" \
  || nok 'unexpected FAIL rows' "$unexpected"

# --- 2. the full run covers the subcommands ----------------------------------
fdoc --json >"$WORK/full.json" 2>/dev/null
yes 'the full run sweeps the read-only subcommands' \
  "$(jq -e '[.[]|select(.name|startswith("sub:"))]|length>10' "$WORK/full.json" 2>/dev/null)"
yes 'the full run audits the ledger and the residue' \
  "$(jq -e '[.[].name]|(index("ledger")!=null) and (index("residue")!=null)' "$WORK/full.json" 2>/dev/null)"
yes 'doctor never sweeps a mutating verb' \
  "$(jq -e '[.[].name]|all(test("apply|shot|find|click|type|key|open|notify|selftest|speak")|not)' "$WORK/full.json" 2>/dev/null)"

# --- 3. it opened no window, took no screenshot, left no probe --------------
if [ "$LIVE" = 1 ]; then
  is 'the window list is unchanged' "$("$PC" win list 2>/dev/null | md5sum)" "$before_win"
  is 'no new file in Pictures/Screenshots' "$(ls "$SHOTS" 2>/dev/null | wc -l)" "$before_shots"
  is 'no null sink was loaded' "$(pactl list modules short 2>/dev/null | grep -c module-null-sink)" "$before_null"
fi
left=""
for p in bpftrace busctl perf evtest; do
  for pid in $(pgrep -x "$p"); do   # only processes started under this test's fixture HOME
    grep -qzx "HOME=$WORK/home" "/proc/$pid/environ" 2>/dev/null && left="$left $p"
  done
done
is 'no probe process survived doctor' "$left" ''

# --- fixtures for sections 5-7: ledgers and fake /proc trees -----------------
# Ledgers (5, 5b).
FLED="$WORK/ledger-acked.jsonl"
cat >"$FLED" <<'EOF'
{"ts":"2026-01-01T00:00:00+0000","id":"fakeacked1","session":"s1","cmd":"foo","target":"t","before":"a","after":"b","rollback":"r","read":""}
{"id":"fakeacked1","verified":false,"observed":"a"}
{"ts":"2026-01-02T00:00:00+0000","id":"fakeacked1","ack":true,"why":"known non-issue","session":"s1"}
EOF
FLED2="$WORK/ledger-mixed.jsonl"
cat >"$FLED2" <<'EOF'
{"ts":"2026-01-01T00:00:00+0000","id":"fakeacked1","session":"s1","cmd":"foo","target":"t","before":"a","after":"b","rollback":"r","read":""}
{"id":"fakeacked1","verified":false,"observed":"a"}
{"ts":"2026-01-02T00:00:00+0000","id":"fakeacked1","ack":true,"why":"known non-issue","session":"s1"}
{"ts":"2026-01-01T00:00:00+0000","id":"fakeunackd1","session":"s1","cmd":"bar","target":"t2","before":"x","after":"y","rollback":"r2","read":""}
{"id":"fakeunackd1","verified":false,"observed":"x"}
EOF
FLED3="$WORK/ledger-late.jsonl"
cat >"$FLED3" <<'EOF'
{"ts":"2026-01-01T00:00:00+0000","id":"fakelate1","session":"s1","cmd":"foo","target":"t","before":"a","after":"b","rollback":"r","read":"echo b"}
{"id":"fakelate1","verified":false,"observed":"a"}
EOF
FLED4="$WORK/ledger-stale.jsonl"
cat >"$FLED4" <<'EOF'
{"ts":"2026-01-01T00:00:00+0000","id":"fakestill1","session":"s1","cmd":"foo","target":"t","before":"a","after":"b","rollback":"r","read":"echo a"}
{"id":"fakestill1","verified":false,"observed":"a"}
{"ts":"2026-01-01T00:00:00+0000","id":"fakenoread1","session":"s1","cmd":"bar","target":"t2","before":"x","after":"y","rollback":"r2","read":""}
{"id":"fakenoread1","verified":false,"observed":"x"}
EOF
FLED5="$WORK/ledger-reverted.jsonl"   # T1093: an unverified row whose rollback ran and verified back to `before`
cat >"$FLED5" <<'EOF'
{"ts":"2026-01-01T00:00:00+0000","id":"fakerev1","session":"s1","cmd":"foo","target":"t","before":"a","after":"b","rollback":"undo-t","redo":"foo","read":""}
{"id":"fakerev1","verified":false,"observed":"c"}
{"ts":"2026-01-01T00:01:00+0000","id":"fakerev2","session":"s1","cmd":"bash -c undo-t","target":"t","before":"b","after":"a","rollback":"foo","redo":"undo-t","read":""}
{"id":"fakerev2","verified":true,"observed":"a"}
EOF
FLED6="$WORK/ledger-open.jsonl"   # T1093: no rollback, an unverified rollback, a plain open row, a verified match that came first: 5 open
cat >"$FLED6" <<'EOF'
{"ts":"2026-01-01T00:00:00+0000","id":"fakenoroll1","session":"s1","cmd":"foo","target":"t","before":"a","after":"b","rollback":"","redo":"foo","read":""}
{"id":"fakenoroll1","verified":false,"observed":"c"}
{"ts":"2026-01-01T00:01:00+0000","id":"fakenoroll2","session":"s1","cmd":"bash -c ","target":"t","before":"b","after":"a","rollback":"foo","redo":"","read":""}
{"id":"fakenoroll2","verified":true,"observed":"a"}
{"ts":"2026-01-01T00:00:00+0000","id":"fakerev3","session":"s1","cmd":"bar","target":"u","before":"x","after":"y","rollback":"undo-u","redo":"bar","read":""}
{"id":"fakerev3","verified":false,"observed":"z"}
{"ts":"2026-01-01T00:01:00+0000","id":"fakerev4","session":"s1","cmd":"bash -c undo-u","target":"u","before":"y","after":"x","rollback":"bar","redo":"undo-u","read":""}
{"id":"fakerev4","verified":false,"observed":"z"}
{"ts":"2026-01-01T00:02:00+0000","id":"fakeopen1","session":"s1","cmd":"baz","target":"v","before":"p","after":"q","rollback":"r","read":""}
{"id":"fakeopen1","verified":false,"observed":"p"}
{"ts":"2026-01-01T00:03:00+0000","id":"fakeearly1","session":"s1","cmd":"pc x set a","target":"w","before":"b","after":"a","rollback":"pc x set b","redo":"pc x set a","read":""}
{"id":"fakeearly1","verified":true,"observed":"a"}
{"ts":"2026-01-01T00:05:00+0000","id":"fakelate2","session":"s1","cmd":"pc x set b","target":"w","before":"a","after":"b","rollback":"pc x set a","redo":"pc x set b","read":""}
{"id":"fakelate2","verified":false,"observed":"a"}
EOF

# Fake /proc trees (6, 6b): the browsers row reads only playwright/Chrome cmdlines and the residue row only
# probe comms, so one tree carries a browsers case (pids 4xxx) and a residue case (pids 5xxx).
# No real pid is read and none is ever signalled.
fake_proc() {   # [PARENT=<ppid>] fake_proc <dir> <age-seconds> <pages> <cmdline-words…>
  local d=$1 age=$2 pages=$3; shift 3
  local start
  start=$(( ( $(printf '%(%s)T' -1) - age - BTIME ) * CLK ))
  mkdir -p "$d"
  printf '%s\0' "$@" >"$d/cmdline"
  printf '%s (fake) S %s 1 0 0 -1 0 0 0 0 0 0 0 0 0 20 0 1 0 %s 0 %s\n' "${d##*/}" "${PARENT:-1}" "$start" "$pages" >"$d/stat"
  printf '%s %s 100 10 0 500 0\n' "$((pages * 2))" "$pages" >"$d/statm"
}
# fproc <dir> <pid> <ppid> <comm> <cmdline-words…> — a fake process with comm and cgroup.
fproc() { local d=$1/$2 p=$3 c=$4; shift 4; PARENT=$p fake_proc "$d" 60 1000 "$@"; echo "$c" >"$d/comm"; echo '0::/user.slice/app.slice/fixture.scope' >"$d/cgroup"; }
cp /proc/stat "$WORK/stat.src"; CLK=$(getconf CLK_TCK); BTIME=$(awk '$1=="btime"{print $2}' /proc/stat)
fresh() { mkdir -p "$1"; cp "$WORK/stat.src" "$1/stat"; }

FP="$WORK/proc-old"; fresh "$FP"   # an old browser tree + residue under live tests
fake_proc "$FP/4001" $((3 * 86400)) 384000 node /opt/playwright-mcp/cli.js --headless
fake_proc "$FP/4002" $((3 * 86400)) 128000 /opt/chromium/headless_shell --headless=new
fproc "$FP" 5003 1 bash bash "$HOME/agents/bin/tests/pc-trace.test.sh"
fproc "$FP" 5004 5003 bpftrace bpftrace -e 'tracepoint:x {}'
FY="$WORK/proc-young"; fresh "$FY"   # a young small tree + a probe in a run-*.scope
fake_proc "$FY/4003" 300 12800 node /opt/playwright-mcp/cli.js
fake_proc "$FY/4004" 300 40000 /usr/lib/firefox/firefox
fproc "$FY" 5101 1 perf perf record -a; echo '0::/user.slice/app.slice/run-u42.scope' >"$FY/5101/cgroup"
F1="$WORK/proc-live"; fresh "$F1"   # TSP-032: young Chrome under a live server + orphan residue
fake_proc "$F1/4101" $((9 * 86400)) 25600 node /opt/playwright-mcp/cli.js --headless
PARENT=4101 fake_proc "$F1/4102" 263 1000 sh -c launcher
PARENT=4102 fake_proc "$F1/4103" 263 25600 /opt/chromium/headless_shell --headless=new
PARENT=4103 fake_proc "$F1/4104" 200 25600 /opt/chromium/headless_shell --type=renderer
fproc "$F1" 5202 1 bpftrace bpftrace -e 'tracepoint:x {}'
F2="$WORK/proc-orphan"; fresh "$F2"   # an orphan Chrome + an orphan probe beside a live test
fake_proc "$F2/4201" 300 25600 /opt/chromium/headless_shell --headless=new
PARENT=4201 fake_proc "$F2/4202" 300 25600 /opt/chromium/headless_shell --type=renderer
fproc "$F2" 5301 1 bash bash "$HOME/agents/bin/tests/pc-trace.test.sh"
fproc "$F2" 5302 5301 bpftrace bpftrace -e x
fproc "$F2" 5303 1 evtest evtest /dev/input/event3
F3="$WORK/proc-server"; fresh "$F3"   # a 9-day server alone
fake_proc "$F3/4301" $((9 * 86400)) 25600 node /opt/playwright-mcp/cli.js --headless
F4="$WORK/proc-stale"; fresh "$F4"   # a 2-day Chrome under a live server
fake_proc "$F4/4401" $((9 * 86400)) 25600 node /opt/playwright-mcp/cli.js --headless
PARENT=4401 fake_proc "$F4/4402" $((2 * 86400)) 25600 /opt/chromium/headless_shell --headless=new

# The runs. Section 11: r-orphan and r-stale run back to back on a cold sudo cache.
FPROC="$FP" drun w; wrc=$?
FPROC="$FP" PC_DOCTOR_JOBS=1 fdoc --quick --brief >"$WORK/w.brief" 2>/dev/null
FPROC="$FY" LEDGER="$FLED" drun r-young
FPROC="$F1" LEDGER="$FLED2" drun r-live
rm -f "$FR/pc-status/sudo-ok" "$FR/pc-status/alert-spool" "$WORK/state/sudo-calls"
FPROC="$F2" LEDGER="$FLED3" drun r-orphan
FPROC="$F4" LEDGER="$FLED4" drun r-stale
LEDGER="$FLED5" drun r-reverted
LEDGER="$FLED6" drun r-open
sudo_true=$(grep -c '^true' "$WORK/state/sudo-calls"); sudo_ls=$(grep -c '^ls ' "$WORK/state/sudo-calls")
FPROC="$F3" LEDGER="$FLED3" drun r-server
FAKE_USAGE=3 drun r-usage

# --- 5. the ledger check exempts an acked unverified entry -------------------
r=$(row r-young ledger)
is 'acked-only ledger reports OK' "$(st "$r")" OK
case "$(dt "$r")" in *'unverified, acked'*) ok 'acked-only ledger row says acked';; *) nok 'acked-only ledger row says acked' "$r";; esac
r=$(row r-live ledger)
is 'an unacked unverified entry still fails' "$(st "$r")" FAIL
case "$(dt "$r")" in *fakeunackd1*) ok 'the FAIL row names the unacked id';; *) nok 'the FAIL row names the unacked id' "$r";; esac

# --- 5b. an unverified row whose stored read is true now is verified late (TSP-034) ----
r=$(row r-orphan ledger)
is 'a row true live now is OK without an ack' "$(st "$r")" OK
is 'the detail names it verified late' "$(dt "$r")" '1 changes · 0 unverified (1 verified late: fakelate1) · 0 without rollback'
is 'one late-verify row is appended' "$(jq -c 'select(.late)' "$FLED3")" '{"id":"fakelate1","verified":true,"observed":"b","late":true}'
is 'the next run appends nothing' "$(wc -l <"$FLED3")" 3
r=$(row r-stale ledger)
is 'a row still false live, or with no read, still fails' "$(st "$r")" FAIL
case "$(dt "$r")" in *'2 unverified (fakestill1,fakenoread1)'*) ok 'the failing ledger row names both ids';; *) nok 'the failing ledger row names both ids' "$r";; esac
is 'a false re-read appends nothing' "$(wc -l <"$FLED4")" 4
is 'the FAIL row ends with one ack command per open row' "$(dt "$r")" \
  'exit 1: 2 changes · 2 unverified (fakestill1,fakenoread1) · 0 without rollback · fix: pc undo ack fakestill1 --why "<cause>"; pc undo ack fakenoread1 --why "<cause>"'

# --- 5c. a row rolled back by a verified undo to its `before` is reverted, not open (T1093) ----
r=$(row r-reverted ledger)
is 'a reverted pair is OK without an ack' "$(st "$r")" OK
is 'the reverted row is listed once' "$(dt "$r")" '2 changes · 0 unverified (1 reverted: fakerev1 by fakerev2) · 0 without rollback'
r=$(row r-open ledger)
is 'no rollback, an unverified rollback, or a match older than the row still fails' "$(st "$r")" FAIL
is 'the fix line shows 3 open rows and counts the rest' "$(dt "$r")" \
  'exit 1: 7 changes · 5 unverified (fakenoroll1,fakerev3,fakerev4,fakeopen1,fakelate2) · 1 without rollback (fakenoroll1) · fix: pc undo ack fakenoroll1 --why "<cause>"; pc undo ack fakerev3 --why "<cause>"; pc undo ack fakerev4 --why "<cause>"; +2 more'

# --- 6. the browsers row: a fixture /proc, never a real process ---------------
# TSP-020: a playwright-mcp / headless-chrome tree that outlived its task.
r=$(row w browsers)
is 'an old browser tree is a WARN row' "$(st "$r")" WARN
case "$(dt "$r")" in
  *'playwright-mcp 3.0 d 1500 MB'*) ok 'the WARN detail carries age and RSS';;
  *) nok 'the WARN detail carries age and RSS' "$r";;
esac
case "$(dt "$r")" in
  *chrome-headless*) ok 'headless chrome is counted apart from the MCP server';;
  *) nok 'headless chrome is counted apart from the MCP server' "$r";;
esac
r=$(row r-young browsers)
is 'a young, small tree is OK' "$(st "$r")" OK
case "$(dt "$r")" in
  *firefox*) nok 'a visible browser is not browser residue' "$r";;
  *'playwright-mcp 0.0 d 50 MB'*) ok 'a visible browser is not browser residue';;
  *) nok 'a visible browser is not browser residue' "$r";;
esac
r=$(row "$WORK/q.json" browsers)   # section 1 ran on an empty fixture /proc
is 'no tree at all is OK' "$(st "$r")" OK
case "$(dt "$r")" in
  'no playwright-mcp or headless chrome tree') ok 'the empty row says so';;
  *) nok 'the empty row says so' "$r";;
esac
is 'a WARN row never fails the run' "$wrc:$(jq -c 'map(select(.status=="FAIL"))' "$WORK/w.json")" "0:[]"

# T347: --brief keeps only the rows that are not OK, then the PASS/FAIL line.
brief=$(<"$WORK/w.brief")
is '--brief prints no OK row' "$(grep -c '^OK ' <<<"$brief")" 0
is '--brief keeps the WARN row' "$(grep -c '^WARN browsers ' <<<"$brief")" 1
yes '--brief ends with the PASS/FAIL line' "$(tail -1 <<<"$brief" | grep -E '^(PASS|FAIL) [0-9]+/[0-9]+ in ')"

# TSP-032: Chrome WARNs when orphaned or > 24 h; the server's own age is information only.
r=$(row r-live browsers)
is 'a young Chrome under a live 9-day server is OK' "$(st "$r")" OK
case "$(dt "$r")" in *'orphan 0'*) ok 'the live tree reports orphan 0';; *) nok 'the live tree reports orphan 0' "$r";; esac
r=$(row r-orphan browsers)
is 'an orphan Chrome is a WARN row' "$(st "$r")" WARN
case "$(dt "$r")" in *'orphan 1'*) ok 'the orphan tree counts one root';; *) nok 'the orphan tree counts one root' "$r";; esac
r=$(row r-server browsers)
is 'a 9-day server alone is OK' "$(st "$r")" OK
case "$(dt "$r")" in 'playwright-mcp 9.0 d 100 MB') ok 'the server row still shows age and RSS';; *) nok 'the server row still shows age and RSS' "$r";; esac
r=$(row r-stale browsers)
is 'a 2-day Chrome under a live server is a WARN row' "$(st "$r")" WARN
case "$(dt "$r")" in *'chrome-headless 2.0 d'*'orphan 0'*|*'orphan 0'*'chrome-headless 2.0 d'*) ok 'the stale row shows the Chrome age';; *) nok 'the stale row shows the Chrome age' "$r";; esac

# --- 6b. residue held by a live test is a WARN; an orphan stays FAIL (T489) ----
res() { local r; r=$(row "$1" residue); printf '%s' "${r/$'\t'/ }"; }
r=$(res w)
is 'residue under a live test is a WARN row' "${r%% *}" WARN
is 'the WARN names the owning test' "$r" 'WARN in use by bpftrace(pc-trace.test.sh)'
is 'a probe in a run-*.scope is a WARN in use by that scope' "$(res r-young)" 'WARN in use by perf(run-u42.scope)'
is 'orphan: residue whose test is gone stays FAIL' "$(res r-live)" 'FAIL exit 1: no null sinks, no probes, no pt1x leftovers — RESIDUE: bpftrace'
r=$(res r-orphan)
is 'orphan beside a live test still FAILs' "${r%% *}" FAIL

# --- 7. a script whose -h fails is named -----------------------------------------
is 'a -h that exits 3 is a FAIL usage row naming it' "$(row r-usage usage)" $'FAIL\texit 1: 1 scripts answer -h — BAD: pc-slow -h=3'

# --- 8-9. unit-loops and alert-spool on stubbed systemd and fixture dirs, one run per state ----
# TSP-038: a timer re-firing a failing service; systemctl/journalctl stubs on PATH refuse any mutating
# verb, so the real manager is never touched. T347-01: netdata alarms stuck in the retry spool.
SB="$WORK/sdstub"; mkdir -p "$SB"
cat >"$SB/systemctl" <<'EOF2'
#!/usr/bin/env bash
case " $* " in *' start '*|*' stop '*|*' restart '*|*' reset-failed '*) echo "stub refuses: $*" >>"$FAKE_STATE/refused"; exit 99;; esac
case " $* " in *' list-timers '*) cat "$FAKE_STATE/timers.json";; esac
EOF2
cat >"$SB/journalctl" <<'EOF2'
#!/usr/bin/env bash
case " $* " in
  *MESSAGE_ID=*) cat "$FAKE_STATE/fails.json";;
  *_SYSTEMD_USER_UNIT=*) echo 'Moodle upgrade pending, cron execution suspended.';;
esac
EOF2
chmod +x "$SB/systemctl" "$SB/journalctl"
mkdir -p "$WORK/aspool"; printf '2026-09-05T22:31:24+02:00\tok\turgent\tprobe\n' >"$WORK/alert.log"
sdrun() {   # sdrun <n fails of the timer service> <n fails of a Restart= service> <queued alerts> [<n fails of a foreign timer service>]
  mkdir -p "$WORK/state"; rm -f "$WORK/state/refused" "$WORK/aspool/"*
  echo '[{"next":1000060000000,"last":1000000000000,"unit":"fx-cron.timer","activates":"fx-cron.service"},{"unit":"fx-foreign-cron.timer","activates":"fx-foreign-cron.service"}]' >"$WORK/state/timers.json"
  { for _ in $(seq 1 "$1"); do echo '{"USER_UNIT":"fx-cron.service"}'; done
    for _ in $(seq 1 "${4:-0}"); do echo '{"USER_UNIT":"fx-foreign-cron.service"}'; done
    for _ in $(seq 1 "$2"); do echo '{"USER_UNIT":"restarty.service"}'; done; } >"$WORK/state/fails.json"
  for i in $(seq 1 "$3"); do echo 'x is critical' >"$WORK/aspool/1-$i"; done
  HOME="$WORK/home" XDG_RUNTIME_DIR="$WORK/run" HARNESS_CONFIG=/dev/null PC_LEDGER="$WORK/none.jsonl" PC_PROC="$WORK/proc-none" \
    PC_ALERT_SPOOL="$WORK/aspool" PC_ALERT_LOG="$WORK/alert.log" \
    FAKE_STATE="$WORK/state" PC_DOCTOR_JOBS=1 PATH="$SB:$DS:$PATH" PC_NOT_OURS='^fx-foreign' \
    "$FB/doctor" --quick --json >"$WORK/sd.json" 2>/dev/null
}
mkdir -p "$WORK/sdself"
FAKE_STATE="$WORK/sdself" "$SB/systemctl" --user reset-failed x >/dev/null 2>&1
is 'stub selftest: systemctl refuses reset-failed' "$(grep -c 'stub refuses' "$WORK/sdself/refused" 2>/dev/null)" 1
sdrun 10 0 1
r=$(row sd unit-loops)
is 'a timer service failing 10/h is a FAIL unit-loops row' "$(st "$r")" FAIL
case "$(dt "$r")" in *'fx-cron.service 10 fails/h: Moodle upgrade pending'*) ok 'the row names unit, count and last line';; *) nok 'the row names unit, count and last line' "$r";; esac
r=$(row sd alert-spool)
is 'a non-empty retry spool is a FAIL alert-spool row' "$(st "$r")" FAIL
case "$(dt "$r")" in *'1 queued'*'2026-09-05'*) ok 'the row names the count and the last ok push';; *) nok 'the row names the count and the last ok push' "$r";; esac
sdrun 2 20 0   # an OK row here also proves the 20/h Restart= service is not counted
is '2 fails/h is OK' "$(row sd unit-loops | cut -f1)" OK
is 'an empty retry spool is OK' "$(row sd alert-spool | cut -f1)" OK
is 'a non-timer unit failing 20/h is not this row' "$(row sd unit-loops | cut -f1)" OK
is 'the doctor never asked the stub to mutate' "$(cat "$WORK/state/refused" 2>/dev/null | wc -l)" 0
# T734: a timer loop of a unit matching PC_NOT_OURS is named on an OK row, never a FAIL.
sdrun 0 0 0 48
r=$(row sd unit-loops)
is 'only a foreign loop is an OK unit-loops row' "$(st "$r")" OK
case "$(dt "$r")" in *'not ours: fx-foreign-cron.service 48 fails/h') ok 'the OK row names the foreign unit';; *) nok 'the OK row names the foreign unit' "$r";; esac
sdrun 10 0 0 48
r=$(row sd unit-loops)
case "$(st "$r") $(dt "$r")" in FAIL*'fx-cron.service 10 fails/h'*) case "$r" in *fx-foreign*) nok 'a FAIL row names only our unit' "$r";; *) ok 'a FAIL row names only our unit';; esac;; *) nok 'a FAIL row names only our unit' "$r";; esac
is 'the foreign runs never asked the stub to mutate' "$(cat "$WORK/state/refused" 2>/dev/null | wc -l)" 0

# --- 11. sudo probes are cached (T473): two runs inside the TTL ask sudo once each -------------
r1=$(jq -c '[.[]|select(.name=="sudo" or .name=="alert-spool")|[.status,.detail]]' "$WORK/r-orphan.json")
r2=$(jq -c '[.[]|select(.name=="sudo" or .name=="alert-spool")|[.status,.detail]]' "$WORK/r-stale.json")
is 'two doctor runs ask `sudo -n true` once' "$sudo_true" 1
is 'two doctor runs list the root-only spool under sudo once' "$sudo_ls" 1
is 'the cached run reports the same sudo and alert-spool rows' "$r2" "$r1"
is 'the rows are OK with an empty spool' "$r1" '[["OK","sudo -n answers"],["OK","0 queued in spool-none, last ok push never"]]'

# --- 12. the fleet-ci row: last night's verdict (T459) --------------------------------------------
night() { rm -rf "$WORK/ci"; mkdir -p "$WORK/ci"; printf "$1" >"$WORK/ci/2026-10-09.txt"; PC_FLEET_CI_DIR="$WORK/ci" drun ci; r=$(row ci fleet-ci); }
night 'PASS 9/9 files in 9 s\n'
is 'a green night is an OK row' "$r" $'OK\t2026-10-09.txt: PASS 9/9 files in 9 s'
# TSP-058: OWNER lines make the row a WARN that names the owner-data files.
night 'OWNER bin/tests/memory-check.test.sh: FAIL x\nPASS 9/9 files in 9 s, owner-data 1\n'
is 'owner-data lines are a WARN naming the file' "$r" $'WARN\t2026-10-09.txt: PASS 9/9 files in 9 s, owner-data 1; owner-data: memory-check'
# A green recheck heals the night: the verdict is the last summary or recheck line (T897).
night 'FAIL 8/9 files in 9 s\nrecheck 10:55:32: 0/1 green (a.test.sh)\nrecheck 11:27:28: 1/1 green (a.test.sh)\n'
is 'a last green recheck is an OK row' "$r" $'OK\t2026-10-09.txt: healed by recheck 11:27:28 (1/1)'
night 'FAIL 8/9 files in 9 s\nrecheck 10:55:32: 1/1 green (a.test.sh)\nrecheck 11:27:28: 1/2 green (a.test.sh b.test.sh)\n'
is 'a last red recheck stays a WARN with the FAIL line' "$r" $'WARN\t2026-10-09.txt: FAIL 8/9 files in 9 s'
exit $bad
