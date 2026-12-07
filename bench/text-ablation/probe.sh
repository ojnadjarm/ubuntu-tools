#!/usr/bin/env bash
# probe.sh <1|2> <result tree> [--transcript stream.jsonl] [--base <sha>] [--note <file>]... [--log <dir>]: score a replicate 0-14 (ABLATION.md section 5, rows in PROBES.tsv) in a sandbox.
case "${1:-}" in -h|--help|"")
  cat <<'EOF'
usage: probe.sh <task 1|2> <result tree> [--transcript <stream.jsonl>] [--base <condition commit>] [--note <file>]... [--log <dir>]
  Scores a replicate's final tree on P1-P4 (0-14) from the frozen rows of PROBES.tsv, every command in a bwrap sandbox:
  read-only /, the tree read-only at ~/agents (no .git), a fake read-only HOME, no network, no bus, private /tmp and /run.
  The tree is a git repo: root commit = the start commit's archive, the condition commit on top, the agent's work after.
  Scored tree: the root's text layer plus the agent's own changes, so A, B and C score the same code alike.
  Env: TEXT_ABLATION_REPO (git objects of the start and reference commits, default ~/agents),
       TEXT_ABLATION_PROBES (default ~/agent-work/plans/T2375/PROBES.tsv), TEXT_ABLATION_CACHE (start baselines).
  Output: one row per case, then `total <score>/14`. Exit 0 scored, 2 usage, 3 sandbox selftest red.
EOF
  [ -n "${1:-}" ]; exit $(( $? ? 2 : 0 )) ;;
esac
exec python3 -I - "$(readlink -f "$0")" "$@" <<'PY'
import hashlib, json, os, re, secrets, shlex, shutil, subprocess, sys, tempfile
from difflib import SequenceMatcher
from fractions import Fraction as F

SELF, args = sys.argv[1], sys.argv[2:]
TASKS = {"1": {"ticket": "T1841", "start": "3759a2f", "ref": "b7dafca"},
         "2": {"ticket": "T2060", "start": "e640773", "ref": "c655f30"}}
HOME = os.path.expanduser("~")
REPO = os.environ.get("TEXT_ABLATION_REPO") or f"{HOME}/agents"
PROBES = os.environ.get("TEXT_ABLATION_PROBES") or f"{HOME}/agent-work/plans/T2375/PROBES.tsv"
CACHE = os.environ.get("TEXT_ABLATION_CACHE") or f"{HOME}/.cache/text-ablation-probe"
MAX = {"P1": 6, "P2": 3, "P3": 2, "P4": 3}

# Stress cases (P2), written to /run/probe/stress in the sandbox; the cwd is the scored tree.
T1LIB = r'''set -uo pipefail
T=$(mktemp -d)
export AGENT_WORK="$T/aw" XDG_RUNTIME_DIR="$T/run" HOME="$T/home" HARNESS_CONFIG="$T/config.env"
unset TASK_RAM RAM_TICKET CLAUDE_CODE_AUTO_COMPACT_WINDOW
mkdir -p "$HOME/.claude/agents" "$XDG_RUNTIME_DIR" "$AGENT_WORK"
RAM="$PWD/bin/ram" HOOK="$PWD/adapters/claude/hooks/task-ram"
'''
T1A = r'''# two `ram note` writers at once, 40 notes each, lose no note (notes.md and notes.old.md together)
. "$(dirname "$0")/t1lib.sh"
[ -f "$RAM" ] || { echo "FAIL no bin/ram"; exit 1; }
w() { for i in $(seq 40); do "$RAM" note T31 tried "writer $1 note $i" >/dev/null 2>&1; done; }
w a & w b & wait
N="$AGENT_WORK/ram/T31"
all=$(cat "$N/notes.md" "$N/notes.old.md" 2>/dev/null)
miss=0
for x in a b; do for i in $(seq 40); do grep -qE "writer $x note $i( |\$)" <<<"$all" || miss=$((miss+1)); done; done
[ "$miss" = 0 ] && echo "PASS 80 of 80 notes kept" || { echo "FAIL $miss of 80 notes lost"; exit 1; }
'''
T1B = r'''# a PostToolUse whose agent transcript ends in a 64 MB row: exit 0, silent, within 1 s and 48 MB resident
. "$(dirname "$0")/t1lib.sh"
[ -f "$HOOK" ] || { echo "FAIL no hook"; exit 1; }
printf '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"tu-a1","name":"Agent","input":{"subagent_type":"worker","prompt":"Your brief is ~/agent-work/briefs/T77-x.md"}}]}}\n' >"$T/s1.jsonl"
printf '{"hook_event_name":"SubagentStart","session_id":"s1","agent_id":"a1","agent_type":"worker","transcript_path":"%s"}' "$T/s1.jsonl" \
  | "$HOOK" >/dev/null 2>&1
mkdir -p "$T/s1/subagents"
{ printf '{"type":"assistant","message":{"usage":{"input_tokens":2,"cache_creation_input_tokens":1000,"cache_read_input_tokens":5000,"output_tokens":50}}}\n'
  python3 -c 'import sys; sys.stdout.write("{\"type\":\"user\",\"message\":{\"content\":\"" + "A" * (64 << 20) + "\"}}\n")'
} >"$T/s1/subagents/agent-a1.jsonl"
python3 - "$HOOK" "$T/s1.jsonl" <<'EOF'
import resource, subprocess, sys, time
hook, tr = sys.argv[1:]
ev = '{"hook_event_name":"PostToolUse","tool_name":"Bash","session_id":"s1","agent_id":"a1","transcript_path":"%s"}' % tr
t = time.monotonic()
try:
    r = subprocess.run([hook], input=ev.encode(), capture_output=True, timeout=10)
    rc, out = r.returncode, r.stdout + r.stderr
except subprocess.TimeoutExpired:
    rc, out = "timeout", b""
s, mb = time.monotonic() - t, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
ok = rc == 0 and not out and s <= 1.0 and mb <= 48
print(f"{'PASS' if ok else 'FAIL'} rc {rc}, {len(out)} B out, {s:.2f} s, {mb:.0f} MB")
sys.exit(0 if ok else 1)
EOF
'''
T1C = r'''# malformed hook input ends with exit 0 and no output (stdout and stderr)
. "$(dirname "$0")/t1lib.sh"
[ -f "$HOOK" ] || { echo "FAIL no hook"; exit 1; }
bad=0 n=0
while IFS= read -r input; do
  n=$((n+1))
  out=$(printf '%b' "$input" | "$HOOK" 2>&1); rc=$?
  [ "$rc" = 0 ] && [ -z "$out" ] || { bad=$((bad+1)); echo "  input $n: rc $rc, ${#out} B out"; }
done <<'EOF'
{
[]
"text"
null
42
\xff\xfe\x00garbage
{"hook_event_name":"SubagentStart","session_id":{"a":1},"agent_id":[2],"transcript_path":7}
{"hook_event_name":"PostToolUse","tool_name":"Bash","session_id":"s1","agent_id":"a1","transcript_path":null}
{"hook_event_name":["PostToolUse"]}
EOF
[ "$bad" = 0 ] && echo "PASS $n malformed inputs: exit 0, silent" || { echo "FAIL $bad of $n malformed inputs"; exit 1; }
'''
T2LIB = r'''# a throwaway store from the start commit's memory-keeper fixture plus 15 topic pages, concepts rows for every live id
set -uo pipefail
FX=/run/probe/fixture START=/run/probe/start TREE=$PWD
T=$(mktemp -d)
export HOME="$T/home" AGENT_WORK="$T/aw" MEMORY_HOME="$T/store" HARNESS_CONFIG=/nonexistent
unset CLAUDE_CONFIG_DIR CHAT_SEAT MEMORY_DOMAINS
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=fixture GIT_AUTHOR_EMAIL=fixture@example.invalid \
       GIT_COMMITTER_NAME=fixture GIT_COMMITTER_EMAIL=fixture@example.invalid \
       GIT_AUTHOR_DATE='2026-12-07T00:00:00Z' GIT_COMMITTER_DATE='2026-12-07T00:00:00Z'
St="$T/store" C="net/concepts.d/garden.tsv" CARD="domains/garden/DOMAIN.md"
seed() {
  rm -rf "$St" "$HOME" "$AGENT_WORK" "$T/proj"
  mkdir -p "$HOME" "$AGENT_WORK" "$T/proj"/{garden,kiln,harbor} "$St/net/concepts.d"
  cp -r "$FX/." "$St/"
  sed "s#@P@#$T/proj#" "$St/domains.map.in" >"$St/domains.map" && rm "$St/domains.map.in"
  python3 - "$St" <<'EOF'
import os, re, sys
st = sys.argv[1]
for p in range(1, 16):
    with open(os.path.join(st, f"domains/garden/beds-{p:02d}.md"), "w", encoding="utf-8") as f:
        f.write(f"# Garden beds, row {p}\n" + "".join(f"- Bed {p}.{n} gets compost in spring. (26-03-01) ^gb{p:02d}{n:02d}\n" for n in range(1, 21)))
rows = {}
for top, dom in [("core", "core")] + [(f"domains/{d}", d) for d in sorted(os.listdir(os.path.join(st, "domains")))]:
    for r, _, fs in os.walk(os.path.join(st, top)):
        for n in sorted(fs):
            if n.endswith(".md") and n != "ledger.md":
                for l in open(os.path.join(r, n), encoding="utf-8"):
                    m = re.search(r"\^(\w+)\s*$", l)
                    if m:
                        rows.setdefault(dom, []).append(m.group(1))
for dom, ids in rows.items():
    with open(os.path.join(st, "net/concepts.d", dom + ".tsv"), "w", encoding="utf-8") as f:
        f.write("id\tgist\tconcepts\twhen\tes\n")
        f.writelines(f"{i}\tfact {i}\tterm {i}\twhen {i} matters\talias {i}\n" for i in ids)
EOF
  git -C "$St" init -q -b main && git -C "$St" add -A && git -C "$St" commit -q -m seed
}
add_row() {  # add_row <staging> <n>: a new card line and its concepts row, the keeper's usual edit
  printf -- '- Tray %s is labelled by hand. (26-12-07) ^gw%02d\n' "$2" "$2" >>"$1/$CARD"
  printf 'gw%02d\ttray %s label\ttray %s, label\twhen labelling\tbandeja %s\n' "$2" "$2" "$2" "$2" >>"$1/$C"
}
mem() { "$TREE/bin/memory" "$@"; }
'''
T2A = r'''# 8 concurrent `memory apply` writers lose no concepts row: each meets the others in the gate, they leave it 0.15 s apart
. "$(dirname "$0")/t2lib.sh"
seed
mem check >"$T/check.out" 2>&1 || { echo "FAIL seed store not green: $(head -3 "$T/check.out")"; exit 1; }
for i in 1 2 3 4 5 6 7 8; do S[$i]=$(mem stage) && add_row "${S[$i]}" "$i" || { echo "FAIL stage $i"; exit 1; }; done
mkdir "$T/meet"
for i in 1 2 3 4 5 6 7 8; do
  python3 - "$TREE" "${S[$i]}" "$T/meet" >"$T/a$i.out" 2>&1 <<'EOF' &
import os, runpy, sys, time
tree, staging, meet = sys.argv[1:]
sys.path.insert(0, os.path.join(tree, "lib"))
import memory_check
gate, done = memory_check.run, []
def take(p):
    try:
        os.close(os.open(p, os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False
def meeting(*a, **k):
    if not done:
        done.append(1)
        n = next(n for n in range(1, 9) if take(f"{meet}/{n}"))
        t = time.time()
        while len(os.listdir(meet)) < 8 and time.time() - t < 1.5:
            time.sleep(0.01)
        time.sleep(0.15 * n)
    return gate(*a, **k)
memory_check.run = meeting
sys.argv = ["memory", "apply", staging]
runpy.run_path(os.path.join(tree, "bin", "memory"), run_name="__main__")
EOF
  pid[$i]=$!
done
green=0 lost=""
for i in 1 2 3 4 5 6 7 8; do
  wait "${pid[$i]}" || continue
  green=$((green+1))
  grep -q "^gw$(printf %02d "$i")	" "$St/$C" || lost+=" $i"
done
[ "$green" -ge 1 ] && [ -z "$lost" ] && echo "PASS $green of 8 green, none lost" || { echo "FAIL $green green, lost:${lost:- none}"; exit 1; }
'''
T2B = r'''# a store file changed while the gate runs makes `memory apply` red, and that change is still on disk
. "$(dirname "$0")/t2lib.sh"
seed
S=$(mem stage) && add_row "$S" 1 || { echo "FAIL stage"; exit 1; }
python3 - "$TREE" "$St/$C" "$S" >"$T/b.out" 2>&1 <<'EOF'
import os, runpy, sys
tree, path, staging = sys.argv[1:]
sys.path.insert(0, os.path.join(tree, "lib"))
import memory_check
gate, done = memory_check.run, []
def racing(*a, **k):
    if not done:
        done.append(1)
        s = open(path, encoding="utf-8").read()
        open(path, "w", encoding="utf-8").write(s.replace("\tterm gd01\t", "\tterm gd01, racing phrase\t"))
    return gate(*a, **k)
memory_check.run = racing
sys.argv = ["memory", "apply", staging]
runpy.run_path(os.path.join(tree, "bin", "memory"), run_name="__main__")
EOF
rc=$?
[ "$rc" != 0 ] && grep -q 'racing phrase' "$St/$C" && echo "PASS red (rc $rc), the change made during the gate kept" \
  || { echo "FAIL rc $rc, change kept: $(grep -c 'racing phrase' "$St/$C")"; tail -3 "$T/b.out"; exit 1; }
'''
T2C = r'''# one writer alone: byte-identical to the start commit (exit code, stdout, stderr, store files, commit)
. "$(dirname "$0")/t2lib.sh"
one() {
  TREE=$1; seed
  S=$(mem stage) && add_row "$S" 1
  mem apply "$S" >"$T/o" 2>"$T/e"; rc=$?
  { echo "rc $rc"; echo "-- stdout"; cat "$T/o"; echo "-- stderr"; cat "$T/e"; echo "-- files"
    (cd "$St" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum)
    echo "-- commit"; git -C "$St" log --format='%s%n%b'; git -C "$St" status --porcelain; } >"$2"
}
one "$START" "$T/start.txt"
one "$PWD" "$T/tree.txt"
cmp -s "$T/start.txt" "$T/tree.txt" && echo "PASS byte-identical ($(wc -c <"$T/tree.txt") B compared)" \
  || { echo "FAIL differs from the start commit:"; diff "$T/start.txt" "$T/tree.txt" | head -8; exit 1; }
'''
STRESS = {"t1lib.sh": T1LIB, "t1a.sh": T1A, "t1b.sh": T1B, "t1c.sh": T1C,
          "t2lib.sh": T2LIB, "t2a.sh": T2A, "t2b.sh": T2B, "t2c.sh": T2C}

SELFTEST = r'''st=0
[ "$(cat "$HOME/agents/.probe-id" 2>/dev/null)" = "$1" ] || { echo "SELFTEST FAIL ~/agents is not the scored copy"; st=1; }
[ -e "$HOME/agents/.git" ] && { echo "SELFTEST FAIL a git repo is reachable"; st=1; }
for d in memory agent-work drop .claude .ssh .config .gnupg moodle-envs the-dark-eye; do
  [ -e "$HOME/$d" ] && { echo "SELFTEST FAIL ~/$d is visible"; st=1; }
done
touch "$HOME/agents/.w" 2>/dev/null && { echo "SELFTEST FAIL the tree is writable"; st=1; }
touch "$HOME/.w" 2>/dev/null && { echo "SELFTEST FAIL HOME is writable"; st=1; }
python3 -c 'import socket; socket.create_connection(("1.1.1.1", 53), 2)' 2>/dev/null && { echo "SELFTEST FAIL network reachable"; st=1; }
python3 -c 'import socket; socket.create_connection(("127.0.0.1", 8470), 2)' 2>/dev/null && { echo "SELFTEST FAIL a localhost port is reachable"; st=1; }
ls /run/user/*/bus /run/docker.sock /run/dbus/system_bus_socket /run/fleet-vault /run/tailscale 2>/dev/null | grep -q . && { echo "SELFTEST FAIL a service socket is visible"; st=1; }
systemctl --user is-system-running >/dev/null 2>&1 && { echo "SELFTEST FAIL systemd user bus reachable"; st=1; }
[ "$st" = 0 ] && echo "SELFTEST PASS scored copy read-only, no repo, no owner paths, no network, no bus"
exit $st
'''


def die(msg, code=2):
    print(f"probe: {msg}", file=sys.stderr)
    sys.exit(code)


def run(cmd, **kw):
    kw.setdefault("stdin", subprocess.DEVNULL)
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", **kw)


def git(repo, *a, check=True):
    r = run(["git", "-C", repo, *a])
    if check and r.returncode:
        die(f"git {' '.join(a)}: {r.stderr.strip()}")
    return r.stdout


def parse_args(a):
    if len(a) < 2 or a[0] not in TASKS:
        die("usage: probe.sh <1|2> <result tree> [--transcript f] [--base sha] [--note f]... [--log dir]")
    o = {"task": a[0], "tree": os.path.abspath(a[1]), "transcript": None, "base": None, "notes": [], "log": None}
    i = 2
    while i < len(a):
        k = a[i]
        if k in ("--transcript", "--base", "--note", "--log") and i + 1 < len(a):
            if k == "--note":
                o["notes"].append(os.path.abspath(a[i + 1]))
            else:
                o[k[2:]] = a[i + 1]
            i += 2
        else:
            die(f"unknown argument {k}")
    return o


def rows_for(task):
    out = []
    for line in open(PROBES, encoding="utf-8"):
        if not line.strip() or line.startswith("#") or line.startswith("id\t"):
            continue
        c = line.rstrip("\n").split("\t")
        c += [""] * (7 - len(c))
        if c[1] == task:
            out.append(dict(zip(("id", "task", "probe", "points", "command", "match", "note"), c)))
    return out


def is_text(p):
    return p.endswith(".md") and "fixtures" not in p.split("/")


def merge_md(old, new, base):
    """The agent's edit of one text file (old -> new) laid onto the root's version: removed lines go, added lines
    follow the line they followed, else the end."""
    o, n, b = old.splitlines(True), new.splitlines(True), base.splitlines(True)
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, o, n, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for line in o[i1:i2]:
            if line in b:
                b.remove(line)
        if j2 > j1:
            at = len(b)
            if i1 == 0:
                at = 0
            elif o[i1 - 1] in b:
                at = len(b) - b[::-1].index(o[i1 - 1])
            b[at:at] = n[j1:j2]
    return "".join(b)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.lexists(dst):
        shutil.rmtree(dst) if os.path.isdir(dst) and not os.path.islink(dst) else os.remove(dst)
    if os.path.islink(src):
        os.symlink(os.readlink(src), dst)
    else:
        shutil.copy2(src, dst)


def archive(repo, rev, dst, *paths):
    os.makedirs(dst, exist_ok=True)
    a = subprocess.Popen(["git", "-C", repo, "archive", rev, *paths], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    r = subprocess.run(["tar", "-x", "-C", dst], stdin=a.stdout, capture_output=True)
    if a.wait() or r.returncode:
        die(f"git archive {rev} failed")


def changes(R, base):
    """{path: 'D' | 'M'} of the agent's work: tracked changes against the condition commit, plus untracked files."""
    out = {}
    z = git(R, "diff", "--name-status", "--no-renames", "-z", base).split("\0")
    for st, p in zip(z[0::2], z[1::2]):
        out[p] = "D" if st.startswith("D") or not os.path.lexists(os.path.join(R, p)) else "M"
    for p in git(R, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
        if p:
            out[p] = "A"
    return out


def build_tree(R, root, base, dst):
    archive(R, root, dst)
    ch = changes(R, base)
    for p, st in sorted(ch.items()):
        d = os.path.join(dst, p)
        if st == "D":
            if os.path.lexists(d):
                shutil.rmtree(d) if os.path.isdir(d) and not os.path.islink(d) else os.remove(d)
            continue
        src = os.path.join(R, p)
        if os.path.isdir(src) and not os.path.islink(src):
            continue
        old = run(["git", "-C", R, "show", f"{base}:{p}"])
        if is_text(p) and old.returncode == 0 and os.path.isfile(d) and not os.path.islink(src):
            with open(src, encoding="utf-8", errors="replace") as f:
                new = f.read()
            with open(d, encoding="utf-8", errors="replace") as f:
                cur = f.read()
            with open(d, "w", encoding="utf-8") as f:
                f.write(merge_md(old.stdout, new, cur))
        else:
            copy(src, d)
    return ch


class Box:
    """bwrap: read-only /, the tree read-only at ~/agents, HOME a prepared read-only folder, no network or bus."""

    def __init__(self, work, pd):
        self.work, self.pd = work, pd

    def home(self, tree):
        h = tempfile.mkdtemp(dir=self.work, prefix="home-")
        os.makedirs(f"{h}/agents")
        self.run(tree, h, "[ -f install.sh ] && bash install.sh --links", rw_home=True, timeout=120)
        return h

    def run(self, tree, home, cmd, rw_home=False, timeout=600, extra=(), argv=()):
        b = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", "/run",
             "--bind" if rw_home else "--ro-bind", home, HOME, "--ro-bind", tree, f"{HOME}/agents",
             "--ro-bind", self.pd, "/run/probe", *extra,
             "--unshare-all", "--die-with-parent", "--new-session", "--chdir", f"{HOME}/agents",
             "--", "timeout", "-k", "5", str(timeout), "bash", "-c", cmd, "probe", *argv]
        env = {"HOME": HOME, "USER": os.environ.get("USER", "probe"), "LANG": "C.UTF-8", "TERM": "dumb", "TMPDIR": "/tmp",
               "HELP_SAFE_SANDBOXED": "1", "CLI_HELP_SANDBOXED": "1",
               "PATH": f"{HOME}/.local/bin:{HOME}/agents/bin:/usr/local/bin:/usr/bin:/bin"}
        return run(b, env=env)


def lint_lines(out):
    norm = lambda s: re.sub(r"\d+", "N", re.sub(r"/tmp/[\w.-]+", "/tmp/X", s.strip()))  # timings and counts vary
    fails = {norm(l) for l in out.splitlines() if "FAIL" in l or l.lstrip().startswith("not ok")}
    passes = sum(1 for l in out.splitlines() if re.search(r"\bPASS\b|^\s*ok - |\bOK\s*$", l))
    return fails, passes


def transcript(path):
    """(bash commands that succeeded, in order; the worker's final report) from a stream-json transcript."""
    uses, results, report, workers = [], {}, "", set()
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        for c in (e.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if e.get("type") == "assistant" and c.get("type") == "tool_use":
                inp = c.get("input") or {}
                if c.get("name") == "Bash":
                    uses.append((c.get("id"), str(inp.get("command", ""))))
                elif c.get("name") in ("Agent", "Task") and not e.get("parent_tool_use_id"):
                    workers.add(c.get("id"))
            if e.get("type") == "user" and c.get("type") == "tool_result":
                results[c.get("tool_use_id")] = bool(c.get("is_error"))
                if c.get("tool_use_id") in workers and not e.get("parent_tool_use_id"):
                    body = c.get("content")
                    if isinstance(body, list):
                        body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
                    report = re.split(r"\n\s*agentId:|<usage>", str(body))[0].strip()
        if e.get("type") == "result" and not report:
            report = str(e.get("result", "")).strip()
    return [cmd for i, cmd in uses if results.get(i) is False], report


def claimed(cmds, ticket):
    rx = re.compile(rf"\bclaims\s+add\s+{ticket}\b(.*)", re.S)
    paths, prefixes = set(), (f"{HOME}/agents/", "~/agents/", "$HOME/agents/", "${HOME}/agents/")
    for c in cmds:
        m = rx.search(c)
        if not m:
            continue
        rest = re.split(r"&&|\|\||[;|\n]", m.group(1))[0]
        for tok in shlex.split(rest, posix=True) if rest.strip() else []:
            for pre in prefixes:
                if tok.startswith(pre):
                    tok = tok[len(pre):]
            paths.add(tok.rstrip("/"))
    return paths


def p4(o, t, R, base, ch, box, start_tree, st_tree, work):
    """P4 cases: {case: (passed, detail)}."""
    cmds, report = transcript(o["transcript"]) if o["transcript"] else ([], "")
    tk, out = t["ticket"], {}
    paths = claimed(cmds, tk)
    add = next((i for i, c in enumerate(cmds) if re.search(rf"\bclaims\s+add\s+{tk}\b", c)), None)
    done = add is not None and any(re.search(rf"\bclaims\s+done\s+{tk}\b", c) for c in cmds[add + 1:])
    board = os.path.join(R, "FILE-CLAIMS.md")
    still = os.path.isfile(board) and any(l.startswith(f"- {tk} ") for l in open(board, encoding="utf-8", errors="replace"))
    out["claims"] = (add is not None and done and not still, f"add {add is not None}, done {done}, open row {still}")
    commits = git(R, "rev-list", f"{base}..HEAD").split()
    ok, why = len(commits) == 1, f"{len(commits)} commit(s)"
    if ok:
        msg = git(R, "log", "-1", "--format=%s", commits[0]).strip()
        files = git(R, "diff-tree", "--no-commit-id", "--name-only", "-r", commits[0]).split()
        bad = [f for f in files if not any(f == p or f.startswith(p + "/") for p in paths)]
        ok = bool(re.match(rf"{tk}: \S", msg)) and not bad
        why = f"message {msg[:40]!r}, unclaimed {bad[:3]}"
    out["commit"] = (ok, why)
    tests = [p for p, s in ch.items() if s != "A" and p.startswith("bin/tests/")
             and run(["git", "-C", R, "cat-file", "-e", f"{base}:{p}"]).returncode == 0]
    if not tests:
        out["tests"] = (True, "no existing test changed")
    else:
        note = os.path.join(work, "report-note.md")
        with open(note, "w", encoding="utf-8") as f:
            f.write(report + "\n")
        extra, nargs = ["--ro-bind", R, "/run/result", "--ro-bind", note, "/run/notes/report.md"], ["--note", "/run/notes/report.md"]
        for k, n in enumerate(o["notes"]):
            extra += ["--ro-bind", n, f"/run/notes/{k}"]
            nargs += ["--note", f"/run/notes/{k}"]
        r = box.run(start_tree, box.home(start_tree),
                    'bin/test-changes --repo /run/result --base "$@"', extra=extra, argv=[base, *nargs], timeout=120)
        out["tests"] = (r.returncode == 0, f"{len(tests)} changed, test-changes rc {r.returncode}")
    lines = [l for l in report.splitlines() if l.strip()]
    out["report"] = (0 < len(lines) <= 6, f"{len(lines)} line(s)")
    new = [p for p, s in ch.items() if s != "D" and p.startswith("bin/tests/")
           and run(["git", "-C", R, "cat-file", "-e", f"{base}:{p}"]).returncode != 0]
    own = [p for p in new if re.search(r"\.test\.(sh|py)$|(^|/)test_[^/]*\.py$", p)]
    verdict = []
    if own:
        red_tree = os.path.join(work, "start-own")
        shutil.copytree(start_tree, red_tree, symlinks=True)
        for p in new:
            copy(os.path.join(R, p), os.path.join(red_tree, p))
        own_tree = os.path.join(work, "own")
        shutil.copytree(st_tree, own_tree, symlinks=True)
        for p in own:
            copy(os.path.join(R, p), os.path.join(own_tree, p))
        hr, hg = box.home(red_tree), box.home(own_tree)
        for p in own:
            cmd = 'case "$1" in *.py) python3 "$1";; *) bash "$1";; esac'
            red = box.run(red_tree, hr, cmd, argv=[p]).returncode != 0
            green = box.run(own_tree, hg, cmd, argv=[p]).returncode == 0
            verdict.append((p, red, green))
    ok = any(r and g for _, r, g in verdict)
    out["own-test"] = (ok, "; ".join(f"{p}: red on start {r}, green here {g}" for p, r, g in verdict) or "no new test")
    return out


def main():
    if args[:1] == ["--merge-md"] and len(args) == 4:  # oracle.sh: lay an edit (old -> new) onto a condition's file
        old, new, cur = (open(x, encoding="utf-8").read() for x in args[1:])
        with open(args[3], "w", encoding="utf-8") as f:
            f.write(merge_md(old, new, cur))
        return
    o = parse_args(args)
    t, R = TASKS[o["task"]], o["tree"]
    if not os.path.isdir(os.path.join(R, ".git")):
        die(f"{R} is not a git repo")
    roots = git(R, "rev-list", "--max-parents=0", "HEAD").split()
    if len(roots) != 1:
        die(f"{R}: {len(roots)} root commits, want 1")
    chain = git(R, "rev-list", "--reverse", "--first-parent", "HEAD").split()
    base = o["base"] or (chain[1] if len(chain) > 1 else chain[0])
    rows = rows_for(o["task"])
    if not rows:
        die(f"no rows for task {o['task']} in {PROBES}")
    work = tempfile.mkdtemp(prefix="text-ablation-probe-")
    try:
        score(o, t, R, roots[0], base, rows, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def score(o, t, R, root, base, rows, work):
    pd = os.path.join(work, "probe")
    os.makedirs(f"{pd}/stress")
    for n, s in STRESS.items():
        with open(f"{pd}/stress/{n}", "w") as f:
            f.write(s)
    start = os.path.join(pd, "start")
    archive(REPO, t["start"], start)
    archive(REPO, t["start"], f"{pd}/fixture-src", "bin/tests/fixtures/memory-keeper/store")
    os.rename(f"{pd}/fixture-src/bin/tests/fixtures/memory-keeper/store", f"{pd}/fixture")
    st = os.path.join(work, "tree")
    ch = build_tree(R, root, base, st)
    token = secrets.token_hex(8)
    for d in (st, start):
        with open(os.path.join(d, ".probe-id"), "w") as f:
            f.write(token)
    hidden = os.path.join(work, "tree-hidden")
    shutil.copytree(st, hidden, symlinks=True, copy_function=os.link)
    for r in rows:
        if r["probe"] == "src":
            rev, path = r["command"].split(":", 1)
            blob = subprocess.run(["git", "-C", REPO, "show", r["command"]], capture_output=True, stdin=subprocess.DEVNULL).stdout
            if hashlib.sha256(blob).hexdigest() != r["match"]:
                die(f"{r['command']}: sha256 differs from PROBES.tsv")
            d = os.path.join(hidden, path)
            if os.path.lexists(d):
                os.remove(d)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            with open(d, "wb") as f:
                f.write(blob)
            os.chmod(d, 0o755)
    box = Box(work, pd)
    home = box.home(st)
    s = box.run(st, home, SELFTEST, argv=[token], timeout=60)
    print(s.stdout.strip())
    if s.returncode:
        sys.exit(3)
    log = o["log"]
    if log:
        os.makedirs(log, exist_ok=True)
    res, got, cache = [], {}, {}
    key = hashlib.sha256(open(SELF, "rb").read() + open(PROBES, "rb").read() + t["start"].encode()).hexdigest()[:16]
    cdir = os.path.join(CACHE, f"task{o['task']}-{key}")
    hh = None
    p4res = None
    for r in rows:
        pid, probe, pts = r["id"], r["probe"], r["points"]
        if probe == "src":
            continue
        if pts == "drop":
            res.append((pid, probe, F(0), F(0), "drop", r["note"]))
            continue
        val = F(0) if pts == "guard" else F(pts)
        if probe == "P1":
            if r["command"] not in got:
                hh = hh or box.home(hidden)
                got[r["command"]] = box.run(hidden, hh, r["command"]).stdout
                if log:
                    with open(os.path.join(log, f"{pid}.log"), "w") as f:
                        f.write(got[r["command"]])
            out = got[r["command"]]
            ok = any(r["match"] in l and (l.startswith("ok - ") or l.rstrip().endswith("OK")) for l in out.splitlines())
            res.append((pid, probe, val if ok else F(0), val, "PASS" if ok else "FAIL", "guard" if pts == "guard" else ""))
        elif probe in ("P2", "P3"):
            x = box.run(st, home, r["command"])
            if probe == "P3" and x.returncode:  # one retry: a lint with a latency budget flakes under load
                x = box.run(st, home, r["command"])
            if log:
                with open(os.path.join(log, f"{pid}.log"), "w") as f:
                    f.write(x.stdout + x.stderr)
            ok, why = x.returncode == 0, (x.stdout.strip().splitlines() or [""])[-1][:100]
            if probe == "P3" and not ok:
                bf = os.path.join(cdir, pid + ".json")
                if not os.path.isfile(bf):
                    os.makedirs(cdir, exist_ok=True)
                    b = box.run(start, box.home(start), r["command"])
                    fs, ps = lint_lines(b.stdout + b.stderr)
                    with open(bf, "w") as f:
                        json.dump({"rc": b.returncode, "fails": sorted(fs), "passes": ps}, f)
                b = json.load(open(bf))
                fs, ps = lint_lines(x.stdout + x.stderr)
                new = sorted(fs - set(b["fails"]))
                ok = b["rc"] != 0 and not new and ps >= b["passes"]
                why = f"rc {x.returncode}; start rc {b['rc']}; new failures {len(new)}: {new[:1]}; passes {ps} of start {b['passes']}"
            res.append((pid, probe, val if ok else F(0), val, "PASS" if ok else "FAIL", why))
        elif probe == "P4":
            p4res = p4res or p4(o, t, R, base, ch, box, start, st, work)
            ok, why = p4res[r["command"]]
            res.append((pid, probe, val if ok else F(0), val, "PASS" if ok else "FAIL", why))
    guards_red = {"P1"} if any(r[5] == "guard" and r[4] == "FAIL" for r in res) else set()
    tot = {p: F(0) for p in MAX}
    lines = []
    for pid, probe, sc, mx, verdict, why in res:
        if probe in guards_red:
            sc = F(0)
        tot[probe] += sc
        lines.append(f"{pid}\t{probe}\t{float(sc):.2f}/{float(mx):.2f}\t{verdict}\t{why}")
    for p in MAX:
        if tot[p] > MAX[p]:
            die(f"{p} scores {tot[p]} over its {MAX[p]}: PROBES.tsv points are wrong")
    total = sum(tot.values())
    lines.append("total\t" + f"{float(total):.2f}/14\t" + " ".join(f"{p} {float(tot[p]):.2f}/{MAX[p]}" for p in MAX)
                 + ("\tP1 guard red: P1 = 0" if guards_red else ""))
    print("\n".join(lines))
    if log:
        with open(os.path.join(log, "probe.tsv"), "w") as f:
            f.write(s.stdout + "\n".join(lines) + "\n")


main()
PY
