"""The new Drop and Sites pages (/new/drop, /new/sites): GET /api/drops is every drop with its name, work, picture and age; POST /api/drops/away puts one aside or back."""
import functools, glob, os, re, shutil, subprocess, time, urllib.parse
from PIL import Image
from dash.cache import cached, lock
from dash.env import HERE, PUBLIC_HOST
from dash.routes import route
from dash.services import files, home, office
from dash.services.sites import SITES

AWAY = ".away"                                   # in ~/drop: one name a line, so an agent can put a refused picture aside with echo
COVERS = os.path.join(HERE, "state", "covers")   # <drop>.jpg, a photo of its page taken by tools/cover.mjs
SETTLED_S = 120
OWN_WORK = {"taste": "Dashboard", "orchestrator": "Dashboard"}
PICTURES = 4


def away():
    """The names put aside, in the order they went."""
    try:
        with open(os.path.join(files.DROP, AWAY), encoding="utf-8") as f:
            return [n for n in map(str.strip, f) if n]
    except OSError:
        return []


def put_away(name, on):
    with lock:
        names = [n for n in away() if n != name] + ([name] if on else [])
        path = os.path.join(files.DROP, AWAY)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write("".join(n + "\n" for n in names))
        os.replace(path + ".tmp", path)


def read_work(name):
    """The memory domain of the brief a drop came from (its ticket's, else the newest brief that names the folder), "" when there is none."""
    own = sorted(glob.glob(os.path.join(home.BRIEFS, glob.escape(name) + "-*.md")))
    for p in own or sorted(glob.glob(os.path.join(home.BRIEFS, "*.md")), key=os.path.getmtime, reverse=True)[:200]:
        with open(p, errors="replace") as f:
            text = f.read()
        m = re.search(r"^Memory:.*?memory load ([\w-]+)", text, re.M)
        if m and (own or "drop/%s" % name in text):
            return m[1]
    return ""


def work(name):
    """The work a drop belongs to, by the name he calls it."""
    d = cached("drop work " + name, 600, lambda: read_work(name), empty="")
    seats = cached("office", office.OFFICE_TTL, office.office_payload, empty=office.EMPTY).get("seats", [])
    area = next((s.get("area") for s in seats if s["id"] == d), None)
    return OWN_WORK.get(d) or area or d.replace("-", " ").capitalize()


def tree(path):
    """(relative path, kind, bytes) of every visible file under a folder, newest first."""
    out = []
    for d, dirs, names in os.walk(path):
        dirs[:] = [n for n in dirs if not n.startswith(".")]
        for n in names:
            p = os.path.join(d, n)
            if not n.startswith(".") and os.path.isfile(p) and not os.path.islink(p):
                st = os.stat(p)
                out.append((st.st_mtime, os.path.relpath(p, path), files.KINDS.get(os.path.splitext(n)[1].lower(), "file"), st.st_size))
    return [f[1:] for f in sorted(out, reverse=True)]


@functools.lru_cache(4096)
def tall(path, mtime):
    """True for a picture higher than wide, which a tile would cut."""
    try:
        with Image.open(path) as im:
            return im.height > im.width
    except (OSError, ValueError):
        return False


def page_of(path):
    """The folder in a drop that holds its page: "" for the drop itself, a subfolder's name, or None."""
    if os.path.isfile(os.path.join(path, "index.html")):
        return ""
    subs = [d for d in glob.glob(os.path.join(path, "*")) if os.path.isfile(os.path.join(d, "index.html"))]
    return os.path.basename(max(subs, key=os.path.getmtime)) if subs else None


def cover(name, sub, t):
    """The address of the photo of a drop's page, "" until there is one."""
    shot, page = os.path.join(COVERS, name + ".jpg"), os.path.join(files.DROP, name, sub, "index.html")
    try:
        taken = os.path.getmtime(shot)
    except OSError:
        taken = 0
    if taken < os.path.getmtime(page) and time.time() - t > SETTLED_S:
        cached("drop cover", 15, lambda: shoot(shot, page_url(name, sub)))
    return "/api/drops/cover/%s?t=%d" % (urllib.parse.quote(name), taken) if taken and os.path.getsize(shot) else ""


def shoot(shot, url):
    """One photo at a time, outside this unit's memory: the fixed unit name refuses a second one. The touch means tried."""
    os.makedirs(COVERS, exist_ok=True)
    r = subprocess.run(["systemd-run", "--user", "--quiet", "--collect", "--unit=drop-cover", "--nice=15", "-p", "MemoryMax=1500M", "-p", "RuntimeMaxSec=90",
                    shutil.which("node") or "node", os.path.join(HERE, "tools", "cover.mjs"), url, shot], capture_output=True, timeout=10)
    if r.returncode == 0:
        open(shot, "a").close()
        os.utime(shot)


def page_url(name, sub):
    return "https://%s:%d/%s/" % (PUBLIC_HOST, SITES[8070][3], urllib.parse.quote(os.path.join(name, sub).rstrip("/")))


def listing():
    """Every drop that holds something, newest first."""
    when = {f["name"]: f["mtime"] for f in files.drop()["files"]}
    aside, out = set(away()), []
    for i in files.ls_dir("")[1].get("items", []):
        name = i["name"]
        path = os.path.join(files.DROP, name)
        inside = tree(path) if i["dir"] else [("", i["kind"], i["bytes"])]
        if not inside:
            continue
        sub = page_of(path) if i["dir"] else None
        about = i.get("about") or (files.folder_info(os.path.join(path, sub), name + "/" + sub)["about"] if sub else "")
        ticket = home.brief_title(name) if i["dir"] else ""
        shown = [f for f in inside if f[1] in ("image", "video")]
        shown = [f for f in shown if os.sep not in f[0]] or ([] if sub is not None else shown)
        kinds = [f[1] for f in shown]
        shown = sorted(shown[:3 * PICTURES], key=lambda f: f[1] == "image" and tall(os.path.join(path, f[0]) if f[0] else path, when[name]))
        photo = cover(name, sub, when[name]) if sub is not None else ""
        out.append({"id": name, "name": about or ticket or name, "about": ticket if about else "", "work": work(name) if i["dir"] else "",
                    "t": when[name], "site": page_url(name, sub) if sub is not None else "", "dir": i["dir"], "cover": photo,
                    "shown": [{"path": os.path.join(name, f[0]).rstrip("/"), "kind": f[1]} for f in shown[:PICTURES]],
                    "names": [f[0] or name for f in inside[:PICTURES]], "count": len(inside), "images": kinds.count("image"), "videos": kinds.count("video"), "bytes": sum(f[2] for f in inside), "away": name in aside})
    return sorted(out, key=lambda d: -d["t"])


@route("GET", "/new/drop")
def drop_page(h, path):
    h.static("/static/new/drop.html")


@route("GET", "/new/sites")
def sites_page(h, path):
    h.static("/static/new/sites.html")


@route("GET", "/api/drops")
def drops_route(h, path):
    h.json({"drops": listing(), "base": page_url("", "").rstrip("/") + "/"})


@route("GET", "/api/drops/cover/", prefix=True)
def cover_route(h, path):
    h.static("/state/covers/" + os.path.basename(urllib.parse.unquote(path)) + ".jpg")


@route("POST", "/api/drops/away")
def away_route(h, path):
    """{id, away: true|false}: trusted like a delete, and lighter, since it only moves the drop to its own list."""
    b = h.body_json(4096, {})
    hit = files.entry_path(b.get("id"))
    if not hit or os.sep in hit[0] or not os.path.lexists(hit[1]):
        return h.json({"error": "no such drop"}, 404)
    put_away(hit[0], b.get("away") is True)
    h.json({"ok": True})
