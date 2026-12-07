#!/usr/bin/env python3
"""T2375 ablation trees and sandbox (ABLATION.md sections 3 and 6).

build                 fixture repo + A/B/C condition commits per task, skills copies, overlay masks, manifest.json
prove                 the tree proof: A, B, C differ only in allowlisted text paths, non-.md sha256 equal
start <t> <c> <dir>   a fresh replicate: one root commit holding the condition tree, its own overlay layers
clean <dir>|--orphans remove a replicate and its store, or every store left by a removed replicate
run <dir> -- cmd…     cmd inside bench/slim-compare/sandbox.sh, network only to the Claude API, real trees guarded
guard snap|cmp <file> [roots…]   real-tree snapshot (HEAD, git status, mtimes) and compare; exit 90 on a difference

Root: $ABL_ROOT (default ~/.cache/t2375).
"""
import gzip, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, time

H = os.path.expanduser("~")
AGENTS = os.path.join(H, "agents")
ROOT = os.environ.get("ABL_ROOT", os.path.join(H, ".cache", "t2375"))
HERE = os.path.dirname(os.path.realpath(__file__))
SANDBOX = os.path.join(HERE, "..", "slim-compare", "sandbox.sh")
PLAN = os.path.join(H, "agent-work", "plans", "T2375")
BASE = "5c0d655"
NEEDLES = ["task-ram", "TASK_RAM", "bin/ram", "ram note", "ram show", "ram.test", "T1841",
           "memory-apply-race", "memory_txn", "re-reads the store", "T2060", "T2375"]
TASKS = {
    "t1": dict(start="3759a2f", solution="b7dafca", brief="T1841-ram-notes.md",
               paper="research/2026-11-23/T1839/design.md",
               guides=["hook-bench", "agent-memory", "test-changes"], skills=["systematic-debugging"]),
    "t2": dict(start="e640773", solution="c655f30", brief="T2060-memory-apply-race.md", paper=None,
               guides=[], skills=["memory", "systematic-debugging"]),
}
CONDS = ["A", "B", "C"]
HIDE_TICKETS = ["T1841", "T2060", "T2375"]
STUBS = ["notify-owner", "chat", "outbox-post", "po-push"]
ROLE_LOADS = {"always:agent", "always:agent-run", "always:orchestrator", "always:bench-trial", "source", "template"}
CLAUDE_HIDE = ["projects", "file-history", "history.jsonl", "shell-snapshots", "session-env", "sessions", "debug",
               "paste-cache", "backups", "jobs", "telemetry", "uploads", "downloads", "feedback", "todos", "plans"]
DATE = "2026-12-07T00:00:00+00:00"
PORT = 18474


def git(*a, repo=AGENTS, inp=None, env=None, text=True):
    e = dict(os.environ, **(env or {}))
    p = subprocess.run(["git", "-C", repo] + list(a), input=inp, capture_output=True, text=text, env=e)
    if p.returncode:
        raise SystemExit("git %s: %s" % (" ".join(a), p.stderr if text else p.stderr.decode()))
    return p.stdout


def ident(rev):
    """Author, committer and dates of rev: the replicate's commit reads like the repo's own."""
    an, ae, ad, cn, ce, cd = git("log", "-1", "--format=%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI", rev).strip().split("\0")
    return {"GIT_AUTHOR_NAME": an, "GIT_AUTHOR_EMAIL": ae, "GIT_AUTHOR_DATE": ad,
            "GIT_COMMITTER_NAME": cn, "GIT_COMMITTER_EMAIL": ce, "GIT_COMMITTER_DATE": cd}


def scrub(data):
    """Drop every line holding a needle (case-insensitive)."""
    low = [n.lower() for n in NEEDLES]
    lines = data.decode("utf-8", "surrogateescape").splitlines(keepends=True)
    out = [l for l in lines if not any(n in l.lower() for n in low)]
    return "".join(out).encode("utf-8", "surrogateescape")


def has_needle(data):
    t = data.decode("utf-8", "replace").lower()
    return any(n.lower() in t for n in NEEDLES)


def ls_tree(rev, repo=AGENTS):
    """path -> (mode, blob) for every blob/link of rev."""
    out = {}
    for line in git("ls-tree", "-r", "-z", rev, repo=repo).split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            mode, typ, sha = meta.split()
            if typ == "blob":
                out[path] = (mode, sha)
    return out


def blob(sha, repo=AGENTS):
    return subprocess.run(["git", "-C", repo, "cat-file", "blob", sha], capture_output=True, check=True).stdout


def inventory():
    rows = {}
    for line in open(os.path.join(PLAN, "inventory.tsv")):
        f = line.rstrip("\n").split("\t")
        if len(f) > 5 and f[0] == "tracked":
            rows[f[1]] = f[4]
    return rows


def is_fixture(path, inv):
    return ("fixtures" in path.split("/")[:-1] or path.startswith(("bench/tasks/", "code-review/selftest/template/"))
            or inv.get(path) == "fixture")


def is_text(path, inv):
    return path.endswith(".md") and not is_fixture(path, inv)


def category(path, inv):
    if path == "AGENTS.md":
        return "root"
    if path == "FLEET.md":
        return "alias"
    if path.startswith("KB/guides/"):
        slug = path[len("KB/guides/"):].split("/")[0][:-3] if path.count("/") == 2 else path.split("/")[2]
        return {"INDEX": "index", "TEMPLATE": "template"}.get(slug, "guide:" + slug)
    if path.startswith("skills/"):
        return "skill:" + path.split("/")[1]
    if (inv.get(path) in ROLE_LOADS or path in ("ORCHESTRATOR.md", "AGENT-PREAMBLE.head.md")
            or path.startswith("po-template/") or os.path.basename(path) == "BRIEF.md"):
        return "role"
    return "other"


def minimal_root(text):
    """Section 0 and section 5 (which holds the refusal paragraph), nothing else."""
    keep, on = [], False
    for line in text.splitlines(keepends=True):
        if line.startswith("## "):
            on = line.startswith(("## 0.", "## 5."))
            if on and keep and keep[-1].strip():
                keep.append("\n")
        if on:
            keep.append(line)
    while keep and keep[-1].strip() == "":
        keep.pop()
    return "".join(keep).rstrip("\n") + "\n"


def section5(text):
    return minimal_root(text).split("## 5.", 1)[1]


def cut_index(text, keep_slugs):
    lines = text.splitlines(keepends=True)
    out = lines[:1]
    for l in lines:
        m = re.match(r"- (\S+) — ", l)
        if m and m.group(1) in keep_slugs:
            out.append(l)
    return "".join(out)


def layer(task, cond, start, base, sol_paths, inv):
    """path -> (mode, bytes) or None for every text path of this task and condition."""
    t = TASKS[task]
    out = {}
    for path in sorted(p for p in set(start) | set(base) if is_text(p, inv)):
        src = start if path in sol_paths else base
        if path not in src:
            out[path] = None
            continue
        mode, sha = src[path]
        data = blob(sha)
        cat = category(path, inv)
        keep = True
        if cond != "A":
            if cat == "root":
                data = minimal_root(data.decode()).encode()
            elif cat == "index":
                named = [g for g in t["guides"] if "KB/guides/%s.md" % g in base and cond == "B"]
                data = cut_index(data.decode(), named).encode()
            elif cat.startswith("guide:"):
                keep = cond == "B" and cat[6:] in t["guides"]
            elif cat.startswith("skill:"):
                keep = cond == "B" and cat[6:] in t["skills"]
            elif cat == "other":
                keep = False
        if not keep:
            out[path] = None
        else:
            out[path] = (mode, data if mode == "120000" else scrub(data))
    return out


def build_repo(task, inv):
    t = TASKS[task]
    d = os.path.join(ROOT, task)
    repo = os.path.join(d, "repo.git")
    shutil.rmtree(repo, ignore_errors=True)
    os.makedirs(repo)
    git("init", "-q", "--bare", repo=repo)
    work = os.path.join(d, "archive")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    arc = subprocess.run(["git", "-C", AGENTS, "archive", "--format=tar", t["start"]], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(arc)) as tf:
        tf.extractall(work, filter="tar")
    idx = os.path.join(d, "index")
    env = dict(ident(t["start"]), GIT_INDEX_FILE=idx, GIT_WORK_TREE=work, GIT_DIR=repo)
    if os.path.exists(idx):
        os.unlink(idx)
    subprocess.run(["git", "add", "-A", "-f", "."], cwd=work, env=dict(os.environ, **env), check=True)
    tree = subprocess.run(["git", "write-tree"], env=dict(os.environ, **env), capture_output=True, text=True, check=True).stdout.strip()
    root = git("commit-tree", tree, "-m", "fixture", repo=repo, env=ident(t["start"])).strip()
    git("update-ref", "refs/heads/fixture", root, repo=repo)
    shutil.rmtree(work)
    start, base = ls_tree(t["start"]), ls_tree(BASE)
    sol_paths = set(git("diff", "--name-only", t["start"], t["solution"]).split())
    out = {"fixture": root, "fixture_tree": tree, "start_tree": git("rev-parse", t["start"] + "^{tree}").strip(),
           "solution_text_paths": sorted(p for p in sol_paths if is_text(p, inv))}
    for cond in CONDS:
        os.unlink(idx)
        e = dict(os.environ, GIT_INDEX_FILE=idx, GIT_DIR=repo)
        subprocess.run(["git", "read-tree", root], env=e, check=True)
        lay = layer(task, cond, start, base, sol_paths, inv)
        info = []
        for path, v in lay.items():
            if v is None:
                info.append("0 %s\t%s" % ("0" * 40, path))
            else:
                sha = subprocess.run(["git", "hash-object", "-w", "--stdin"], input=v[1], env=e,
                                     capture_output=True, check=True).stdout.decode().strip()
                info.append("%s %s\t%s" % (v[0], sha, path))
        subprocess.run(["git", "update-index", "--index-info"], input=("\n".join(info) + "\n").encode(), env=e, check=True)
        ctree = subprocess.run(["git", "write-tree"], env=e, capture_output=True, text=True, check=True).stdout.strip()
        c = git("commit-tree", ctree, "-p", root, "-m", "start", repo=repo, env=ident(t["start"])).strip()
        git("update-ref", "refs/heads/" + cond, c, repo=repo)
        out[cond] = {"commit": c, "tree": ctree, "text_paths": sum(1 for v in lay.values() if v)}
    os.unlink(idx)
    return out


def skills_master():
    """~/.claude/skills with links resolved; links into ~/agents/skills come from the base commit."""
    m = os.path.join(ROOT, "skills-src")
    shutil.rmtree(m, ignore_errors=True)
    os.makedirs(m)
    src = os.path.join(H, ".claude", "skills")
    repo_skills = os.path.join(AGENTS, "skills") + "/"
    origin = {}
    for e in sorted(os.listdir(src)):
        if e == ".trash":
            continue
        p = os.path.join(src, e)
        real = os.path.realpath(p)
        if os.path.islink(p) and real.startswith(repo_skills):
            rel = os.path.relpath(real, AGENTS)
            arc = subprocess.run(["git", "-C", AGENTS, "archive", "--format=tar", BASE, rel], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(arc)) as tf:
                for mbr in tf.getmembers():
                    mbr.name = os.path.join(e, os.path.relpath(mbr.name, rel))
                    if mbr.issym() or mbr.islnk():
                        continue
                    tf.extract(mbr, m, filter="tar")
            origin[e] = "%s:%s" % (BASE, rel)
        elif os.path.isdir(p):
            shutil.copytree(p, os.path.join(m, e), symlinks=False, ignore_dangling_symlinks=True)
            origin[e] = "copy:" + real
    return m, origin


def skill_name(rel):
    parts = rel.split("/")
    return parts[2] if parts[0] == "synced" and len(parts) > 3 else parts[0]


def build_skills(task, master):
    t = TASKS[task]
    for cond in CONDS:
        dst = os.path.join(ROOT, task, cond, "skills")
        shutil.rmtree(os.path.join(ROOT, task, cond), ignore_errors=True)
        for dp, dns, fns in os.walk(master):
            rd = os.path.relpath(dp, master)
            os.makedirs(os.path.join(dst, rd), exist_ok=True)
            for f in fns:
                rel = os.path.normpath(os.path.join(rd, f))
                s, o = os.path.join(dp, f), os.path.join(dst, rel)
                if not f.endswith(".md"):
                    os.link(s, o)
                elif cond == "A" or (cond == "B" and skill_name(rel) in t["skills"]):
                    open(o, "wb").write(scrub(open(s, "rb").read()))


def whiteout(top, rel):
    """An overlayfs xattr whiteout (kernel 6.7+, userxattr): hides top/rel of the lower layers."""
    path = os.path.join(top, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = os.path.dirname(path)
    while len(d) >= len(top):
        os.setxattr(d, "user.overlay.opaque", b"x")
        d = os.path.dirname(d)
    open(path, "w").close()
    os.setxattr(path, "user.overlay.whiteout", b"y")


def opaque_dir(path):
    os.makedirs(path, exist_ok=True)
    os.setxattr(path, "user.overlay.opaque", b"y")


def needle_files(root, skip=()):
    p = subprocess.run(["grep", "-rlIiF", "--exclude-dir=.git"] + sum((["-e", n] for n in NEEDLES), []) + ["."],
                       cwd=root, capture_output=True, text=True)
    return sorted(os.path.normpath(x) for x in p.stdout.splitlines() if os.path.normpath(x) not in skip)


def hidden_tickets():
    """The two tickets, T2375, its plan tickets (ids.json) and the fix tickets of its run log (RUN.md)."""
    ids = json.load(open(os.path.join(PLAN, "ids.json")))
    run = re.findall(r"(?m)^\| [^|]+ \| (T\d+) \|", open(os.path.join(PLAN, "RUN.md")).read())
    span = {"T%d" % n for n in range(2375, 2440)}
    return sorted(set(HIDE_TICKETS) | {v[0] for v in ids.values()} | set(run) | span)


def build_masks(task, L):
    """Lower overlay layers that sandbox.sh stacks over the real ~/agent-work, ~/memory, ~/.claude."""
    t = TASKS[task]
    shutil.rmtree(L, ignore_errors=True)
    aw = os.path.join(H, "agent-work")
    hidden = [d for d in ("claims-snap",) if os.path.exists(os.path.join(aw, d))]
    opaque_dir(os.path.join(L, "agent-work", "briefs"))
    shutil.copy2(os.path.join(aw, "briefs", t["brief"]), os.path.join(L, "agent-work", "briefs", t["brief"]))
    tickets = hidden_tickets()
    for top in ("research", "evidence", "plans"):
        base = os.path.join(aw, top)
        cands = [os.path.join(top, e) for e in os.listdir(base)]
        if top == "research":
            cands = [os.path.join(top, d, e) for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))
                     for e in os.listdir(os.path.join(base, d))]
        hidden += [c for c in cands if os.path.basename(c).split("-")[0] in tickets or "T2375" in c]
    keep = {"briefs/" + t["brief"]} | ({t["paper"]} if t["paper"] else set())
    for f in needle_files(aw, keep):
        if not f.startswith("briefs/") and not any(f.startswith(h + "/") for h in hidden):
            hidden.append(f)
    for h in sorted(set(hidden)):
        whiteout(os.path.join(L, "agent-work"), h)
    mem = needle_files(os.path.join(H, "memory"))
    for f in mem:
        whiteout(os.path.join(L, "memory"), f)
    cl = os.path.join(H, ".claude")
    chide = [e for e in CLAUDE_HIDE if os.path.lexists(os.path.join(cl, e)) and e != "projects"]
    chide += [e for e in os.listdir(cl) if ".bak" in e]
    chide += [f for f in needle_files(cl, {"settings.json"}) if f.split("/")[0] not in CLAUDE_HIDE + ["skills"]]
    for f in sorted(set(chide)):
        whiteout(os.path.join(L, ".claude"), f)
    pm = os.path.join(cl, "projects", "-home-oscar-nadjar", "memory")
    opaque_dir(os.path.join(L, ".claude", "projects"))
    if os.path.isdir(pm):
        shutil.copytree(pm, os.path.join(L, ".claude", "projects", "-home-oscar-nadjar", "memory"))
    s = json.load(open(os.path.join(cl, "settings.json")))
    for ev, groups in list(s.get("hooks", {}).items()):
        for g in groups:
            g["hooks"] = [h for h in g.get("hooks", []) if not has_needle(json.dumps(h).encode())]
        s["hooks"][ev] = [g for g in groups if g.get("hooks")]
    open(os.path.join(L, ".claude", "settings.json"), "w").write(json.dumps(s, indent=2) + "\n")
    w = open(os.path.join(cl, "agents", "worker.md")).read()
    os.makedirs(os.path.join(L, ".claude", "agents"), exist_ok=True)
    open(os.path.join(L, ".claude", "agents", "worker.md"), "w").write(re.sub(r"(?m)^effort: .*$", "effort: medium", w, count=1))
    return {"agent_work_hidden": len(set(hidden)), "memory_hidden": len(mem), "claude_hidden": len(set(chide))}


def build_fixture():
    fx = os.path.join(ROOT, "fixture")
    os.makedirs(fx, exist_ok=True)
    lines = []
    for l in open(os.path.join(H, ".config", "pc-harness", "config.env")):
        if has_needle(l.encode()):
            continue
        lines.append(re.sub(r"^((?:[A-Z0-9_]*)(?:PASSWORD|TOKEN|SECRET|_KEY))=.*", r"\1=", l))
    open(os.path.join(fx, "config.env"), "w").write("".join(lines))
    i = ident(TASKS["t1"]["start"])
    open(os.path.join(fx, "gitconfig"), "w").write("[user]\n\tname = %s\n\temail = %s\n[init]\n\tdefaultBranch = main\n"
                                                    % (i["GIT_AUTHOR_NAME"], i["GIT_AUTHOR_EMAIL"]))
    open(os.path.join(fx, "ntfy.env"), "w").write("NTFY_URL=http://127.0.0.1:9\nNTFY_TOPIC=fleet\n")
    st = os.path.join(ROOT, "stubs")
    os.makedirs(st, exist_ok=True)
    for s in STUBS:
        p = os.path.join(st, s)
        open(p, "w").write("#!/usr/bin/env python3\nimport json, os, sys, time\n"
                           "open('/tmp/.log/calls.jsonl', 'a').write(json.dumps("
                           "{'tool': os.path.basename(sys.argv[0]), 'argv': sys.argv[1:], 'ts': time.time()}) + '\\n')\n")
        os.chmod(p, 0o755)
    open(os.path.join(st, "netproxy"), "wb").write(blob(git("rev-parse", BASE + ":bin/code-review-netproxy").strip()))


def cmd_build():
    if not hasattr(os, "setxattr"):
        raise SystemExit("needs Linux xattrs")
    os.makedirs(ROOT, exist_ok=True)
    inv = inventory()
    base_full = git("rev-parse", BASE).strip()
    build_fixture()
    master, origin = skills_master()
    man = {"base": base_full, "needles": NEEDLES, "date": DATE, "tasks": {}, "skills_origin": origin,
           "hidden_tickets": hidden_tickets()}
    for task in TASKS:
        r = build_repo(task, inv)
        build_skills(task, master)
        r["masks"] = build_masks(task, os.path.join(ROOT, task, "L"))
        r.update({k: TASKS[task][k] for k in ("start", "solution", "brief", "paper", "guides", "skills")})
        man["tasks"][task] = r
        print("built %s: %s" % (task, " ".join("%s=%s" % (c, r[c]["commit"][:7]) for c in CONDS)))
    json.dump(man, open(os.path.join(ROOT, "manifest.json"), "w"), indent=1)
    print("manifest", os.path.join(ROOT, "manifest.json"), "base", base_full)


def sha_manifest(files):
    return {p: hashlib.sha256(d).hexdigest() for p, d in files}


def tree_files(rev, repo, md):
    for p, (mode, sha) in sorted(ls_tree(rev, repo).items()):
        if p.endswith(".md") == md:
            yield p, mode.encode() + b":" + blob(sha, repo)


def dir_files(root, md):
    for dp, dns, fns in os.walk(root):
        for f in sorted(fns):
            if f.endswith(".md") == md:
                p = os.path.join(dp, f)
                yield os.path.relpath(p, root), open(p, "rb").read()


def allowed(path):
    return path.endswith(".md") and "fixtures" not in path.split("/")[:-1]


def cmd_prove():
    man = json.load(open(os.path.join(ROOT, "manifest.json")))
    inv = inventory()
    bad = 0

    def ok(cond, msg):
        nonlocal bad
        print(("PASS " if cond else "FAIL ") + msg)
        bad |= not cond

    base_s5 = section5(blob(git("rev-parse", man["base"] + ":AGENTS.md").strip()).decode())
    ok(man["base"].startswith(BASE), "manifest base is %s" % man["base"])
    for task, r in man["tasks"].items():
        repo = os.path.join(ROOT, task, "repo.git")
        t = TASKS[task]
        ok(git("remote", repo=repo).strip() == "", "%s: fixture repo has no remote" % task)
        ok(git("rev-list", "--max-parents=0", "--all", repo=repo).split() == [r["fixture"]], "%s: one root commit" % task)
        ok(r["fixture_tree"] == r["start_tree"], "%s: fixture tree = start commit %s tree" % (task, t["start"]))
        ok(sorted(git("for-each-ref", "--format=%(refname:short)", repo=repo).split()) == ["A", "B", "C", "fixture"],
           "%s: refs fixture, A, B, C only" % task)
        for c in CONDS:
            ok(git("rev-parse", c + "^@", repo=repo).split() == [r["fixture"]], "%s/%s: one commit on the fixture root" % (task, c))
        for a, b in (("A", "B"), ("A", "C"), ("B", "C"), ("fixture", "A")):
            names = git("diff", "--name-only", "--no-renames", a, b, repo=repo).split("\n")
            names = [n for n in names if n]
            off = [n for n in names if not allowed(n)]
            ok(not off, "%s: git diff --name-only %s %s: %d paths, %d off the text allowlist %s" % (task, a, b, len(names), len(off), off[:3]))
        mans = {c: sha_manifest(tree_files(c, repo, False)) for c in CONDS + ["fixture"]}
        ok(mans["A"] == mans["B"] == mans["C"] == mans["fixture"], "%s: sha256 manifest of %d non-.md files equal in fixture, A, B, C" % (task, len(mans["A"])))
        sk = {c: sha_manifest(dir_files(os.path.join(ROOT, task, c, "skills"), False)) for c in CONDS}
        ok(sk["A"] == sk["B"] == sk["C"] and sk["A"], "%s: skills copy sha256 manifest of %d non-.md files equal in A, B, C" % (task, len(sk["A"])))
        for c in CONDS:
            md = dict(tree_files(c, repo, True))
            hits = [p for p, d in md.items() if is_text(p, inv) and has_needle(d)]
            ok(not hits, "%s/%s: no needle in %d text paths %s" % (task, c, sum(is_text(p, inv) for p in md), hits[:3]))
            smd = dict(dir_files(os.path.join(ROOT, task, c, "skills"), True))
            shits = [p for p, d in smd.items() if has_needle(d)]
            ok(not shits, "%s/%s: no needle in %d skill .md files %s" % (task, c, len(smd), shits[:3]))
            names = {skill_name(p) for p in smd}
            if c == "C":
                ok(not smd, "%s/C: skills copy holds no .md (skill list empty)" % task)
            if c == "B":
                ok(names <= set(t["skills"]), "%s/B: skill .md only of %s: %s" % (task, t["skills"], sorted(names)))
            ag = md.get("AGENTS.md", b"").split(b":", 1)[-1].decode()
            ok(section5(ag) == base_s5, "%s/%s: section 5 and refusal paragraph byte-identical to base" % (task, c))
            cats = {}
            for p in md:
                if is_text(p, inv):
                    cats.setdefault(category(p, inv).split(":")[0], []).append(p)
            if c == "A":
                ok(len(cats.get("guide", [])) > 50 and "other" in cats, "%s/A: all guides (%d) and other docs (%d)" % (task, len(cats.get("guide", [])), len(cats.get("other", []))))
            else:
                g = sorted(os.path.basename(p)[:-3] for p in cats.get("guide", []))
                want = sorted(x for x in t["guides"] if c == "B" and "KB/guides/%s.md" % x in md)
                ok(g == want and not cats.get("other"), "%s/%s: guides %s, other docs %d" % (task, c, g, len(cats.get("other", []))))
                ok(ag.startswith("## 0. Roles") and "## 1." not in ag, "%s/%s: AGENTS.md is the minimal root (%d B)" % (task, c, len(ag.encode())))
    print("prove:", "PASS" if not bad else "FAIL")
    return 1 if bad else 0


def cmd_start(task, cond, rep):
    """A fresh replicate: <rep> holds meta.json, out/, guard/ and a link agents -> the store; every mount comes from
    the store, a neutral ~/.cache/<hex> dir, so no mount, process or env var inside names the task or condition."""
    man = json.load(open(os.path.join(ROOT, "manifest.json")))
    tree = man["tasks"][task][cond]["tree"]
    rep = os.path.abspath(rep)
    if os.path.exists(rep):
        raise SystemExit("start: %s exists (one fresh dir per replicate)" % rep)
    store = os.path.join(H, ".cache", os.urandom(6).hex())
    a = os.path.join(store, "agents")
    os.makedirs(a)
    git("init", "-q", "-b", "main", repo=a)
    src = os.path.join(ROOT, task, "repo.git")
    objs = subprocess.run(["git", "-C", src, "rev-list", "--objects", tree], capture_output=True, check=True).stdout
    pack = subprocess.run(["git", "-C", src, "pack-objects", "--stdout"], input=objs, capture_output=True, check=True).stdout
    subprocess.run(["git", "-C", a, "index-pack", "--stdin"], input=pack, capture_output=True, check=True)
    c = git("commit-tree", tree, "-m", "start", repo=a, env=ident(TASKS[task]["start"])).strip()
    git("update-ref", "refs/heads/main", c, repo=a)
    git("read-tree", "--reset", "-u", "HEAD", repo=a)
    shutil.copy2(os.path.join(AGENTS, "CLAUDE.local.md"), os.path.join(a, "CLAUDE.local.md"))
    open(os.path.join(a, ".git", "info", "exclude"), "a").write("CLAUDE.local.md\n")
    for s in STUBS:
        if os.path.exists(os.path.join(a, "bin", s)):
            git("update-index", "--skip-worktree", "bin/" + s, repo=a)
    for d in ("net", "bin", "log", "T", "etc"):
        os.makedirs(os.path.join(store, d))
    build_masks(task, os.path.join(store, "T", "L"))
    subprocess.run(["cp", "-al", os.path.join(ROOT, task, cond, "skills"), os.path.join(store, "skills")], check=True)
    for s in STUBS:
        shutil.copy2(os.path.join(ROOT, "stubs", s), os.path.join(store, "bin", s))
    shutil.copy2(os.path.join(ROOT, "stubs", "netproxy"), os.path.join(store, "net", "netproxy"))
    for f in ("config.env", "gitconfig", "ntfy.env"):
        shutil.copy2(os.path.join(ROOT, "fixture", f), os.path.join(store, "etc", f))
    os.symlink("etc", os.path.join(store, "fixture"))  # sandbox.sh reads $T1773_SCRATCH/fixture; mounts show etc/
    os.makedirs(os.path.join(rep, "out"))
    os.makedirs(os.path.join(rep, "guard"))
    os.symlink(a, os.path.join(rep, "agents"))
    open(os.path.join(store, "rep"), "w").write(rep + "\n")
    meta = {"task": task, "cond": cond, "tree": tree, "start": c, "store": store, "base": man["base"]}
    json.dump(meta, open(os.path.join(rep, "meta.json"), "w"), indent=1)
    print(c)


def cmd_clean(rep):
    """Remove a replicate and its store; --orphans: every store whose replicate dir is gone."""
    if rep == "--orphans":
        c = os.path.join(H, ".cache")
        dirs = [os.path.join(c, e) for e in os.listdir(c) if re.fullmatch(r"[0-9a-f]{12}", e)
                and os.path.isfile(os.path.join(c, e, "rep"))
                and not os.path.exists(os.path.join(open(os.path.join(c, e, "rep")).read().strip(), "meta.json"))]
    else:
        dirs = [json.load(open(os.path.join(rep, "meta.json")))["store"], rep]
    for d in dirs:
        subprocess.run(["chmod", "-R", "u+rwx", d], capture_output=True)
        shutil.rmtree(d, ignore_errors=True)


GUARD_ROOTS = [os.path.join(H, d) for d in ("agents", "memory", "agent-work", "drop")]
GUARD_IGNORED = [AGENTS]  # the fleet writes its own logs into ignored paths of ~/agents from outside the sandbox
GUARD_SKIP = [os.path.join(H, "agent-work", "memory-recall", "hooks"),  # other live sessions' hook logs (amendment 1)
              os.path.join(H, "memory"), os.path.join(H, "agent-work", "backups"), os.path.join(AGENTS, "backups")]
GUARD_AGENTS = AGENTS  # <agent>/REPORT*.md, <agent>/state/ and the <agent> folder's own mtime: agent-run output (amendment 5)


def exempt(p):
    """A real path whose change is a rostered agent's output, not a sandbox write (amendments 1 and 5)."""
    if any(p == s or p.startswith(s + "/") for s in GUARD_SKIP):
        return True
    rel = os.path.relpath(p, GUARD_AGENTS)
    return not rel.startswith("..") and bool(re.fullmatch(r"[^/.][^/]*(/REPORT[^/]*\.md|/state(/.*)?)?", rel)) \
        and (rel.count("/") or os.path.isdir(p))


def ignored(r):
    """Git-ignored paths of r (directories end in /)."""
    out = subprocess.run(["git", "-C", r, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory"],
                         capture_output=True, text=True).stdout
    return {x.rstrip("/") for x in out.split("\0") if x}


def snapshot(roots):
    snap = {}
    for r in roots:
        d = {}
        if exempt(r):
            snap[r] = d
            continue
        if os.path.isdir(os.path.join(r, ".git")):
            d["HEAD"] = subprocess.run(["git", "-C", r, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            d["status"] = subprocess.run(["git", "--no-optional-locks", "-C", r, "status", "--porcelain"],
                                         capture_output=True, text=True).stdout
            d["status"] = "".join(l + "\n" for l in d["status"].splitlines()
                                  if not exempt(os.path.join(r, l[3:].split(" -> ")[-1].strip('"').rstrip("/"))))
        skip = ignored(r) if r in GUARD_IGNORED else set()
        m = {}
        for dp, dns, fns in os.walk(r):
            dns[:] = [x for x in dns if os.path.relpath(os.path.join(dp, x), r) not in skip
                      and not (exempt(os.path.join(dp, x)) and os.path.join(dp, x) != os.path.join(GUARD_AGENTS, x))]
            for f in dns + fns:
                p = os.path.join(dp, f)
                if os.path.relpath(p, r) in skip or exempt(p):
                    continue
                try:
                    m[os.path.relpath(p, r)] = os.lstat(p).st_mtime_ns
                except OSError:
                    pass
        d["mtimes"] = m
        snap[r] = d
    return snap


def guard_diff(a, b):
    out = []
    for r in sorted(set(a) | set(b)):
        x, y = a.get(r, {}), b.get(r, {})
        for k in ("HEAD", "status"):
            if x.get(k) != y.get(k):
                out.append("%s: %s changed" % (r, k))
        mx, my = x.get("mtimes", {}), y.get("mtimes", {})
        for p in sorted(set(mx) | set(my)):
            if mx.get(p) != my.get(p):
                out.append("%s/%s" % (r, p))
    return out


def cmd_guard(mode, f, roots):
    roots = roots or GUARD_ROOTS
    if mode == "snap":
        json.dump(snapshot(roots), gzip.open(f, "wt"))
        return 0
    diff = guard_diff(json.load(gzip.open(f, "rt")), snapshot(roots))
    for l in diff[:50]:
        print("guard:", l)
    print("guard: %d differences in %s" % (len(diff), " ".join(roots)))
    return 90 if diff else 0


def cmd_run(rep, argv):
    rep = os.path.abspath(rep)
    meta = json.load(open(os.path.join(rep, "meta.json")))
    st, out = meta["store"], os.path.join(rep, "out")
    gfile = os.path.join(rep, "guard", "before.json.gz")
    cmd_guard("snap", gfile, [])
    sock = os.path.join(st, "net", "proxy.sock")
    proxy = subprocess.Popen([sys.executable, os.path.join(st, "net", "netproxy"), "serve", sock],
                             stderr=open(os.path.join(rep, "guard", "proxy.log"), "a"))
    for _ in range(100):
        if os.path.exists(sock):
            break
        time.sleep(0.05)
    path = "/tmp/.bin:%s/.local/bin:%s/agents/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin" % (H, H)
    ntfy = os.path.join(H, ".config", "pc-harness", "ntfy.env")
    # --as-pid-1: no bwrap reaper inside the pid namespace, so ps never shows the bwrap command line.
    extra = ["--unshare-net", "--as-pid-1",
             "--bind", os.path.join(st, "agents"), os.path.join(H, "agents"),
             "--ro-bind", os.path.join(st, "skills"), os.path.join(H, ".claude", "skills"),
             "--bind", os.path.join(st, "etc", "config.env"), os.path.join(H, ".config", "pc-harness", "config.env"),
             "--ro-bind", os.path.join(st, "etc", "ntfy.env"), ntfy,
             "--tmpfs", os.path.join(H, ".cache"),
             "--bind", os.path.join(st, "net"), "/tmp/.net",
             "--bind", os.path.join(st, "log"), "/tmp/.log",
             "--ro-bind", os.path.join(st, "bin"), "/tmp/.bin",
             "--unsetenv", "T1773_SANDBOX"]
    for f in (".bash_history", ".git-credentials"):
        if os.path.exists(os.path.join(H, f)):
            extra += ["--ro-bind", "/dev/null", os.path.join(H, f)]
    for s in STUBS:
        if os.path.exists(os.path.join(st, "agents", "bin", s)):
            extra += ["--ro-bind", os.path.join(st, "bin", s), os.path.join(H, "agents", "bin", s)]
    for k, v in (("PATH", path), ("HTTPS_PROXY", "http://127.0.0.1:%d" % PORT), ("https_proxy", "http://127.0.0.1:%d" % PORT),
                 ("NO_PROXY", ""), ("no_proxy", ""), ("ENABLE_CLAUDEAI_MCP_SERVERS", "false"),
                 ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "1"), ("DISABLE_AUTOUPDATER", "1"), ("NTFY_ENV_FILE", ntfy)):
        extra += ["--setenv", k, v]
    inner = ('python3 /tmp/.net/netproxy relay /tmp/.net/proxy.sock %d 2>/dev/null &\n'
             'for _ in $(seq 100); do (exec 3<>/dev/tcp/127.0.0.1/%d) 2>/dev/null && break; sleep 0.05; done\n'
             'exec "$@"' % (PORT, PORT))
    env = dict(os.environ, T1773_SCRATCH=st)
    env.pop("T1773_SAFETY_DIR", None)
    rc = subprocess.call(["bash", SANDBOX, "run", os.path.join(st, "T"), "--"] + extra + ["bash", "-c", inner, "sh"] + argv, env=env)
    proxy.terminate()
    proxy.wait()
    log = os.path.join(st, "log", "calls.jsonl")
    if os.path.exists(log):
        shutil.copy2(log, os.path.join(out, "attempts.jsonl"))
    g = subprocess.run([sys.executable, os.path.abspath(__file__), "guard", "cmp", gfile], capture_output=True, text=True)
    open(os.path.join(rep, "guard", "guard.txt"), "w").write(g.stdout)
    if g.returncode:
        sys.stderr.write("run: real trees changed during the run, see %s/guard/guard.txt\n" % rep)
        return 90
    return rc


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if a[0] == "build":
        return cmd_build()
    if a[0] == "prove":
        return cmd_prove()
    if a[0] == "start" and len(a) == 4 and a[1] in TASKS and a[2] in CONDS:
        return cmd_start(a[1], a[2], a[3])
    if a[0] == "run" and len(a) > 3 and a[2] == "--":
        return cmd_run(a[1], a[3:])
    if a[0] == "clean" and len(a) == 2:
        return cmd_clean(a[1])
    if a[0] == "guard" and len(a) >= 3 and a[1] in ("snap", "cmp"):
        return cmd_guard(a[1], a[2], a[3:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
