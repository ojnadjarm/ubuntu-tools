"""The quiz checker: closed-book questions a small model answers from `memory load` plus the topic files (T1599-M07)."""
import hashlib
import importlib.machinery
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, namedtuple

from memory_check import Finding
import memory_store  # noqa: E402 (memory_check puts bin/ on the path)

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
QD, IDD = "checks/questions.d", "checks/ids.d"
VIEW_Q, VIEW_IDS, BASELINE = "checks/questions.tsv", "checks/ids.tsv", "checks/quiz-baseline.tsv"
QHEAD = ["key", "domain", "page", "id", "question", "must", "source"]
BHEAD = ["key", "pass", "page", "id", "page_sha", "row_sha"]
CHUNK = 25
VOTES = 3
Q = namedtuple("Q", "key domain page id question must")
QID = re.compile(r"\^?[a-z][a-z0-9-]*?\d+[a-z]?")


def _tsv(path):
    """Rows of a tab-separated file with a header line, as dicts; [] when missing."""
    try:
        with open(path, encoding="utf-8") as f:
            rows = [l.rstrip("\n").split("\t") for l in f if l.strip()]
    except FileNotFoundError:
        return []
    return [dict(zip(rows[0], r)) for r in rows[1:]] if rows else []


def _files(store, folder, private):
    d = store.path(folder)
    names = sorted(os.listdir(d)) if os.path.isdir(d) else []
    return [os.path.join(d, n) for n in names if n.endswith(".tsv") and n.startswith("private-") == private]


def domain_of(page):
    parts = page.split("/")
    return "core" if parts[0] == "core" else parts[1] if parts[0] == "domains" and len(parts) > 2 else ""


def rows(store, private=False):
    """The questions.d rows (public, or the private-* files) in the view's columns; page from ids.d when a row names an id."""
    pages = {r["id"]: r["page"] for f in _files(store, IDD, False) for r in _tsv(f) if r.get("id")}
    out = []
    for f in _files(store, QD, private):
        for r in _tsv(f):
            q, i = r.get("question", "").strip(), r.get("id", "").strip()
            page = r.get("page") or pages.get(i, "")
            groups = ("|".join(w.strip() for w in g.split("|") if w.strip()) for g in r.get("must", "").split(";"))
            must = ";".join(g for g in groups if g)
            if q and must:
                key = hashlib.sha1(q.encode("utf-8")).hexdigest()[:10]
                out.append({"key": key, "domain": domain_of(page), "page": page, "id": i, "question": q,
                            "must": must, "source": r.get("source", "")})
    return out


def lint(store):
    """[Finding] per questions.d row that breaks its file's header: cell count, an id as question, a bad page or id."""
    out = []
    for f in _files(store, QD, False) + _files(store, QD, True):
        with open(f, encoding="utf-8") as fh:
            rows = [l.rstrip("\n").split("\t") for l in fh]
        head = rows[0] if rows else []
        for n, r in enumerate(rows[1:], 2):
            c = dict(zip(head, (x.strip() for x in r)))
            what = (None if not any(c.values()) else f"{len(r)} cells, the header has {len(head)}" if len(r) != len(head)
                    else "an id in the question cell" if QID.fullmatch(c.get("question", ""))
                    else f"page {c['page']!r} is not a page" if c.get("page") and not os.path.isfile(store.path(c["page"]))
                    else f"id {c['id']!r} is not an id" if c.get("id") and not QID.fullmatch(c["id"]) else None)
            if what:
                out.append(Finding("quiz-rows", os.path.relpath(f, store.root), n, what + ": follow the file's header"))
    return out


def merge(store):
    """Write the generated views checks/questions.tsv (public questions) and checks/ids.tsv from questions.d/ and ids.d/."""
    qs = rows(store)
    memory_store._atomic(store.path(VIEW_Q), "".join("\t".join(r) + "\n" for r in [QHEAD] + [[q[k] for k in QHEAD] for q in qs]))
    ids = [r for f in _files(store, IDD, False) for r in [l.rstrip("\n").split("\t") for l in open(f, encoding="utf-8")][1:] if any(r)]
    memory_store._atomic(store.path(VIEW_IDS), "\t".join(["id", "page", "state", "source"]) + "\n"
                         + "".join("\t".join(r) + "\n" for r in ids))
    return len(qs), len(ids)


def questions(store):
    """Every question: the public view (checks/questions.tsv) plus the private-* files, read at quiz time."""
    return [Q(r["key"], r["domain"], r["page"], r["id"], r["question"], r["must"].split(";"))
            for r in _tsv(store.path(VIEW_Q)) + rows(store, private=True)]


def _carrier():
    path = os.path.join(ROOT, "adapters", os.environ.get("HARNESS_AGENT") or "claude", "memory-carrier")
    loader = importlib.machinery.SourceFileLoader("memory_carrier", path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(mod)
    return mod


def ask(prompt, domains, store):
    """The one model call, (answer, tokens): the carrier's seam (MEMORY_QUIZ_CMD, else sonnet low through agent-exec, closed-book);
    its `memory load` reads the quizzed store (a staging copy during `memory apply`), not the live one."""
    os.environ["PATH"] = os.path.join(ROOT, "bin") + os.pathsep + os.environ.get("PATH", "")
    old = os.environ.get("MEMORY_HOME")
    os.environ["MEMORY_HOME"] = store.root
    try:
        return _carrier().ask_usage(prompt, domains)
    finally:
        if old is None:
            del os.environ["MEMORY_HOME"]
        else:
            os.environ["MEMORY_HOME"] = old


def pages_for(store, domain):
    """What `memory load` does not give a worker: the domain's topic files and its PRIVATE pages (ledgers left out)."""
    card = store.card(domain)
    top = "core/" if domain == "core" else f"domains/{domain}/"
    return [p for p in store.pages() if p.startswith(top) and not p.endswith("/ledger.md")
            and (p != card or store.private_seats(p) is not None)]


def prompt(store, domain, qs):
    mem = "\n\n".join(f"## {p}\n" + memory_store.strip_ids(store.text(p)).strip() for p in pages_for(store, domain))
    return ("Closed-book quiz about your own memory. Answer only from your system prompt and the memory pages below; "
            "use no tool.\nUse the memory's own key words (numbers, names, commands, paths) exactly as written.\n"
            f"Reply with exactly {len(qs)} lines, each `<number>: <short answer>`.\n\n"
            f"<memory-pages>\n{mem}\n</memory-pages>\n\n<questions>\n"
            + "\n".join(f"{i}: {q.question}" for i, q in enumerate(qs, 1)) + "\n</questions>\n")


def answers(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r"\s*\**(\d+)\**\s*[:.)]\s*(.*)", line)
        if m:
            out.setdefault(int(m.group(1)), " ".join(m.group(2).lower().split()))
    return out


def quiz(store, qs, used):
    """{key: [missing must words]} for the questions, asked per domain in chunks of CHUNK; calls and tokens added to used."""
    out = {}
    for dom in sorted({q.domain for q in qs}):
        group = [q for q in qs if q.domain == dom]
        for c in range(0, len(group), CHUNK):
            part = group[c:c + CHUNK]
            text, tokens = ask(prompt(store, dom, part), [] if dom == "core" else [dom], store)
            used.update(tokens, calls=1)
            got = answers(text)
            for i, q in enumerate(part, 1):
                out[q.key] = [w for w in q.must if not any(" ".join(a.lower().split()) in got.get(i, "") for a in w.split("|"))]
    return out


def vote(store, qs, asker=quiz):
    """{key: [missing must words]}: ask once in chunks, re-ask each red alone VOTES-1 times; red only when most asks fail."""
    first, again = Counter(), Counter()
    miss = asker(store, qs, first)
    reds = [q for q in qs if miss[q.key]]
    fails = Counter(q.key for q in reds)
    for _ in range(VOTES - 1 if reds else 0):
        for q in reds:
            fails.update(k for k, m in asker(store, [q], again).items() if m)
    print(f"quiz · {len(reds)} re-asked {VOTES - 1}x · first {_cost(first)} · re-asks {_cost(again)}", file=sys.stderr)
    return {k: m if fails[k] * 2 > VOTES else [] for k, m in miss.items()}


def _cost(used):
    tin = sum(v for k, v in used.items() if k.endswith("input_tokens"))
    return f"{used['calls']} calls, {tin} in / {used['output_tokens']} out tokens"


def changed(store, before):
    """Pages whose text differs from before (added and removed ones included)."""
    now = set(store.pages())
    return {p for p in now | set(before) if p not in now or p not in before or store.text(p) != before[p]}


def _sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def shas(store, q):
    """(page_sha, row_sha): the question's page text and its own row (id, page, must), as the baseline keeps them."""
    page = store.text(q.page) if q.page and os.path.isfile(store.path(q.page)) else ""
    return _sha(page), _sha("\t".join([q.id, q.page, "|".join(q.must)]))


def loaded(store, domain):
    """The text the quiz gives the model for a domain's rows (a worker's `memory load` plus the memory pages), normalised."""
    env = dict(os.environ, MEMORY_HOME=store.root, MEMORY_DOMAINS="" if domain == "core" else domain, MEMORY_WORKER="1")
    env.pop("CLAUDECODE", None)
    with tempfile.TemporaryDirectory(prefix="memory-quiz.") as t:
        load = subprocess.run([os.path.join(ROOT, "bin", "memory"), "load"], env=env, cwd=t, capture_output=True,
                              text=True, timeout=60).stdout
    return " ".join((load + "\n" + prompt(store, domain, [])).lower().split())


def brittle(q, text):
    """Every must word (any `|` word) is in the loaded text: the lesson is there, the model missed it."""
    return all(any(" ".join(a.lower().split()) in text for a in w.split("|")) for w in q.must)


def check(store, before, only_changed=False):
    """A question green in the baseline, red now and missing a must word from its loaded text is a finding; red with
    every must word loaded is brittle (a stderr line, never blocking); a green gate updates the baseline for the asked ones."""
    qs = questions(store)
    base = {r["key"]: r for r in _tsv(store.path(BASELINE))}
    if only_changed:
        pages = changed(store, before)
        qs = [q for q in qs if base.get(q.key, {}).get("row_sha") != shas(store, q)[1]
              or (q.page in pages and base[q.key].get("page_sha") != shas(store, q)[0])]
    miss = vote(store, qs) if qs else {}
    flipped = [q for q in qs if miss[q.key] and base.get(q.key, {}).get("pass") == "1"]
    texts = {d: loaded(store, d) for d in {q.domain for q in flipped}}
    weak = {q.key for q in flipped if brittle(q, texts[q.domain])}
    out = [Finding("quiz", q.page, 0, f"{q.id or q.key}: green in the baseline, red now (missing: {', '.join(miss[q.key])})")
           for q in flipped if q.key not in weak]
    for q in qs:
        if q.key in weak:
            print(f"quiz · brittle · {q.page} · {q.id or q.key} · red by vote, every must word loaded (not blocking)", file=sys.stderr)
        elif miss[q.key] and not any(f.what.startswith(f"{q.id or q.key}:") and f.file == q.page for f in out):
            print(f"quiz · red · {q.page} · {q.id or q.key}", file=sys.stderr)
    print(f"quiz · {sum(not m for m in miss.values())}/{len(qs)} green", file=sys.stderr)
    if not out and qs:
        keep = {q.key for q in questions(store)}
        base = {k: r for k, r in base.items() if k in keep}
        base.update({q.key: dict(zip(BHEAD, [q.key, "0" if miss[q.key] else "1", q.page, q.id, *shas(store, q)])) for q in qs})
        memory_store._atomic(store.path(BASELINE), "\t".join(BHEAD) + "\n" + "".join(
            "\t".join(r.get(c, "") for c in BHEAD) + "\n" for r in sorted(base.values(), key=lambda r: (r["page"], r["key"]))))
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["merge"]:
        sys.exit("usage: memory_quiz.py merge   (regenerate checks/questions.tsv and checks/ids.tsv)")
    n_q, n_ids = merge(memory_store.Store(memory_store.home()))
    print(f"wrote {VIEW_Q} ({n_q} questions), {VIEW_IDS} ({n_ids} ids)")
