"""The new Office (/new/office): GET /api/building is the team as blocks, teams and rooms, with who works, rests or needs him as Home says it. The pictures are baked by tools/office/bake.py into state/office whenever the team changes."""
import hashlib, json, os, re, subprocess, time
from functools import lru_cache
from dash.cache import cached, lock
from dash.env import BIN, HERE
from dash.routes import route
from dash.services import home
from dash.services.sites import trusted

ART = os.path.join(HERE, "state", "office")
TOOL = os.path.join(HERE, "tools", "office")
TRY_AGAIN_S = 6 * 3600
WIDE, LOW = 9, 8          # rooms on a floor: at most, and wished for
SMALL = 6                 # floors this small share one


# the building: blocks of teams of rooms

def split(items, n, full_first=False):
    """items in n rows, the fuller rows last unless full_first."""
    q, r = divmod(len(items), n)
    out, i = [], 0
    for k in range(n):
        size = q + (k < r if full_first else k >= n - r)
        out.append(items[i:i + size])
        i += size
    return out


def rows(teams, wide=WIDE, low=LOW):
    """Teams on floors, top floor first: one team is split evenly, several keep together and fill the emptiest floor."""
    total = sum(len(t["rooms"]) for t in teams)
    if len(teams) == 1:
        n = -(-total // (low if total <= 2 * low else wide))
        return [[{**teams[0], "rooms": r}] for r in split(teams[0]["rooms"], n)]
    parts = [{**t, "rooms": r} for t in teams for r in split(t["rooms"], -(-len(t["rooms"]) // wide))]
    n = -(-total // low)
    while True:
        out = [[] for _ in range(n)]
        for t in sorted(parts, key=lambda t: -len(t["rooms"])):
            min(out, key=lambda r: sum(len(x["rooms"]) for x in r)).append(t)
        if all(sum(len(x["rooms"]) for x in r) <= wide for r in out):
            return [r for r in out if r]
        n += 1


def blocks(o):
    """[{id, teams: [{id, name, rooms: [{id, role}]}]}], top of the building first: a floor of seats is one team, a floor of staff teams keeps them; small floors share a block."""
    seats = {s["id"]: s for s in o.get("seats", [])}
    staff = {t["id"]: t for t in o.get("staff", [])}
    floors = [f for f in o.get("floors", []) if home.CEO not in f["teams"]]
    on = {t: f["id"] for f in floors for t in f["teams"]}
    rest = {k: f["id"] for f in floors for k in f.get("rest", [])}
    where = {}
    for sid in seats:
        at = sid
        while at in seats and at not in on and at != home.CEO:
            at = seats[at].get("parent")
        if sid != home.CEO:
            where.setdefault(on.get(at) or rest.get("po"), []).append(sid)
    out = []
    for f in floors:
        people = sorted(where.get(f["id"], []), key=lambda s: s != f.get("head"))
        crews = [t for t in staff.values() if on.get(t["id"], rest.get("team")) == f["id"] and t["members"]]
        room = lambda i, role: {"id": i, "role": role}
        mine = [room(i, seats[i]["role"]) for i in people]
        if people:                                       # the crews of a floor with seats sit right after its head
            mine[1:1] = [room(m["id"], "crew") for t in crews for m in t["members"]]
            teams = [{"id": f["id"], "name": f["name"], "rooms": mine}]
        else:
            teams = [{"id": t["id"], "name": t["name"], "rooms": [room(m["id"], "crew") for m in t["members"]]} for t in crews]
        if teams:
            out.append({"id": f["id"], "teams": teams, "staff": not people, "n": sum(len(t["rooms"]) for t in teams)})
    out.sort(key=lambda b: (b["staff"], b["n"]))
    done = []
    for b in out:
        if done and not b["staff"] and not done[-1]["staff"] and done[-1]["n"] + b["n"] <= SMALL:
            done[-1]["teams"] = sorted(done[-1]["teams"] + b["teams"], key=lambda t: -len(t["rooms"]))
            done[-1]["n"] += b["n"]
        else:
            done.append(b)
    return done


def views(bl):
    """{view: {kind, rows bottom first}}: the whole building, and each block for the desk and for the phone."""
    flat = lambda b, rr: [{"block": b["id"], "teams": [{"id": t["id"], "rooms": t["rooms"]} for t in r]} for r in rr]
    out = {"whole": {"kind": "whole", "ceo": home.CEO, "rows": [r for b in bl[::-1] for r in flat(b, rows(b["teams"]))[::-1]]}}
    for b in bl:
        out["desk-" + b["id"]] = {"kind": "desk", "rows": flat(b, rows(b["teams"]))[::-1]}
        thin = [[{**t, "rooms": r}] for t in b["teams"] for r in split(t["rooms"], -(-len(t["rooms"]) // 3), True)]
        out["phone-" + b["id"]] = {"kind": "phone", "rows": flat(b, thin)[::-1]}
    return out


@lru_cache(1)
def scripts():
    """The scripts that draw the pictures, read once."""
    out = b""
    for n in ("bake.py", "house.py", "kit.py", "parts.py", "projects.py", "cast.mjs"):
        with open(os.path.join(TOOL, n), "rb") as f:
            out += f.read()
    return out


def signature(view):
    """What a view's pictures depend on: its rooms and the scripts that draw them."""
    return hashlib.sha1(json.dumps(view, sort_keys=True).encode() + scripts()).hexdigest()[:10]


def baked():
    """{view: its cut} of the pictures there are."""
    try:
        with open(os.path.join(ART, "index.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def pictures():
    """Changes whenever a new picture is ready."""
    try:
        return os.stat(os.path.join(ART, "index.json")).st_mtime_ns // 1000000
    except OSError:
        return 0


def bake(want):
    """Starts the bake in the background when the team no longer matches the pictures; once per team, again after TRY_AGAIN_S when it failed."""
    have = baked()
    stale = {n: v for n, v in want.items() if have.get(n, {}).get("sig") != v["sig"]}
    if not stale:
        return False
    plan = os.path.join(ART, "plan.json")
    with lock:
        body = json.dumps(want)
        try:
            with open(plan) as f:
                tried = f.read() == body and time.time() - os.path.getmtime(plan) < TRY_AGAIN_S
        except OSError:
            tried = False
        if not tried:
            os.makedirs(ART, exist_ok=True)
            with open(plan, "w") as f:
                f.write(body)
            subprocess.Popen(["systemd-run", "--user", "--collect", "--quiet", "--unit", "office-bake-%d" % time.time(), "--setenv", "PATH=" + BIN + ":" + os.environ.get("PATH", ""),
                              "python3", os.path.join(TOOL, "bake.py"), plan, ART], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


# the people in it, in Home's words

def sentence(row, area):
    """Home's line about someone without the project or rank it starts with."""
    s = row["line"]
    s = s[len(area) + 2:] if area and s.startswith(area + ", ") else s
    return s[:1].upper() + s[1:]


def details(p, o, seats):
    """What a card tells beyond the room: about, last run, report, next run, workers, files held."""
    r = p.get("runner", {}) if p["id"] in seats else p
    last = r.get("last") or {}
    end = home.stamp(last.get("end", ""))
    out = {"about": p.get("about", ""), "report": re.sub(r"^(\d[\dT:Z -]*)?\W*did\W+", "", (r.get("report") or "").replace("**", "").strip(), flags=re.I)[:600]}
    if end:
        out["last"] = "%s, %s" % (home.clock(end), "finished well" if str(last.get("exit", "")) in ("", "0") else "failed")
    if p.get("on") and p.get("next"):
        out["next"] = home.clock(home.stamp(p["next"]))
    if p.get("schedule") and p["schedule"] != "on demand":
        out["schedule"] = p["schedule"]
    return {k: v for k, v in out.items() if v}


def job(label):
    """{name, job} of a worker's label: its ticket and what the brief calls it, without the project in front."""
    t = re.match(r"[A-Z]+\d+[a-z]?", label)
    title = (home.brief_title(t[0]) if t else "") or label[t.end() if t else 0:]
    return {"name": t[0] if t else "Worker", "job": home.clause(title.split(": ", 1)[-1], 60)}


def workers(o):
    """{seat id: [{name, job, since}]} of everyone who works for a seat now, the CEO's own agents under him."""
    out = {}
    for s in o.get("sessions", []):
        if not s.get("seat") and s.get("state") == "working" and s.get("parent") and s["parent"] != "owner" and "pid" in s:
            out.setdefault(s["parent"], []).append({**job(s.get("name") or ""), "since": home.clock(s["since"]) if s.get("since") else ""})
    for a in o.get("agents", {}).get("subagents", []):
        if a["state"] == "working":
            out.setdefault(home.CEO, []).append({**job(a["label"]), "since": home.clock(home.stamp(a["started"])), "doing": a.get("doing", "")})
    return out


def compose():
    page = home.compose()
    o = home.slow_parts()[0]
    seats = {s["id"]: s for s in o.get("seats", [])}
    folk = {**{m["id"]: {**m, "status": t.get("status")} for t in o.get("staff", []) for m in t["members"]}, **seats}
    asks, crew = {n["who"]: n for n in page["needs"][::-1]}, workers(o)
    claims = o.get("agents", {}).get("claims", [])
    def person(i, role):
        p, row = folk[i], page["people"].get(i, {"line": "", "on": False})
        area = p.get("area") or ("" if role == "ceo" else p.get("rank", ""))
        n = asks.get(i)
        state = "need" if n else "work" if row["on"] else "away" if p.get("status") else "rest"
        read = next((x for x in page["read"] if x["who"] == i), None)
        line = "Asked " + home.at(n["t"]) if n else "Waits for your reply" if read else (p["status"]["label"] + (", " + home.clock(home.stamp(p["status"]["since"])) if p["status"].get("since") else "")) if state == "away" else sentence(row, area)
        call = row["on"] and "on call" in row["line"]
        return {"id": i, "name": p["name"], "title": p.get("area") or p["name"], "rank": p.get("rank", ""), "role": role, "state": state, "call": call, "line": line,
                "chat": i in seats, "workers": crew.get(i, []), **details(p, o, seats)}
    bl = blocks(o)
    plan = views(bl)
    want = {n: {**v, "sig": signature(v)} for n, v in plan.items()}
    ceo = person(home.CEO, "ceo") if home.CEO in seats else None
    if ceo and claims:
        ceo["files"] = "Held by " + ", ".join(c.split(" · ")[0] for c in claims[-8:])
    return {"ceo": ceo, "blocks": [{"id": b["id"], "teams": [{"id": t["id"], "name": t["name"], "rooms": [person(r["id"], r["role"]) for r in t["rooms"]]} for t in b["teams"]]} for b in bl],
            "views": plan, "needs": page["needs"], "working": page["working"], "of": len(page["people"]), "parts": page["parts"], "pictures": pictures(), "drawing": bool(ceo and not o.get("error")) and bake(want), **({"error": o["error"]} if o.get("error") else {})}


@route("GET", "/api/building")
def building_route(h, path):
    if not trusted(h.client_address[0], h.headers.get("X-Forwarded-For")):
        return h.json({"error": "tailnet only"}, 403)
    h.json(compose())


@route("GET", "/api/building/art")
def index_route(h, path):
    """Where every room is in the pictures."""
    h.json(baked())


@route("GET", "/api/building/rooms")
def rooms_route(h, path):
    """Whose room holds which thing in the live building; written by tools/office/things.py, not in git."""
    try:
        with open(os.path.join(ART, "rooms.json")) as f:
            h.json(json.load(f))
    except OSError:
        h.json({})


@route("GET", "/api/building/art/", prefix=True)
def art_route(h, path):
    """A picture; its name changes with its content, so it is kept for good."""
    full = os.path.join(ART, os.path.basename(path))
    if not full.endswith(".webp") or not os.path.isfile(full):
        return h.send(404, b"not found\n", "text/plain")
    with open(full, "rb") as f:
        h.send(200, f.read(), "image/webp", cache="max-age=31536000, immutable")
