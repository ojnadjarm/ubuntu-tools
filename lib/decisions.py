"""Per-project owner-decision ledgers: which project a text names, where its ledger lives, a short digest (T396, stdlib only)."""
import os
import re

import memory_store
from agent_work import _key, agent_work

PROJECTS = {
    "ailearning": re.compile(r"\bai[- ]?learning\b|\blessons?\b|\bsheets? \d+\b|\bU\d\d\b", re.I),
    "portfolio": re.compile(r"\bportfolio\b", re.I),
}
DIGEST_CHARS = 1200


def path(name):
    """Absolute path of the project's ledger: the store's ($MEMORY_HOME) once the old path is moved (gone or a link)."""
    old = os.path.join(agent_work(), "decisions", f"{name}.md")
    new = os.path.join(memory_store.home(), "domains", name, "ledger.md")
    return old if (os.path.isfile(old) and not os.path.islink(old)) or not os.path.isfile(new) else new


def projects():
    """PROJECTS plus one entry per protected project name ($PROTECTED_PROJECTS, else its config.env line)."""
    return dict(PROJECTS, **{n: re.compile(rf"\b{re.escape(n)}\b", re.I) for n in _key("PROTECTED_PROJECTS").split()})


def named(text):
    """Projects the text names, in projects() order."""
    return [n for n, rx in projects().items() if rx.search(text or "")]


def digest(name, limit=DIGEST_CHARS):
    """The ledger's decision lines without their quotes, cut to `limit` chars with a pointer to the rest; "" when there is none."""
    try:
        with open(path(name), encoding="utf-8") as f:
            rows = [l.rstrip() for l in f if l.startswith("- ")]
    except OSError:
        return ""
    if not rows:
        return ""
    head = f"Owner decisions for {name}, dated (what he said then, about that work):"
    lines = [re.sub(r' · (?:"[^"]*"|\([^)]*\))(?: / "[^"]*")*$', "", r) for r in rows]
    out, left = [head], len(lines)
    for l in lines:
        tail = f"(+{left} more in {path(name)})"
        if sum(len(x) + 1 for x in out) + len(l) + 1 + len(tail) > limit:
            break
        out.append(l)
        left -= 1
    if left:
        out.append(f"(+{left} more in {path(name)})")
    return "\n".join(out)
