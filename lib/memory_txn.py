"""The keeper's transaction as code: a staging copy, the gate, move in, notes filed, views rebuilt, commit, guarded push (T1599-M09)."""
import hashlib
import os
import shutil
import subprocess
import tempfile
import time

import memory_check
import memory_store
from agent_work import agent_work

NOTES = "archive/notes"
NOTES_PRIVATE = "archive/notes-private"
PRIVATE_LIST = "notes-private.txt"
LEDGER = "core/ledger.md"


def _base(staging):
    return staging.rstrip("/") + ".base.tsv"


def files(root):
    """{relative path: sha256} of every file under root, .git left out."""
    out = {}
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d != ".git"]
        for n in fs:
            p = os.path.join(r, n)
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    out[os.path.relpath(p, root)] = hashlib.sha256(f.read()).hexdigest()
    return out


def git(store, *args, check=True, input=None):
    r = subprocess.run(["git", "-C", store.root, *args], capture_output=True, text=True, input=input)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r


def stage(store):
    """Copy the store (no .git) to a new staging folder beside the keeper's papers; the store itself is not touched."""
    top = os.path.join(agent_work(), "memory-keeper")
    os.makedirs(top, exist_ok=True)
    path = tempfile.mkdtemp(prefix="staging-", dir=top)
    shutil.copytree(store.root, path, symlinks=True, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
    head = git(store, "rev-parse", "HEAD", check=False).stdout.strip()
    rows = sorted(files(store.root).items()) + ([(".git", head)] if head else [])
    memory_store._atomic(_base(path), "".join(f"{k}\t{v}\n" for k, v in rows))
    return path


def is_note(rel):
    return rel.startswith("inbox/") and rel.count("/") == 1 and rel != "inbox/.gitkeep"


def _put(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dst), prefix=".tmp-")
    os.close(fd)
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _private_notes(store, stg, notes):
    """Notes bound for a PRIVATE page (named in the keeper's notes-private.txt, consumed here, or whose domain card is
    PRIVATE); their archive folder is git-ignored in the staging copy."""
    listed = set()
    if os.path.isfile(stg.path(PRIVATE_LIST)):
        listed = {os.path.basename(l.strip()) for l in _read(stg.path(PRIVATE_LIST)).splitlines() if l.strip()}
        os.remove(stg.path(PRIVATE_LIST))
    out = set()
    for r in notes:
        src = store.path(r) if os.path.isfile(store.path(r)) else stg.path(r)
        dom = memory_check.note_fields(_read(src)).get("domain", "-") if os.path.isfile(src) else "-"
        card = stg.card(dom) if dom in stg.domains() else None
        if os.path.basename(r) in listed or (card and os.path.isfile(stg.path(card)) and stg.private_seats(card) is not None):
            out.add(r)
    ign = stg.path(".gitignore")
    have = _read(ign).splitlines() if os.path.isfile(ign) else []
    if NOTES_PRIVATE + "/" not in have:
        memory_store._atomic(ign, "".join(f"{l}\n" for l in have + [NOTES_PRIVATE + "/"]))
    return out


def writer(store, p):
    """Who made an edit outside the keeper: a manager's domain its manager; a page he can edit by hand (core/, a keeper
    domain's cards and topic files, the store's top files) `owner`; ledgers, inboxes and tool files (checks/, net/) `fleet`."""
    parts = p.split("/")
    if parts[0] == "domains" and len(parts) > 2:
        own = store.path(f"domains/{parts[1]}/OWNER")
        w = _read(own).strip() if os.path.isfile(own) else ""
        if w and w != "keeper":
            return w
        return "owner" if p.endswith(".md") and parts[-1] != "ledger.md" and "inbox" not in parts else "fleet"
    return "owner" if parts[0] == "core" or len(parts) == 1 else "fleet"


def commit_others(store, today):
    """Commit edits made outside the keeper first, by `writer`: `<manager>:`, `fleet:`, or `owner:` plus a ledger line naming them."""
    st = git(store, "status", "--porcelain", "-z", "--untracked-files=all").stdout
    paths = [e[3:] for e in st.split("\0") if len(e) > 3 and e[3:].split("/")[0] != "inbox"]
    groups = {}
    for p in paths:
        groups.setdefault(writer(store, p), []).append(p)
    for who, ps in sorted(groups.items()):
        if who == "owner" and os.path.isfile(store.path(LEDGER)):
            with open(store.path(LEDGER), "a", encoding="utf-8") as f:
                f.write(f"- {today} · owner edit, committed before the keeper run: {', '.join(sorted(ps))} · (git `owner:` commit)\n")
            ps = sorted(set(ps) | {LEDGER})
        git(store, "add", "-A", "--", *ps)
        git(store, "commit", "-q", "-m", f"{who}: edits before the keeper run {today}")
        print(f"apply · committed {len(ps)} file(s) as {who}:")


def index(store):
    """INDEX.md: one line per card and topic file: path, bytes, newest owner date, its first heading (none for PRIVATE)."""
    rows = []
    for p in store.pages():
        if p.endswith("/ledger.md"):
            continue
        text = store.text(p)
        dates = sorted(d for l in store.lines(p) for d in l.dates)
        head = next((l.lstrip("#").split(":")[0].strip() for l in text.splitlines() if l.startswith("#")), "")
        words = "" if store.private_seats(p) is not None else head[:30]
        rows.append(f"- {p} {len(text.encode('utf-8'))} {dates[-1] if dates else '-'} {words}".rstrip())
    return ("# Index (generated by `memory apply`; per page: path, bytes, newest owner date, heading)\n"
            + "\n".join(rows) + "\n")


def orchestrator_page(store, car):
    """Rewrite the orchestrator's MEMORY.md from the store, only once `memory install` made it a generated page."""
    path = os.path.join(car.project_dir(car.git_root(car.home())), "memory", "MEMORY.md")
    old, page = car.read(path), car.generated(store)
    if not old or not old.startswith(car.MARK):
        return "memory-md · skipped · not a generated page yet (memory install)"
    if not page or page == old:
        return "memory-md · unchanged"
    if page.count("\n") > car.MEMORY_LINES or len(page.encode("utf-8")) > car.MEMORY_BYTES:
        return f"memory-md · skipped · over {car.MEMORY_LINES} lines or {car.MEMORY_BYTES} B"
    memory_store._atomic(path, page)
    return "memory-md · regenerated"


def push(store):
    """Push only to an origin whose GitHub visibility reads back PRIVATE; one line either way."""
    if git(store, "remote", "get-url", "origin", check=False).returncode:
        return "push · skipped · no origin"
    try:
        vis = subprocess.run(["gh", "repo", "view", "--json", "visibility", "-q", ".visibility"], cwd=store.root,
                             capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        vis = ""
    if vis != "PRIVATE":
        return f"push · skipped · visibility reads {vis or 'nothing'}, not PRIVATE"
    r = git(store, "push", "-q", "origin", "HEAD", check=False)
    return "push · ok" if r.returncode == 0 else f"push · failed · exit {r.returncode}"


def apply(store, staging, car=None):
    """Gate the staging copy and move it in; exit code 0 green, 1 red (nothing of the staging moved), 2 not a staging folder."""
    staging = os.path.abspath(staging)
    if not os.path.isfile(_base(staging)) or staging == store.root or staging.startswith(store.root + "/"):
        print(f"memory apply: {staging} is not a staging folder made by `memory stage`")
        return 2
    base = dict(l.rstrip("\n").split("\t", 1) for l in open(_base(staging), encoding="utf-8") if "\t" in l)
    head = base.pop(".git", None)
    stg, today = memory_store.Store(staging), time.strftime("%Y-%m-%d")
    commit_others(store, today)

    notes = sorted(r for r in base if is_note(r))
    bad = {f.file: f.checker for f in memory_check.secrets(store, {}) + memory_check.machine_values(store, {})}
    rejected = {r: bad[r] for r in notes if r in bad}
    private = _private_notes(store, stg, notes)
    for r in notes:
        src = store.path(r) if os.path.isfile(store.path(r)) else stg.path(r)
        if r not in rejected and os.path.isfile(src):
            _put(src, stg.path(f"{NOTES_PRIVATE if r in private else NOTES}/{os.path.basename(r)}"))
        if os.path.isfile(stg.path(r)):
            os.remove(stg.path(r))

    now, new, red, held = files(store.root), files(staging), [], []
    for rel in sorted(set(base) | set(now) | set(new)):
        b, n, s = base.get(rel), now.get(rel), new.get(rel)
        if s == n or (s is None and is_note(rel)):
            continue
        if s == b:  # only the store changed since `memory stage` (his edit): carry it into the staging copy
            if n is None:
                os.remove(stg.path(rel))
            else:
                _put(store.path(rel), stg.path(rel))
        elif n == b and head and rel.endswith(".md") and rel.split("/")[0] in ("core", "domains") \
                and _committed(store, head, rel) != (_read(store.path(rel)) if n else None) \
                and git(store, "check-ignore", "-q", "--", rel, check=False).returncode:  # PRIVATE page: no commit to compare
            held += _owner_wins(store, stg, rel, _committed(store, head, rel), today)
        elif n == b and s is None:
            red.append(f"apply · red · {rel} · the staging copy removes a file: retire lines, never delete a page")
        elif n != b and not (None not in (b, n, s) and rel.endswith("ledger.md") and _append_merge(store, stg, rel, b)):
            red.append(f"apply · red · {rel} · changed in the store and in the staging copy since `memory stage`")
    if red:
        print("\n".join(red))
        return 1

    review = held + [f"- {today[2:]} · {r} · rejected by {c}: kept in $AGENT_WORK/memory-keeper/rejected/, "
                     "re-file it without the value\n" for r, c in sorted(rejected.items())]
    if review:
        with open(stg.path("REVIEW.md"), "a", encoding="utf-8") as f:
            f.write("".join(review))
    if os.path.isdir(stg.path("checks/ids.d")):
        import memory_quiz
        memory_quiz.merge(stg)
    memory_store._atomic(stg.path("INDEX.md"), index(stg))
    import memory_net
    memory_net.build(stg)
    import memory_fold
    print(memory_fold.run(stg, store.root))
    print(memory_fold.week())
    armed = os.path.isfile(store.path("checks/quiz-baseline.tsv"))
    found = memory_check.run(stg, memory_check.before_dir(store.root), also=["quiz-changed"] if armed else [])
    if found:
        print("\n".join("apply · red · " + memory_check.fmt(f) for f in found))
        print("apply · red · nothing moved; the notes stay in the inbox")
        return 1

    new = files(staging)
    take = sorted({r for r in new if new[r] != now.get(r)} | {r for r in notes if r in now})
    late = files(store.root)  # another writer may have changed the store while the gate ran
    late = [r for r in take if late.get(r) != now.get(r)]
    if late:
        print("\n".join(f"apply · red · {r} · changed in the store while apply ran: stage again" for r in late))
        print("apply · red · nothing moved; the notes stay in the inbox")
        return 1
    rej_dir = os.path.join(agent_work(), "memory-keeper", "rejected")
    for r in take:
        if r in new:
            _put(stg.path(r), store.path(r))
        else:
            if r in rejected:
                os.makedirs(rej_dir, mode=0o700, exist_ok=True)
                shutil.copy2(store.path(r), os.path.join(rej_dir, os.path.basename(r)))
            os.remove(store.path(r))
    for r, checker in sorted(rejected.items()):
        print(f"apply · rejected · {r} · {checker} (kept outside the store)")
    ignored = set(git(store, "check-ignore", "--stdin", check=False, input="\n".join(take)).stdout.split("\n"))
    tracked = set(git(store, "ls-files").stdout.splitlines())
    for r in take:
        if r in new and r not in ignored:
            git(store, "add", "--", r)
        elif r not in new and r in tracked:
            git(store, "rm", "-q", "--cached", "--", r)
    filed = len(notes) - len(rejected)
    if git(store, "diff", "--cached", "--quiet", check=False).returncode:
        git(store, "commit", "-q", "-m", f"keeper: {today}, {len(take)} file(s), {filed} note(s) filed, {len(rejected)} rejected")
    if car is not None:
        print(orchestrator_page(store, car))
    print(push(store))
    shutil.rmtree(staging)
    os.remove(_base(staging))
    print(f"apply · green · {len(take)} file(s) moved in, {filed} note(s) filed, {len(rejected)} rejected, "
          f"{len(held)} held (owner edit wins, REVIEW.md)")
    return 0


def _append_merge(store, stg, rel, base_sha):
    """An append-only ledger changed on both sides: the store's text plus the staging copy's tail lines it lacks, when both
    extend the base (idempotent: a tail merged in by an earlier red apply is not added twice)."""
    live, mine = _read(store.path(rel)), _read(stg.path(rel))
    a, b = live.splitlines(keepends=True), mine.splitlines(keepends=True)
    h, k = hashlib.sha256(), None
    for i in range(len(b) + 1):
        if h.hexdigest() == base_sha:
            k = i
            break
        if i < len(b):
            h.update(b[i].encode("utf-8"))
    if k is None or a[:k] != b[:k]:
        return False
    have = set(a)
    memory_store._atomic(stg.path(rel), live + "".join(l for l in b[k:] if l not in have))
    return True


def _committed(store, head, rel):
    """The page's text in the store's commit at stage time, None when it was not there."""
    r = git(store, "show", f"{head}:{rel}", check=False)
    return r.stdout if r.returncode == 0 else None


def _ids(text):
    return {l.id: l.raw for l in map(memory_store.parse, (text or "").splitlines()) if l.id}


def _owner_wins(store, stg, rel, committed, today):
    """A page he edited by hand before the stage: each line (by id) he changed keeps his text; returns REVIEW.md lines for the keeper's dropped ones."""
    live = _read(store.path(rel)) if os.path.isfile(store.path(rel)) else None
    if live is None:
        os.remove(stg.path(rel))
        return [f"- {today[2:]} · {rel} · held: owner edit wins · page deleted by hand\n"]
    old, his, out = _ids(committed), _ids(live), stg.lines(rel)
    mine = {l.id: l.raw for l in out if l.id}
    held = [i for i in sorted(set(old) | set(his)) if old.get(i) != his.get(i) and mine.get(i) != his.get(i)]
    lines = [l for l in (his.get(l.id) if l.id in held else l.raw for l in out) if l is not None]
    order = [memory_store.parse(l).id for l in live.splitlines()]
    for i in [i for i in order if i in held and i not in mine]:
        before = set(order[:order.index(i)]) - {None}
        lines.insert(max((k + 1 for k, l in enumerate(lines) if memory_store.parse(l).id in before), default=len(lines)), his[i])
    if held:
        memory_store._atomic(stg.path(rel), "\n".join(lines) + "\n")
    return [f"- {today[2:]} · {rel} ^{i} · held: owner edit wins · "
            + (f"keeper's line: {mine[i]}" if i in mine else "keeper removed his line") + "\n" for i in held]
