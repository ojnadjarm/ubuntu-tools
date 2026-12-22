"""The file-claims board (~/agents/FILE-CLAIMS.md): its rows, paths and lock, for `claims`, hooks/claims-guard.py and code-review."""
import fcntl
import os
import re
from datetime import datetime, timedelta

STALE_H = max(24, int(os.environ.get("CLAIMS_STALE_H", "48")))
PIN = re.compile(r"\b(pin|pinned|do not move)\b", re.I)
WORD = re.compile(r"(?:\{[^}]*\}|[^,\s{])+")
SINCE = re.compile(r"(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d))?")


def board():
    return os.environ.get("CLAIMS_FILE") or os.path.expanduser("~/agents/FILE-CLAIMS.md")


def absolute(p):
    """A claimed path made absolute; a relative one is relative to the board's dir (~/agents), never the cwd."""
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(board())), p))


def since_of(field):
    """The youngest moment a `since` field can mean (a bare date: the end of that day); None when it is no date."""
    m = SINCE.fullmatch(field.strip())
    if not m:
        return None
    y, mo, d, h, mi = (int(x) if x else None for x in m.groups())
    try:
        return datetime(y, mo, d) + timedelta(days=1) if h is None else datetime(y, mo, d, h, mi)
    except ValueError:
        return None


def parse(line, now):
    """A board row as a dict, or None for headers and blank lines."""
    if not line.startswith("- "):
        return None
    parts = [p.strip() for p in line[2:].split(" · ")]
    t = since_of(parts[-1]) if len(parts) > 1 else None
    age_h = (now - t).total_seconds() / 3600 if t else None
    pinned = bool(PIN.search(line))
    return {"ticket": parts[0], "paths": parts[1] if len(parts) > 2 else "", "line": line, "age_h": age_h, "pinned": pinned,
            "stale": not pinned and age_h is not None and age_h > STALE_H}


def paths_of(field):
    """Normalised paths of a paths field: comma/space separated, `{a,b}` expanded, globs cut to their directory."""
    words = WORD.findall(field)
    out = []
    while words:
        w = words.pop()
        m = re.search(r"\{([^}]*)\}", w)
        if m:
            words += [w[:m.start()] + alt + w[m.end():] for alt in m.group(1).split(",")]
            continue
        g = re.search(r"[*?\[]", w)
        if g:
            w = w[:g.start()].rpartition("/")[0] or "."
        out.append(os.path.normpath(os.path.expanduser(w)))
    return out


def rows(lines, now):
    return [r for r in (parse(l, now) for l in lines) if r]


def rows_of_board():
    if not os.path.exists(board()):
        return []
    with open(board(), encoding="utf-8", errors="replace") as f:
        return rows(f.read().splitlines(), datetime.now())


def overlaps(a, b):
    a, b = absolute(a), absolute(b)
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


class Board:
    """The board file held under FILE-CLAIMS.md.lock for one read-modify-write."""

    def __enter__(self):
        self.path = board()
        self.lock = open(self.path + ".lock", "a")
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.lines = open(self.path).read().splitlines() if os.path.exists(self.path) else []
        return self

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            f.write("".join(l + "\n" for l in self.lines))
        os.replace(tmp, self.path)

    def __exit__(self, *_):
        self.lock.close()
