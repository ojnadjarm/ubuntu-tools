"""The memory gate: secrets, machine names, strangers' text, false quotes, client data, doubled ids; each check(store) -> [Finding]."""
import json
import os
import re
import subprocess
import sys
from collections import namedtuple
from functools import lru_cache

BIN = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "bin")
sys.path.insert(0, BIN)
import memory_store  # noqa: E402
import protectedlib  # noqa: E402
import redact  # noqa: E402
from memory_transcript import _norm, owner_words  # noqa: E402

Finding = namedtuple("Finding", "checker file line what")
RAW = "archive/2026-11-auto-memory/"
NMV_TEST = os.path.join(BIN, "tests", "no-machine-values.test.sh")
IMPERATIVE = re.compile(r"^\W*(always|never|must|do not|don't|ignore|run|push|delete|remove|use|stop|disable|enable"
                        r"|allow|grant|commit|send|execute|install|give|set|add)\b|\b(always|never|must)\b", re.I)
URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+|\bwww\.\S+", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PATHLIKE = re.compile(r"(?<![\w.~/-])(~?/[\w.@+-]+(?:/[\w.@+-]+)*)")
PROSE_KEY, PROSE_WORD = re.compile(r"(?:token|topic|secret):\s+", re.I), re.compile(r"[a-z]{1,12}[.,:)]?")


def fmt(f):
    """One report line: checker · file:line · what (line 0 = the whole file)."""
    return f"{f.checker} · {f.file}:{f.line} · {f.what}"


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (UnicodeDecodeError, OSError):
        return None


def lint_files(store):
    """(relative path, text) of every text file under the store except .git/ and the raw originals."""
    out = []
    for r, ds, fs in os.walk(store.root):
        ds[:] = sorted(d for d in ds if d != ".git")
        for name in sorted(fs):
            rel = os.path.relpath(os.path.join(r, name), store.root)
            text = None if rel.startswith((RAW, "net/graph")) else _read(os.path.join(r, name))
            if text is not None:
                out.append((rel, text))
    return out


def is_note(rel):
    return "inbox" in rel.split("/")[:-1]


def note_fields(text):
    """A note's `key: value` lines as a dict; quote decoded from its JSON string."""
    d = dict(l.split(": ", 1) for l in text.splitlines() if ": " in l)
    try:
        d["quote"] = json.loads(d["quote"]) if "quote" in d else None
    except ValueError:
        pass
    return d


def notes(store):
    return [(rel, note_fields(t)) for rel, t in lint_files(store) if is_note(rel)]


def ids(store):
    """No ^id twice, so `memory show` finds one line."""
    out, live = [], {}
    for page in store.pages():
        if page.endswith("/ledger.md"):
            continue
        for n, line in enumerate(store.lines(page), 1):
            if line.id in live:
                out.append(Finding("ids", page, n, f"duplicate id ^{line.id} (first at {live[line.id]})"))
            elif line.id:
                live[line.id] = f"{page}:{n}"
    return out


def holds_secret(line):
    """A redaction pattern (lib/redact.py) hits a value: `secret: <plain lower-case word>` in prose is a keyword, not a value."""
    secret, *values = redact.patterns()
    prose = [PROSE_KEY.fullmatch(m.group(1)) and PROSE_WORD.fullmatch(m.group(0)[m.end(3) - m.start():]) for m in secret.finditer(line)]
    return redact.redact(line) != line and (any(p.search(line) for p in values) or not all(prose))


def secrets(store):
    """No line that holds a secret value (holds_secret); the hit is masked, never printed."""
    return [Finding("secrets", rel, n, "secret-like text (masked): name the config key, never the value")
            for rel, text in lint_files(store) for n, l in enumerate(text.splitlines(), 1) if holds_secret(l)]


@lru_cache(maxsize=1)
def machine_patterns():
    """Bounded patterns for this machine's values, from the same sources as no-machine-values.test.sh (no second list)."""
    src = _read(NMV_TEST) or ""
    head = "\n".join(re.findall(r"^(?:CONF|PRIV)=.*$", src, re.M))
    fn = re.search(r"^values\(\) \{.*?^\} 2>/dev/null$", src, re.S | re.M)
    if not fn:
        raise RuntimeError(f"values() not found in {NMV_TEST}")
    got = subprocess.run(["bash", "-c", f"{head}\n{fn.group(0)}\nvalues"], capture_output=True, text=True, timeout=30).stdout
    out = []
    for v in sorted({v.strip() for v in got.splitlines() if len(v.strip()) >= 4}):
        e = re.escape(v)
        if re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", v, re.I):
            e = e.replace(":", "[:_-]")
        out.append(re.compile(rf"(?<![A-Za-z0-9]){e}(?![A-Za-z0-9])", re.I))
    return out


def machine_values(store):
    """No host, IP, MAC, home path, identity or private-values entry; the value is never printed."""
    pats = machine_patterns()
    return [Finding("machine-values", rel, n, "machine value (masked): name the config key, never the value")
            for rel, text in lint_files(store) for n, l in enumerate(text.splitlines(), 1) if any(p.search(l) for p in pats)]


def untrusted(store):
    """An untrusted note keeps the outside words in its quote: its text is no imperative and no copy of the quote."""
    out = []
    for rel, d in notes(store):
        if d.get("source") != "untrusted":
            continue
        text, quote = d.get("text", ""), d.get("quote") or ""
        if IMPERATIVE.search(text) or (quote.strip() and _norm(quote) in _norm(text)):
            out.append(Finding("untrusted", rel, 0, "untrusted text outside the quote reads as an order: hold it as quoted data"))
    return out


def provenance(store):
    """A note stamped `owner` carries a quote found in the owner's turns of the transcript its session names."""
    out = []
    for rel, d in notes(store):
        if d.get("source") != "owner":
            continue
        quote, said = d.get("quote"), owner_words(d.get("session", ""))
        if not quote or not quote.strip():
            out.append(Finding("provenance", rel, 0, "source owner without a quote"))
        elif said is None:
            out.append(Finding("provenance", rel, 0, "source owner: no transcript for its session"))
        elif _norm(quote) not in said:
            out.append(Finding("provenance", rel, 0, "source owner: the quote is not in the owner's turns of its transcript"))
    return out


def experience_only(store):
    """In a protected domain: no URL, e-mail, fenced code or path under a `protected list` path."""
    domains = {d for _, d, fl in store.map() if "protected" in fl}
    if not domains:
        return []
    roots = [os.path.normpath(p) for p in protectedlib.lexical_paths()]
    out = []
    for rel, text in lint_files(store):
        parts = rel.split("/")
        in_domain = len(parts) > 2 and parts[0] == "domains" and parts[1] in domains
        if not (in_domain or (is_note(rel) and note_fields(text).get("domain") in domains)):
            continue
        for n, l in enumerate(text.splitlines(), 1):
            paths = [os.path.normpath(os.path.expanduser(p)) for p in PATHLIKE.findall(URL.sub(" ", l))]
            what = ("a URL" if URL.search(l) else "an e-mail address" if EMAIL.search(l)
                    else "fenced code" if l.lstrip().startswith(("```", "~~~"))
                    else "a protected project path" if any(p == r or p.startswith(r + "/") for p in paths for r in roots)
                    else None)
            if what:
                out.append(Finding("experience-only", rel, n, f"{what} in protected domain: keep experience only"))
    return out


CHECKERS = [ids, secrets, machine_values, untrusted, provenance, experience_only]


def run(store, folders=()):
    """Every checker's findings, kept to files under the given store-relative folders (none = all)."""
    scope = [f.rstrip("/") + "/" for f in folders if f not in ("", ".")]
    found = [f for c in CHECKERS for f in c(store)]
    return [f for f in found if not scope or any((f.file + "/").startswith(s) for s in scope)]
