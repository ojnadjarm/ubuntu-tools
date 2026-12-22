"""The new Home (/new): GET /api/home is the whole page as words (nine agents, what needs him, sites, drops, machine); POST /api/home/answer is his reply to one need."""
import glob, json, os, re, subprocess, time, urllib.parse, urllib.request
from datetime import datetime, timedelta
from dash.cache import cached, forget, lock, swr
from dash.env import BIN, HERE, HOME, run
from dash.routes import route
from dash.services import chat, office, sites, system, todo

AGENTS_DIR = os.path.join(HOME, "agents")
BRIEFS = os.path.join(HOME, "agent-work", "briefs")
HIDDEN = os.path.join(HERE, "state", "home-later.json")
SLICES = 9
HEALTH = 8481
QUIET_S = 60
LATER_S, ANSWERED_S, CHAT_S = 3 * 3600, 86400, 3 * 86400
CEO = "orchestrator"
COUNT = "no one two three four five six seven eight nine".split()
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
SITE_NAMES = {"ailearning": "AI Learning", "Moodle 5.2 sandbox": "Sandbox"}
OWN_TABS = ("Dashboard", "Drop folder", "Health", "Finances", "MailHog")
FAILED = re.compile(r"^agent (\S+) failed\b")
DECISION = re.compile(r"(?<![/\w])(go|drop)\b(?!/)|tell the orchestrator:", re.I)
YES_NO = re.compile(r"\byes/no\b|\b(go|ok|okay|yes)\s*\?", re.I)


# words

def stamp(iso):
    """Unix time of an ISO string, 0 when there is none."""
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return 0


def clock(t, now=None):
    """A moment in words: 14:05 today, else yesterday, tomorrow 04:30, Thursday 09:30, 2 January."""
    d, n = datetime.fromtimestamp(t), datetime.fromtimestamp(now or time.time())
    days = (d.date() - n.date()).days
    if days == 0:
        return d.strftime("%H:%M")
    if days == -1:
        return "yesterday"
    if days == 1:
        return "tomorrow " + d.strftime("%H:%M")
    if 1 < days < 7:
        return DAYS[d.weekday()] + d.strftime(" %H:%M")
    return "%d %s" % (d.day, d.strftime("%B"))


def at(t):
    """clock() after a verb: at 14:05, yesterday, on Thursday 09:30."""
    w = clock(t)
    return ("at " if w[2:3] == ":" else "" if w[0].islower() else "on ") + w


def since(t):
    return "Rests since " + clock(t) if t else "Rests"


def clause(text, n=44):
    """The first clause of a text, cut on a word at n characters."""
    s = re.split(r"[:;,.](?:\s|$)|\s[-–—·\[(]|\s->", text.strip())[0].strip()
    s = s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
    return s[:1].upper() + s[1:]


def read_title(ticket):
    """The title of a ticket's brief without its number, "" when there is none."""
    for p in sorted(glob.glob(os.path.join(BRIEFS, ticket + "-*.md"))):
        with open(p, errors="replace") as f:
            m = re.match(r"#\s*%s\s*[·:—-]\s*(.+)" % ticket, f.readline())
        if m and "reserved" not in m[1]:
            return m[1].strip()
    return ""


def brief_title(ticket):
    return cached("brief " + ticket, 600, lambda: read_title(ticket), empty="")


# the agents

def people(o):
    """Every agent as {id, name, state on|off, line, short, at}, in a fixed order: DarkSaddler, his workers, the managers, the staff."""
    out, sess = [], o.get("sessions", [])
    subs = [a for a in o.get("agents", {}).get("subagents", []) if a["state"] == "working"]
    working = lambda sid: any(s.get("seat") == sid and s["state"] == "working" for s in sess)
    for s in o.get("seats", []):
        r = s.get("runner", {})
        if s["id"] == CEO:
            n = len(subs)
            line = "Leads %s worker%s" % (COUNT[n] if n < 10 else n, "" if n == 1 else "s") if n else "At work" if working(CEO) else "Waits for you"
            out.append({"id": CEO, "name": s["name"], "on": bool(n) or working(CEO), "line": line, "at": time.time()})
            for a in sorted(subs, key=lambda a: a["started"]):
                t = re.match(r"[A-Z]+\d+[a-z]?", a["label"])
                job = clause((brief_title(t[0]) if t else "") or a["label"][t.end() if t else 0:])
                out.append({"id": a["id"], "name": t[0] if t else "Worker", "on": True, "line": job, "at": time.time()})
            continue
        jobs = [x for x in sess if x.get("started_by", "").startswith("po-%s-T" % s["id"]) and x["state"] == "working"]
        end = stamp(r.get("last", {}).get("end", ""))
        if jobs:
            t = jobs[0]["started_by"].rsplit("-", 1)[1]
            line = clause(brief_title(t)) or "At work on " + s["area"]
        elif working(s["id"]) or r.get("state") == "running":
            line = "At work on " + s["area"]
        else:
            line = None
        out.append({"id": s["id"], "name": s["name"], "on": bool(line), "line": line or "%s, %s" % (s["area"], since(end).replace("R", "r", 1)),
                    "short": line or s["area"], "at": time.time() if line else end})
    for t in o.get("staff", []):
        for m in t["members"]:
            end, service = stamp(m.get("last", {}).get("end", "")), m.get("kind") == "service"
            row = {"id": m["id"], "name": m["name"], "on": m["state"] == "running", "at": end}
            if m.get("health") == "bad" and end:
                row["line"] = "Last run failed " + at(end)
            elif row["on"]:
                row["line"] = "%s, on call" % m["rank"] if service else "At work as %s" % m["rank"]
                row["short"] = "On call" if service else "At work"
            elif m.get("next"):
                row["short"] = "Back " + at(stamp(m["next"]))
                row["line"] = "%s, back %s" % (m["rank"], at(stamp(m["next"])))
            else:
                row["line"] = "%s, %s" % (m["rank"], since(end).replace("R", "r", 1))
                row["short"] = since(end)
            out.append(row)
    return out


def crew(everyone, asking):
    """The nine that get a slice: DarkSaddler, whoever waits for him, whoever works, then the last ones to finish; always in the same order."""
    rank = lambda p: (p["id"] != CEO, p["id"] not in asking, not p["on"], -p["at"])
    keep = {id(p) for p in sorted(everyone, key=rank)[:SLICES]}
    return [p for p in everyone if id(p) in keep]


# what needs him

def hidden():
    """{need id: unix time it stays away until}: put off with Later, or answered and not closed yet."""
    try:
        with open(HIDDEN) as f:
            return {k: t for k, t in json.load(f).items() if t > time.time()}
    except (OSError, ValueError):
        return {}


def hide(nid, seconds):
    with lock:
        now = dict(hidden(), **{nid: int(time.time() + seconds)})
        with open(HIDDEN + ".tmp", "w") as f:
            json.dump(now, f)
        os.replace(HIDDEN + ".tmp", HIDDEN)


def picks():
    """{push id: (seat, file, record)} of the questions with buttons that nobody has answered."""
    out = {}
    for p in glob.glob(os.path.join(AGENTS_DIR, "po-*", "state", "picks", "*.json")):
        try:
            with open(p) as f:
                r = json.load(f)
        except (OSError, ValueError):
            continue
        if r.get("push") and not r.get("answer"):
            out[r["push"]] = (p.split(os.sep)[-4][3:], p, r)
    return out


def needs(st, seats):
    """Everything that waits for him, oldest first: his to-dos, questions and alarms pushed in 24 h, chat messages that ask (`read`: he saw it and has not replied). A failed unit is the machine line's."""
    out, ask, seen = [], picks(), system.resolved()
    pushes = {n["id"]: n for n in st["verdict"]["needs"] if n["kind"] in ("ask", "push")}
    for e in st["events_all"]:
        if e["kind"] == "push" and system.push_key(e) in ask and system.push_key(e) not in seen:
            pushes.setdefault(system.push_key(e), {"kind": "ask", "t": e["t"], "text": e["text"], "id": system.push_key(e)})
    for n in pushes.values():
        text = n["text"].replace("\\n", "\n")
        m, failed = re.match(r"^\[([a-z0-9-]+)\]\s*(?:to you:\s*)?", text), FAILED.match(text)
        who = m[1] if m and m[1] in seats else failed[1] if failed else CEO
        body = text[m.end():] if m else text
        if len(text) >= 199 and body[-1] not in ".?!…":
            body += "…"
        opts = [{"k": k, "label": v} for k, v in ask[n["id"]][2]["options"].items()] if n["id"] in ask else []
        kind = "pick" if opts else "yes" if n["kind"] == "ask" and YES_NO.search(body) else n["kind"]
        out.append({"id": n["id"], "who": who, "kind": "failed" if failed else kind, "t": stamp(n["t"]), "text": body, "options": opts})
    for i in todo.checked()[0]:
        go = DECISION.search(i["text"] + "\n" + i["how"])
        out.append({"id": "todo-" + i["id"], "who": CEO, "kind": "go" if go else "todo", "t": stamp(i["added"]), "text": i["text"], "how": i["how"], "options": []})
    rows = chat.chat_store.recent(chat.OWNER, limit=60)
    replied = {m["ch"]: m["id"] for m in sorted(rows, key=lambda m: m["id"]) if m["from"] == chat.OWNER}
    for m in rows:
        pair = m["ch"][3:].split("--") if m["ch"].startswith("dm-") else []
        if chat.OWNER in pair and m["from"] != chat.OWNER and (m["kind"] == "ask" or m.get("needs")) and \
                m["id"] > max(replied.get(m["ch"], 0), (time.time() - CHAT_S) * 1000):
            out.append({"id": "chat-%s-%d" % (m["ch"], m["id"]), "who": m["from"], "kind": "chat", "t": m["id"] / 1000, "text": m["text"][:400], "options": [],
                        "read": m["id"] <= (chat.chat_store.cursor(chat.OWNER, m["ch"]) or 0)})
    return sorted(out, key=lambda n: n["t"])


# sites, drops, machine

def drops():
    """The newest drops by name; the address is the drop's own page, else its files. What he put away stays out."""
    from dash.services import drops as every  # drops imports this module
    quote = urllib.parse.quote
    return [{"name": clause(d["name"], 30), "url": d["site"] or "/new/drop?p=" + (quote(d["id"], "") if d["dir"] else "#" + quote(d["id"], "")), "t": d["t"]}
            for d in every.listing() if not d["away"]]


def machine(st, everyone):
    """{word, detail, bad}: the machine in one line."""
    sec = st["status"].get("sections", {})
    val = lambda s, k: sec.get(s, {}).get(k, {}).get("value", "")
    num = lambda s: (re.search(r"\d+", s) or [""])[0]
    fails = [(s, k, v["value"]) for s, items in sec.items() for k, v in items.items() if v.get("state") == "FAIL"]
    detail = []
    if fails:
        s, k, v = fails[0]
        unit = re.search(r"(?:user:|system:)?([\w@.-]+)\.(?:service|timer)", v)
        word = "One service failed" if num(v) in ("", "1") else "%s services failed" % num(v) if k == "failed_units" else "%s needs a look" % s.capitalize()
        detail = [unit[1].replace("@", " ") if unit else "%s %s" % (k.replace("_", " "), v)[:60]]
    else:
        word = "Runs well" if sec else "No reading"
    temp, disk = num(val("resources", "temp_max")), num(val("resources", "disk_root"))
    detail += [temp + "°"] if temp else []
    detail += ["disk %s%% full" % disk] if disk else []
    saved = next((p["at"] for p in everyone if p["id"] == "fleet-backup"), 0)
    more = "backed up " + at(saved) if saved else ""
    return {"word": word, "detail": ", ".join(detail), "more": more, "bad": bool(fails), "temp": temp}


asked = 0


def slow_parts():
    """(office, drops) from the last reading while a new one runs; after a quiet minute the page waits for the new one."""
    global asked
    if time.time() - asked > QUIET_S:
        forget("office", "home drops")
    asked = time.time()
    got = swr({"office": (office.office_payload, office.EMPTY, office.OFFICE_TTL), "home drops": (drops, [], 30)})
    return got["office"], got["home drops"]


def compose():
    st = system.payload()
    st["events_all"] = system.swr({"events": system.BLOCKS["events"]})["events"]
    o, dr = slow_parts()
    everyone = people(o)
    by_id = {p["id"]: p for p in everyone}
    seats = {s["id"] for s in o.get("seats", [])}
    away, every = hidden(), needs(st, seats)
    for n in every:
        n["who"] = n["who"] if n["who"] in by_id else CEO
        n["name"] = by_id.get(n["who"], {}).get("name", "DarkSaddler")
    read = [n for n in every if n.get("read") and n["id"] not in away]
    every = [n for n in every if not n.get("read")]
    now = [n for n in every if n["id"] not in away]
    later = [n for n in every if n["id"] in away and away[n["id"]] - time.time() <= LATER_S]
    lines = {p["id"]: {"line": p["line"], "on": p["on"]} for p in everyone}
    nine = crew(everyone, {n["who"] for n in now + later})
    for p in nine:
        mine = [n for n in now if n["who"] == p["id"]]
        put = [away[n["id"]] for n in later if n["who"] == p["id"]]
        if mine:
            p.update(hot=True, line="Asked " + at(mine[0]["t"]), short="Since " + clock(mine[0]["t"]))
        elif put:
            p.update(line="Asks again " + at(min(put)), short="Again " + clock(min(put)))
        p["href"] = "/new/chat/" + (p["id"] if p["id"] in seats else CEO)
    live = [s for s in st["sites"] if s.get("group") in ("mine", "moodle") and s["state"] == "up" and s.get("url") and s["name"] not in OWN_TABS]
    mc = machine(st, everyone)
    busy = sum(p["on"] and "on call" not in p["line"] for p in everyone)
    today = sum(1 for d in dr if datetime.fromtimestamp(d["t"]).date() == datetime.now().date())
    unread = sum(c.get("unread", 0) for c in chat.chat_store.channels(chat.OWNER) if chat.OWNER in c["ch"][3:].split("--"))
    tidy = by_id.get("memory-keeper", {}).get("at", 0)
    return {"crew": [{k: p[k] for k in ("id", "name", "on", "hot", "line", "short", "href") if k in p} for p in nine], "needs": now, "read": read, "people": lines, "working": busy,
            "sites": [{"name": SITE_NAMES.get(s["name"], s["name"]), "url": s["url"]} for s in live[:5]],
            "drops": [{"name": d["name"], "url": d["url"], "when": clock(d["t"])} for d in dr[:3]],
            "machine": mc,
            "parts": {"office": "%d at work" % busy, "chat": "%d new" % unread if unread else "all read",
                      "sites": "%d live" % len(live), "drop": "%d today" % today if today else "last one " + clock(dr[0]["t"]) if dr else "empty",
                      "vitals": (mc["temp"] + "°, " if mc["temp"] else "") + mc["word"][:1].lower() + mc["word"][1:],
                      "memory": "tidied " + at(tidy) if tidy else ""}}


@route("GET", "/new")
def page_route(h, path):
    h.static("/static/new/index.html")


@route("GET", "/new/", prefix=True)
def part_route(h, path):
    """/new/<name> is static/new/<name>.html."""
    h.static("/static/new/%s.html" % os.path.basename(path.rstrip("/")))


@route("GET", "/api/home")
def home_route(h, path):
    h.json(compose())


@route("GET", "/new/health")
def health_route(h, path):
    """The new bar's Health tab: the new page at /new/ on the health port once it answers, today's until then."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/new/" % HEALTH, timeout=2) as r:
            new = r.status == 200
    except OSError:
        new = False
    h.redirect("https://%s:%d/%s" % (sites.PUBLIC_HOST, sites.SITES[HEALTH][3], "new/" if new else ""))


# his answer

def say(seat, text):
    """His words in his chat with a seat, which wakes it; the guard's reason when they are held."""
    ch = chat.chat_store.dm(chat.OWNER, seat)
    ok, why = chat.chat_guard.check(text, chat.OWNER, ch, (), [])
    if not ok:
        raise ValueError("Held back: " + why)
    msg = {"ch": ch, "from": chat.OWNER, "text": text, "re": None}
    chat.chat_dispatch.dispatch({**msg, "id": chat.chat_store.post(msg), "to": [], "kind": "msg", "hop": 0})


def resolve(nid, how):
    """Takes a push off the need list, with an undo in the ledger; hidden here even when the ledger does not know it."""
    hide(nid, ANSWERED_S)
    subprocess.run([os.path.join(BIN, "pc-need"), "resolve", nid, "--fixed", how, "--apply"], capture_output=True, timeout=60,
                   env=dict(os.environ, PATH=BIN + ":" + os.environ.get("PATH", ""), AGENT_NAME="home"))


def pick(nid, key):
    """His tap on one of a manager's buttons, filed as po-picks files a tap on the phone; returns the option's label."""
    seat, path, r = picks()[nid]
    label = r["options"][key]
    text = "Owner pick %s: %s = %s (question: %s)" % (r["id"], key, label, r["msg"])
    if not run([os.path.join(BIN, "po-ask"), seat, "--from", "pick", "--channel", "ntfy", "--owner", "--copy", text]).strip():
        raise ValueError("%s did not take it" % seat)
    r["answer"] = {"key": key, "at": datetime.now().astimezone().isoformat(timespec="seconds")}
    with open(path + ".tmp", "w") as f:
        json.dump(r, f, indent=2)
    os.replace(path + ".tmp", path)
    return label


def answer(n, act, key, text, seats):
    """Carries his answer to need n to whoever asked, and takes it off the list."""
    if act == "later":
        return hide(n["id"], LATER_S)
    seat = n["who"] if n["who"] in seats else CEO
    about = n["text"].split("\n")[0][:160]
    if act == "pick":
        resolve(n["id"], "owner picked %s (Home)" % pick(n["id"], key))
    elif act == "fix":
        say(CEO, "Please look into this and fix it: " + about)
        resolve(n["id"], "owner asked for a fix (Home)")
    elif act == "seen" and n["kind"] == "todo":
        todo.owner_todo.done(n["id"][5:], "tapped Done on Home", "dashboard", HOME)
    elif act == "seen" and n["kind"] == "chat":
        hide(n["id"], CHAT_S)
    elif act == "seen":
        resolve(n["id"], "owner has seen it (Home)")
    elif act == "say" and text.strip():
        if n["kind"] in ("go", "todo"):
            say(CEO, n["id"][5:] + " " + text.strip())
            hide(n["id"], ANSWERED_S)
        else:
            say(seat, "%s\n(my answer to: %s)" % (text.strip(), about))
            if n["kind"] == "chat":
                ch, mid = n["id"][5:].rsplit("-", 1)
                chat.chat_store.mark(chat.OWNER, ch, int(mid))
            else:
                resolve(n["id"], "owner answered on Home: " + text.strip()[:80])
    else:
        raise ValueError("Nothing to send")


@route("POST", "/api/home/answer")
def answer_route(h, path):
    """{id, act: pick|say|fix|seen|later, key, text}, his login only; replies with the page after it."""
    if not chat.is_owner(h):
        return h.json({"error": "Only your own login can answer. Open this page at its https address."}, 403)
    b = h.body_json(chat.BODY_LIMIT, {})
    page = compose()
    n = next((n for n in page["needs"] + page["read"] if n["id"] == b.get("id")), None)
    if not n:
        return h.json({"error": "That one is already settled."}, 409)
    try:
        answer(n, b.get("act"), b.get("key"), str(b.get("text") or ""), {s["id"] for s in office.office_payload()["seats"]})
    except (KeyError, ValueError, OSError, subprocess.TimeoutExpired) as e:
        return h.json({"error": str(e)}, 400)
    h.json(compose())
