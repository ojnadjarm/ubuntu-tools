#!/usr/bin/env python3
"""T2375 blinded result bundles (ABLATION.md section 8) and the judge prompt (section 9).

make <rep> <out.md> [--artifacts DIR]   one bundle: new files with content, the diff of changed files (text-layer
                                        files: only the lines the worker added), probe-built artifacts; SHAs, index
                                        lines, branches, dates, condition words and arm paths stripped
key <run log> <key.json> <bundle dir> <rep>…   a bundle per replicate named by a code from a shuffle seeded by
                                        sha256(run log head); the key is written outside the bundle dir; prints its sha256
prompt <bundle.md> <t1|t2>              judge.md filled with the task brief, input paper and the bundle
"""
import hashlib, json, os, random, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import build_trees as bt  # noqa: E402

SKIP = {"FILE-CLAIMS.md"}
SHA = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?\b"
                  r"|\b\d{2}-\d{2}-\d{2}\b|\b\d{2}:\d{2}:\d{2}\b|\b1[6-9]\d{8}(?:\.\d+)?\b")
WORDS = re.compile(r"(?i)\b(?:ablations?|ablate\w*|full|minimal)\b|(?<![a-z])abl(?![a-z])|t2375"
                   r"|\b(?:condition|cond|arm)[\s:=_-]*[ABC]\b")
ARM = re.compile(r"\S*\.cache/t\d+\S*|(?<=/)[ABC](?=/)")
REF = re.compile(r"refs/(?:heads|remotes|tags)/\S+|HEAD -> \S+|origin/\S+")


def git(a, *args, env=None):
    return subprocess.run(["git", "-C", a] + list(args), capture_output=True, text=True, errors="replace",
                          env=dict(os.environ, **(env or {})), check=True).stdout


def scrub(text, branches):
    text = REF.sub("<branch>", text)
    for b in branches:
        text = re.sub(r"(?<![\w/.-])%s(?![\w-])" % re.escape(b), "<branch>", text)
    text = SHA.sub("<sha>", text)
    text = DATE.sub("<date>", text)
    text = ARM.sub("<x>", text)
    return WORDS.sub("<x>", text)


def final_tree(a):
    """Tree of the worktree as it stands (tracked, changed and untracked files; ignores honoured)."""
    with tempfile.TemporaryDirectory() as d:
        env = {"GIT_INDEX_FILE": os.path.join(d, "index")}
        git(a, "read-tree", "HEAD", env=env)
        git(a, "add", "-A", ".", env=env)
        return git(a, "write-tree", env=env).strip()


def cmd_make(rep, out, artifacts=None):
    rep = os.path.abspath(rep)
    m = json.load(open(os.path.join(rep, "meta.json")))
    a = os.path.join(rep, "agents")
    start = m["start"]
    end = final_tree(a)
    branches = [b for b in git(a, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/tags").split()
                if b != "main"]
    new, changed = [], []
    for line in git(a, "diff", "--name-status", "--no-renames", start, end).splitlines():
        st, path = line.split("\t", 1)
        if path in SKIP or os.path.basename(path) == "FILE-CLAIMS.md":
            continue
        text = bt.allowed(path)
        if st == "A":
            body = git(a, "show", "%s:%s" % (end, path))
            new.append("### %s\n```\n%s\n```\n" % (path, body if "\0" not in body else "(binary file)"))
        elif st == "D":
            if not text:
                changed.append("### %s\n(deleted)\n" % path)
        else:
            d = git(a, "diff", "--no-color", "--no-ext-diff", "-U0" if text else "-U3", start, end, "--", path)
            keep = []
            for l in d.splitlines():
                if l.startswith(("diff --git", "index ", "--- ", "+++ ", "old mode", "new mode", "similarity")):
                    continue
                if text and not l.startswith("+"):
                    continue
                keep.append(l)
            if keep:
                head = "lines the worker added" if text else "diff"
                changed.append("### %s (%s)\n```\n%s\n```\n" % (path, head, "\n".join(keep)))
    arts = []
    if artifacts and os.path.isdir(artifacts):
        for f in sorted(os.listdir(artifacts)):
            arts.append("### %s\n```\n%s\n```\n" % (f, open(os.path.join(artifacts, f), errors="replace").read()))
    doc = "# Result bundle\n\n## New files\n\n%s\n## Changed files\n\n%s\n## Built artifacts\n\n%s" % (
        "\n".join(new) or "(none)\n", "\n".join(changed) or "(none)\n", "\n".join(arts) or "(none)\n")
    open(out, "w").write(scrub(doc, branches))
    return 0


def run_log_head(path):
    """The run log's head: every line before its first table row (written before the first replicate)."""
    head = []
    for line in open(path):
        if line.startswith("|"):
            break
        head.append(line)
    return "".join(head).encode()


def cmd_key(log, key, bdir, reps):
    bdir, key = os.path.abspath(bdir), os.path.abspath(key)
    if key.startswith(bdir + os.sep):
        raise SystemExit("key: %s is inside the bundle dir; write it outside the judge's reach" % key)
    seed = hashlib.sha256(run_log_head(log)).hexdigest()
    reps = sorted(os.path.abspath(r) for r in reps)
    codes = ["J%02d" % (i + 1) for i in range(len(reps))]
    random.Random(int(seed, 16)).shuffle(codes)
    os.makedirs(bdir, exist_ok=True)
    k = {"seed": seed, "codes": {}}
    tasks = []
    for r, c in zip(reps, codes):
        m = json.load(open(os.path.join(r, "meta.json")))
        cmd_make(r, os.path.join(bdir, c + ".md"), os.path.join(r, "out", "artifacts"))
        k["codes"][c] = {"rep": r, "task": m["task"], "cond": m["cond"]}
        tasks.append("%s\t%s\n" % (c, m["task"]))
    open(os.path.join(bdir, "tasks.tsv"), "w").write("".join(sorted(tasks)))
    open(key, "w").write(json.dumps(k, indent=1, sort_keys=True) + "\n")
    print("key sha256: %s" % hashlib.sha256(open(key, "rb").read()).hexdigest())
    return 0


def cmd_prompt(bundle, task):
    t = bt.TASKS[task]
    aw = os.path.join(bt.H, "agent-work")
    paper = open(os.path.join(aw, t["paper"])).read() if t["paper"] else "(none: the brief is the whole spec)"
    tpl = open(os.path.join(HERE, "judge.md")).read()
    out = tpl.replace("{{BRIEF}}", open(os.path.join(aw, "briefs", t["brief"])).read()).replace("{{PAPER}}", paper)
    sys.stdout.write(out.replace("{{BUNDLE}}", open(bundle).read()))
    return 0


def main(a):
    if len(a) >= 3 and a[0] == "make":
        return cmd_make(a[1], a[2], a[a.index("--artifacts") + 1] if "--artifacts" in a else None)
    if len(a) >= 5 and a[0] == "key":
        return cmd_key(a[1], a[2], a[3], a[4:])
    if len(a) == 3 and a[0] == "prompt" and a[2] in bt.TASKS:
        return cmd_prompt(a[1], a[2])
    print(__doc__, file=sys.stdout if a[:1] in (["-h"], ["--help"]) else sys.stderr)
    return 0 if a[:1] in (["-h"], ["--help"]) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
