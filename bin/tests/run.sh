#!/usr/bin/env bash
# Runs the fleet tests you name in parallel (--only; --all for the night); bare, it lists the tests that name the files changed in git and runs nothing. Prints `ok|FAIL <file> <s>` per file and a `PASS|FAIL <ok>/<total> files in <s> s` summary.
# usage: run.sh [-j N] [--only <test>... | --all] [--no-wait] [--portable] [--skills] [--skip-unchanged]
#        <test>: a name (pc-status, test_office_api) or a glob on the path under ~/agents ('bin/tests/pc-*', '*dashboard*'); several run side by side
#        --portable (or FLEET_FRESH=1) prints `SKIP host-only <file>` for files listed in host-only.txt or with a `# host-only` line in their first 5 lines; they count as ok.
#        Every file gets lib/sudo-shim as `sudo` (logged, refused) unless a `# live-sudo` line sits in its first 5 lines.
#        --skills (implied by --only 'skills/...') adds <skill>/tests/*.test.* as skills/<skill>/..., docker shimmed.
#        A red file with a `# owner-data` line in its first 5 lines prints `OWNER <file>: <failure line>` (up to 3), counts as ok and adds `, owner-data N` to the summary.
#        --skip-unchanged prints `SKIP unchanged <file> (green <date>, <cpu> CPU s)`, counted ok, for a skill test whose last run was green with >= 20 CPU s
#        when nothing is newer in its skill, nor in the skills and agents/bin files that it or the skill's scripts name.
# env: RUN_TESTS_ROOT (default: the agents dir this file sits in), RUN_TESTS_TIMEOUT (s per file, default 600),
#      TEST_MEM_MAX (memory cap per file in its own systemd scope, default 6G; plain run when no user bus),
#      RUN_TESTS_LOCK (full-run lock, default $XDG_RUNTIME_DIR/fleet-suite.lock; --no-wait exits 75 while it is held),
#      RUN_TESTS_SKILLS (skill dirs, colon-separated, default ~/.claude/skills:<root>/skills; symlinks followed, counted once)
#      Every file starts from a clean env: HOME LANG TERM TMPDIR USER LOGNAME SHELL XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS DISPLAY XAUTHORITY
#      WAYLAND_DISPLAY FLEET_FRESH from the caller, plus what this runner sets; no other caller variable reaches it.
#      Every file gets a private TMPDIR, removed when it exits (timed out or killed too), unless it mounts its own `--tmpfs /tmp`;
#      `tmp residue: N dirs` counts new tmp.* left in the base TMPDIR.
#      CREATIVE_CI_LOG is the run's own ledger for every file, never the real one.
set -uo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root="${RUN_TESTS_ROOT:-$(cd "$here/../.." && pwd)}"
lock="${RUN_TESTS_LOCK:-${XDG_RUNTIME_DIR:-/tmp}/fleet-suite.lock}"
skill_dirs="${RUN_TESTS_SKILLS:-$HOME/.claude/skills:$root/skills}"
# A fixture run.sh inside a test must resolve its own root, never this one (T505: nested full suites, load 248).
unset RUN_TESTS_ROOT RUN_TESTS_LOCK RUN_TESTS_SKILLS
jobs=8 only=() all_files= tmo="${RUN_TESTS_TIMEOUT:-600}" wait=1 portable=${FLEET_FRESH:+1} skills= skipu=
while (($#)); do
  case $1 in
    -j) jobs=${2:?-j needs N}; shift 2 ;;
    --only) : "${2:?--only needs a test}"; shift; while (($#)) && [[ $1 != -* ]]; do only+=("$1"); shift; done ;;
    --all) all_files=1; shift ;;
    --no-wait) wait=; shift ;;
    --portable) portable=1; shift ;;
    --skills) skills=1; shift ;;
    --skip-unchanged) skipu=1; shift ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "run.sh: unknown argument $1 (usage: run.sh [-j N] [--only <test>... | --all] [--no-wait] [--portable] [--skills] [--skip-unchanged])" >&2; exit 2 ;;
  esac
done
[[ " ${only[*]}" == *" skills/"* ]] && skills=1
show=; [[ -z ${only[*]} && -z $all_files ]] && show=1 skills=1
# wanted <path>: named by --only, as a glob on the path or as the bare name of the file.
wanted() {
  ((${#only[@]})) || return 0
  local o b=${1##*/}
  for o in "${only[@]}"; do [[ $1 == $o || $b == "$o" || ${b%%.*} == "$o" ]] && return 0; done
  return 1
}

# One full run at a time; --only runs and runs nested under the holder (fixture suites inside tests) skip the lock.
if [[ -z ${only[*]} && -z ${FLEET_SUITE_HOLDER:-} && -z $show ]]; then
  exec 8>>"$lock"
  if ! flock -n 8; then
    [[ -z $wait ]] && { echo "run.sh: suite lock held by $(<"$lock"); --no-wait" >&2; exit 75; }
    echo "waiting for the suite lock held by $(<"$lock")" >&2
    flock 8
  fi
  echo "pid $$${AGENT_NAME:+ $AGENT_NAME}" >"$lock"
  export FLEET_SUITE_HOLDER=$$
fi

# Skill tests left out, printed as `skip <file> (<why>)` (T530, 2026-10-19).
SKILL_SKIP=(
  $'skills/make-lesson/*\tailearning is off limits'
  $'skills/moodle-ai-setup/tests/setup.test.sh\tits live half drives the real moodle53 container'
)
# Paused skills (T1103): each `<skill><TAB><why>` row of paused-skills.txt skips all of skills/<skill>/; unpausing = delete the row.
while IFS=$'\t' read -r s why; do
  [[ -n $s && $s != \#* ]] && SKILL_SKIP+=("skills/$s/*"$'\t'"$why")
done < <(cat "$root/bin/tests/paused-skills.txt" 2>/dev/null)

# A file is host-only when listed in host-only.txt (`<path under the root>[  # <reason>]`) or tagged in its first 5 lines.
host_only() { awk -v f="$1" '$1 == f { x = 1 } END { exit !x }' "$root/bin/tests/host-only.txt" 2>/dev/null || head -n 5 "$2" | grep -qE '^(#|//) host-only'; }

# Homes: bin/tests, hooks, adapters/*/hooks, dashboard/tests; discord-bot/tests runs via bin/tests/discord-bot.test.sh (bot venv).
# With --skills, <dir>/<skill>/tests/*.test.* of each skill dir; their label -> path map goes to $logs/skills.tsv.
list() {
  cd "$root" || return
  local f d rel rp s seen=$'\n' dirs
  for f in bin/tests/*.test.sh bin/tests/*.test.py hooks/*.test.py adapters/*/hooks/*.test.py \
           dashboard/tests/test_*.py dashboard/tests/test_*.js; do
    [[ -f $f ]] && wanted "$f" || continue
    [[ -n $portable ]] && host_only "$f" "$f" && echo "$f" >>"$logs/hostonly"
    echo "$f"
  done
  [[ -n $skills ]] || return 0
  IFS=: read -ra dirs <<<"$skill_dirs"
  for d in "${dirs[@]}"; do
    for f in "$d"/*/tests/*.test.sh "$d"/*/tests/*.test.py "$d"/*/tests/*.test.js; do
      [[ -f $f ]] || continue
      rel=skills/${f#"$d"/} rp=$(realpath "$f")
      [[ $seen == *$'\n'"$rel"$'\n'* || $seen == *$'\n'"$rp"$'\n'* ]] && continue
      seen+=$rel$'\n'$rp$'\n'
      wanted "$rel" || continue
      [[ -n $portable ]] && host_only "$rel" "$f" && echo "$rel" >>"$logs/hostonly"
      for s in "${SKILL_SKIP[@]}"; do
        [[ $rel == ${s%%$'\t'*} ]] && { echo "skip $rel (${s#*$'\t'})" >>"$logs/skips"; continue 2; }
      done
      printf '%s\t%s\n' "$rel" "$f" >>"$logs/skills.tsv"
      echo "$rel"
    done
  done
}

if [[ -n $show ]]; then
  logs=$(mktemp -d); trap 'rm -rf "$logs"' EXIT
  list | python3 "$root/lib/covering.py" "$root"; exit
fi

# --skip-unchanged: is anything newer than time $3 in the skill dir $2 of test $1, or in what the test and the skill's scripts name?
SKIP_CPU_S=20
newer_input() {
  local x d in=("$2")
  while read -r x; do
    case $x in
      agents/bin/*) in+=("$root/${x#agents/}") ;;
      *) for d in "${sdirs[@]}"; do [[ -d $d/${x##*/} ]] && in+=("$d/${x##*/}") && break; done ;;
    esac
  done < <(grep -rhoIE 'skills/[a-z0-9-]+|\.\./\.\./[a-z0-9-]+|agents/bin/[A-Za-z0-9._-]+' "$1" "$2/scripts" 2>/dev/null | sort -u)
  [[ -n $(find -L "${in[@]}" -name __pycache__ -prune -o -type f -newermt "$3" -print -quit 2>/dev/null) ]]
}

run_one() {
  local rel=$1 t0 rc s cmd path=$root/$1 p=$PATH tmp
  # Skill tests run from where they were found, with the docker shim first on PATH: no real Moodle container.
  [[ $rel == skills/* ]] && path=$(awk -F'\t' -v r="$rel" '$1 == r { print $2; exit }' "$logs/skills.tsv") p=$logs/shim:$p
  # The sudo shim comes first on PATH unless the file has a `# live-sudo` line in its first 5 lines (T538).
  head -n 5 "$path" | grep -qE '^(#|//) live-sudo' || p=$logs/sudo:$p
  case $rel in
    dashboard/tests/*.py) cmd=(bash -c 'cd "$1/dashboard" && exec python3 -m pytest -q -p no:cacheprovider "${2#dashboard/}"' _ "$root" "$rel") ;;
    *.sh) cmd=(bash "$path") ;;
    *.py) cmd=(python3 "$path") ;;
    *.js) cmd=(node "$path") ;;
  esac
  # A neutral dir name, not the file stem: test greps for words like `push` or `composer` must not match the TMPDIR path.
  grep -qF -- '--tmpfs /tmp' "$path" || tmp=$(mktemp -d "$runroot/t.XXXX")
  # Clean env (T1514): the caller's exported fleet config (env.sh keys) never reaches a file; only the session and runner vars do.
  local v keep=()
  for v in HOME LANG TERM TMPDIR USER LOGNAME SHELL XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS DISPLAY XAUTHORITY WAYLAND_DISPLAY \
           SUDO_SHIM_LOG CREATIVE_CI_LOG RUN_TESTS_ID FLEET_SUITE_HOLDER FLEET_FRESH; do
    [[ -n ${!v+x} ]] && keep+=("$v=${!v}")
  done
  cmd=(env -i "${keep[@]}" "PATH=$p" "PWD=${path%/*}" "SUDO_SHIM_TEST=$rel" ${tmp:+"TMPDIR=$tmp"} "${cmd[@]}")
  # Own scope per file: the cgroup OOM killer hits only this file; the wrapper marks an oom_kill for the report.
  local unit=rt-$BASHPID-$RANDOM.scope
  [[ -n $scoped ]] && cmd=(systemd-run --user --scope -q --slice=agents.slice --unit="$unit" --expand-environment=no -p "MemoryMax=$mem" -p MemorySwapMax=0 -p OOMPolicy=continue
    bash -c '"${@:3}"; rc=$?; c=/sys/fs/cgroup$(sed -n "s/^0:://p" /proc/self/cgroup); [ -e "$c/memory.events" ] && grep -qE "^oom_kill [1-9]" "$c/memory.events" && : >"$1"; awk "/^usage_usec/ { print \$2 / 1e6 }" "$c/cpu.stat" >"$2" 2>/dev/null; exit $rc'
    _ "$logs/${rel//\//__}.oom" "$logs/${rel//\//__}.cpu" "${cmd[@]}")
  t0=$(date +%s.%N)
  (cd "$(dirname "$path")" && nice -n 10 timeout -k 5 "$tmo" "${cmd[@]}"; rc=$?; times >"$logs/${rel//\//__}.times"; exit $rc) \
    </dev/null >"$logs/${rel//\//__}.log" 2>&1
  rc=$?
  # A child that outlived its file (ignored the timeout's SIGTERM, T1407) dies with the scope.
  local ck=/sys/fs/cgroup/user.slice/user-$UID.slice/user@$UID.service/agents.slice/$unit/cgroup.kill
  [[ -n $scoped && -w $ck ]] && echo 1 >"$ck" 2>/dev/null
  [[ -n $tmp ]] && rm -rf "$tmp"
  s=$(awk -v a="$t0" -v b="$(date +%s.%N)" 'BEGIN{printf "%.1f", b-a}')
  # cpu_s: user+sys of the file's scope (cgroup cpu.stat), else of the waited children (`times`; a timed-out scope lands here).
  cpu=$(cat "$logs/${rel//\//__}.cpu" 2>/dev/null)
  [[ $cpu =~ ^[0-9.e+-]+$ ]] || cpu=$(awk 'NR == 2 { gsub(",", "."); split($1, u, "m"); split($2, y, "m"); print u[1] * 60 + u[2] + y[1] * 60 + y[2] }' \
    "$logs/${rel//\//__}.times" 2>/dev/null)
  cpu=$(awk -v c="${cpu:-0}" 'BEGIN{printf "%.1f", c}')
  if [[ -e $logs/${rel//\//__}.oom ]]; then echo "FAIL $rel $s oom"
  elif ((rc != 0 && rc != 124 && rc != 137)) && head -n 5 "$path" | grep -qE '^(#|//) owner-data'; then
    { grep -E '\bFAIL|^not ok|Error|Traceback' "$logs/${rel//\//__}.log" | head -n 3 | grep . || echo "rc $rc"; } | sed "s|^|OWNER $rel: |"
    touch "$logs/${rel//\//__}.ok"; echo "$rel" >>"$logs/ownerdata"
  elif ((rc == 0)); then echo "ok $rel $s"; touch "$logs/${rel//\//__}.ok"
  elif ((rc == 124 || rc == 137)); then echo "FAIL $rel $s timeout"
  else echo "FAIL $rel $s"; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$rel" "$s" "$rc" "$cpu" "$(date +%FT%T)" >>"$logs/timings"
}

# Stubs that tests write under `mktemp -d` must run: keep an exec-capable TMPDIR, else export a per-run dir under
# $XDG_RUNTIME_DIR or ~/.cache, removed at exit (T523: docker's --tmpfs /tmp and hardened hosts are noexec).
exec_ok() {
  local f rc
  f=$(mktemp "$1/exec-probe.XXXXXX" 2>/dev/null) || return 1
  printf '#!/bin/sh\n' >"$f" && chmod +x "$f" && "$f" 2>/dev/null; rc=$?
  rm -f "$f"; return $rc
}
own_tmp= runroot= logs=
tmp_base=${TMPDIR:-/tmp}
residue() { find "$tmp_base" -maxdepth 1 -name 'tmp.*' -user "$(id -u)" 2>/dev/null | wc -l; }
tmp_before=$(residue)
trap 'rm -rf ${logs:+"$logs"} ${runroot:+"$runroot"} ${own_tmp:+"$own_tmp"}' EXIT
trap 'exit 143' INT TERM HUP
if ! exec_ok "${TMPDIR:-/tmp}"; then
  for base in ${XDG_RUNTIME_DIR:+"$XDG_RUNTIME_DIR"} "$HOME/.cache"; do
    own_tmp=$(mkdir -p "$base/fleet-tests" 2>/dev/null && mktemp -d "$base/fleet-tests/run.XXXXXX" 2>/dev/null) || continue
    exec_ok "$own_tmp" && break
    rm -rf "$own_tmp"; own_tmp=
  done
  if [[ -n $own_tmp ]]; then export TMPDIR=$own_tmp
  else echo "run.sh: no exec-capable TMPDIR (${TMPDIR:-/tmp} is noexec); test stubs will not run" >&2; fi
fi

logs=$(mktemp -d "${TMPDIR:-/tmp}/run-tests.XXXXXX")
runroot=$(mktemp -d "${TMPDIR:-/tmp}/fleet-tmp.XXXXXX")
mkdir "$logs/shim" && printf '#!/bin/sh\necho "run.sh: skill tests never reach the real docker (docker $*)" >&2\nexit 125\n' >"$logs/shim/docker" &&
  chmod +x "$logs/shim/docker"
mkdir "$logs/sudo" && { cp "$here/lib/sudo-shim" "$logs/sudo/sudo" 2>/dev/null ||
  printf '#!/bin/sh\necho "run.sh: no lib/sudo-shim; sudo refused" >&2\nexit 1\n' >"$logs/sudo/sudo"; } && chmod +x "$logs/sudo/sudo"
export SUDO_SHIM_LOG=$logs/sudo.log
export CREATIVE_CI_LOG=$runroot/creative-ci.jsonl RUN_TESTS_ID=${runroot##*/}
timings="$root/state/test-timings.tsv"
mem=${TEST_MEM_MAX:-6G} scoped=
# scope_ok — a user-bus scope can start; a positive probe is cached per boot in $XDG_RUNTIME_DIR/pc-status/scope-ok (T1138).
scope_ok() {
  local f=${XDG_RUNTIME_DIR:+$XDG_RUNTIME_DIR/pc-status/scope-ok} b
  b=$(cat /proc/sys/kernel/random/boot_id 2>/dev/null)
  [ -n "$f" ] && [ -n "$b" ] && [ "$(cat "$f" 2>/dev/null)" = "$b" ] && return 0
  systemd-run --user --scope -q true >/dev/null 2>&1 || return 1
  [ -n "$f" ] && [ -n "$b" ] && mkdir -p "${f%/*}" 2>/dev/null && printf '%s\n' "$b" >"$f" 2>/dev/null
  return 0
}
scope_ok && scoped=1
export root tmo logs mem scoped runroot
export -f run_one
t0=$(date +%s)
mapfile -t all < <(list)
for o in "${only[@]}"; do
  printf '%s\n' "${all[@]}" "$(cut -d' ' -f2 "$logs/skips" 2>/dev/null)" | (only=("$o"); while read -r f; do [[ -n $f ]] && wanted "$f" && exit 0; done; exit 1) ||
    { echo "run.sh: no test '$o'" >&2; exit 2; }
done
[[ -f $logs/skips ]] && cat "$logs/skips"
# Skill tests whose last run was green with >= SKIP_CPU_S CPU s: label -> "<date>T<time>\t<cpu_s>".
declare -A green
IFS=: read -ra sdirs <<<"$skill_dirs"
[[ -n $skipu && -f $timings ]] && while IFS=$'\t' read -r f ts cpu; do green[$f]=$ts$'\t'$cpu; done < <(
  awk -F'\t' -v OFS='\t' -v m="$SKIP_CPU_S" '$1 ~ /^skills\// && $3 == "0" && $4 + 0 >= m && $5 != "" { print $1, $5, $4 }' "$timings")
skipped=0 saved=0 pool=()
for f in "${all[@]}"; do
  if [[ -f $logs/hostonly ]] && grep -qxF -- "$f" "$logs/hostonly"; then
    r=$(awk -v f="$f" '$1 == f && /#/ { sub(/^[^#]*# */, ""); print; exit }' "$root/bin/tests/host-only.txt" 2>/dev/null)
    echo "SKIP host-only $f${r:+ ($r)}"; touch "$logs/${f//\//__}.ok"; continue
  fi
  if [[ -n ${green[$f]:-} ]]; then
    ts=${green[$f]%%$'\t'*} cpu=${green[$f]#*$'\t'}
    tf=$(awk -F'\t' -v r="$f" '$1 == r { print $2; exit }' "$logs/skills.tsv"); tf=$(realpath "$tf") sd=${tf%/tests/*}
    if ! newer_input "$tf" "$sd" "$ts"; then
      echo "SKIP unchanged $f (green ${ts%%T*}, $cpu CPU s)"; touch "$logs/${f//\//__}.ok"
      skipped=$((skipped + 1)) saved=$(awk -v a="$saved" -v b="$cpu" 'BEGIN { printf "%.1f", a + b }'); continue
    fi
  fi
  pool+=("$f")
done
# Longest first, by each file's last run (state/test-timings.tsv: file, seconds, rc, cpu_s, date).
[[ -f $timings ]] && src=$timings || src=/dev/null
printf '%s\n' "${pool[@]}" | grep . | awk -F'\t' -v src="$src" 'FILENAME == src { t[$1] = $2; next } { print t[$0] + 0 "\t" $0 }' "$src" - |
  sort -t$'\t' -k1,1gr -s | cut -f2 | xargs -r -d '\n' -P "$jobs" -I{} bash -c 'run_one "$1"' _ {} 8>&-

total=${#all[@]}
ok=$(find "$logs" -name '*.ok' | wc -l)
owner=$(cat "$logs/ownerdata" 2>/dev/null | wc -l)
for f in "${all[@]}"; do
  [[ -e "$logs/${f//\//__}.ok" ]] && continue
  echo "--- $f (failure lines, then the last 8)"
  ex=$({ grep -E '\bFAIL|^not ok|Error|Traceback' "$logs/${f//\//__}.log" | grep -v '^ok ' | head -n 10; tail -n 8 "$logs/${f//\//__}.log"; } | awk '!seen[$0]++' | head -n 40)
  [[ -n $ex ]] && sed 's/^/  | /' <<<"$ex"
done
if [[ -s $logs/timings ]] && mkdir -p "$root/state"; then
  { [[ -f $timings ]] && awk -F'\t' 'NR == FNR { ran[$1]; next } !($1 in ran)' "$logs/timings" "$timings"
    cat "$logs/timings"; } | sort >"$timings.tmp" && mv "$timings.tmp" "$timings"
fi
find "$root/bin/tests" -maxdepth 1 -type f -empty -printf 'note: stray empty file bin/tests/%f (not a test; left in place)\n' 2>/dev/null
[[ -s $logs/timings ]] && cpu_line=$(sort -t$'\t' -k4,4gr "$logs/timings" | awk -F'\t' '
  { t += $4; if (NR <= 3) top = top (NR > 1 ? ", " : "") $4 " " $1 } END { printf "cpu: %.1f s total, top 3: %s", t, top }')
rm -rf "$logs"
n=$(( $(residue) - tmp_before )); echo "tmp residue: $(( n > 0 ? n : 0 )) dirs"
[[ -n ${cpu_line:-} ]] && echo "$cpu_line"
secs=$(( $(date +%s) - t0 ))
skip_note=; ((skipped)) && skip_note=", skipped $skipped, saved ~$saved CPU s"
((owner)) && skip_note+=", owner-data $owner"
if ((ok == total && total > 0)); then echo "PASS $ok/$total files in $secs s$skip_note"; exit 0; fi
echo "FAIL $ok/$total files in $secs s$skip_note"; exit 1
