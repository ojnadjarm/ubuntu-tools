"""Every listener worth a link: ss + docker ps + an HTTP probe per port."""
import glob, ipaddress, json, os, re, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit
from dash.env import HOME, PUBLIC_HOST, run
from dash.routes import route

# port -> (name, what it is, scheme, tailnet https port if tailscale serve fronts it, group)
# group: a SITES screen group for things a person opens in a browser, None for plumbing
SITES = {
    19998: ("Dashboard", "this page: the machine's control panel", "http", 8498, "mine"),
    8070: ("Drop folder", "files you asked for, pull them from the phone", "http", 8470, "mine"),
    8072: ("Local sites", "GitHub Pages mirror (sites.service)", "http", 8472, "mine"),
    8481: ("Health", "your health page · private, tailnet only", "http", 8480, "mine"),
    8644: ("The Eye", "talk to the eye from the phone", "https", 8644, "mine"),
    8052: ("Moodle 5.2", "the dev site, 17 fixture charts", "http", 8452, "moodle"),
    8053: ("Moodle 5.3", "the 5.3 dev site", "http", 8453, "moodle"),
    8054: ("Moodle 5.2 sandbox", "the agents' copy of 5.2, free to break", "http", 8454, "moodle"),
    8025: ("MailHog", "every mail the Moodle sites send, caught here", "http", None, "moodle"),
    19999: ("Netdata", "live machine metrics, per second", "http", 8499, "metrics"),
    8642: ("Eye bridge", "the body's local API", None, None, None),
    8643: ("Eye sandbox", "a hand-run body (body-sandbox)", None, None, None),
    4444: ("Selenium", "behat grid", "http", None, None),
    1025: ("MailHog SMTP", "mail sink", None, None, None),
    5452: ("Moodle 5.2 DB", "postgres", None, None, None),
    5453: ("Moodle 5.3 DB", "postgres", None, None, None),
    5454: ("Moodle 5.2 sandbox DB", "postgres", None, None, None),
    5900: ("Selenium VNC", "raw VNC", None, None, None),
    80: ("Moodle proxy", "shared nginx front", None, None, None),
}
# port -> the sites one static server holds under paths: one row each, probed on its own path
PAGES = {
    8072: (("/ailearning/", "ailearning", "the AI learning site, GitHub Pages build"),
           ("/portfolio/", "Portfolio", "the portfolio site, GitHub Pages build")),
}
# the one test site, pinned on Overview: (path under the 8072 front, name)
TEST_SITE = (("/ailearning/", "index"), ("/ailearning/board/", "lesson board"))
# secret pages: dashboard path that redirects to the link -> (CLI printing the link, name, what); the link never enters /api/status
SECRETS = {
    "/finance": (["finance-month", "link"], "Finances", "your monthly money page · private, tailnet only"),
}
# the same kind of link for the new tab bar only: no row on today's pages
BAR_SECRETS = {"/new/finance": ["finance-month", "link", "new"]}
# port -> (user, config.env key holding its password): dev sites with a login
LOGINS = {8052: ("admin", "MOODLE_ADMIN_PASSWORD"), 8053: ("admin", "MOODLE_ADMIN_PASSWORD"),
          8054: ("admin", "MOODLE_ADMIN_PASSWORD")}
TAILNET = (ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48"))
# infrastructure that is never a "site": ssh, dns, cups, statsd, the tailscale serve https fronts
SKIP_PORTS = {22, 53, 631, 8125, 8452, 8453, 8454, 8470, 8472, 8498, 8499}


SS = ["ss", "-Hltnup"]
LISTENERS_CACHE = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "pc-cache", "listeners")
LISTENERS_TTL = 60


def ss_lines():
    """Root `ss -Hltnup` through the 60 s file cache shared with pc-net; unprivileged ss when sudo is refused."""
    try:
        ts, _, body = open(LISTENERS_CACHE).read().partition("\n")
        if 0 <= time.time() - int(ts) < LISTENERS_TTL:
            return body
    except (OSError, ValueError):
        pass
    body = run(["sudo", "-n"] + SS, 10)
    if not body:
        return run(SS, 10)
    try:
        os.makedirs(os.path.dirname(LISTENERS_CACHE), exist_ok=True)
        tmp = "%s.%d" % (LISTENERS_CACHE, os.getpid())
        with open(tmp, "w") as fh:
            fh.write("%d\n%s" % (time.time(), body))
        os.replace(tmp, LISTENERS_CACHE)
    except OSError:
        pass
    return body


def listeners():
    """port -> {pid, proc, loopback} for every IPv4/IPv6 TCP listener in this user's view; loopback = bound to loopback only."""
    out = {}
    for line in ss_lines().splitlines():
        f = line.split()
        if len(f) < 5 or f[0] != "tcp":
            continue
        m = re.match(r"\[?([^\]%]*?)(?:%[^\]]*)?\]?:(\d+)$", f[4])
        if not m:
            continue
        port = int(m.group(2))
        pm = re.search(r'\("([^"]+)",pid=(\d+)', line)
        cur = out.setdefault(port, {"port": port, "pid": None, "proc": "", "loopback": True})
        cur["loopback"] = cur["loopback"] and is_loopback(m.group(1))
        if pm and not cur["pid"]:
            cur["pid"], cur["proc"] = int(pm.group(2)), pm.group(1)
    return out


def is_loopback(host):
    """True for a loopback bind address; the wildcard '*' and anything unparsable are not."""
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def proc_started(pid):
    try:
        return time.time() - (os.path.getmtime("/proc/%d" % pid))
    except OSError:
        return None


def proc_unit(pid):
    try:
        cg = open("/proc/%d/cgroup" % pid).read()
    except OSError:
        return ""
    m = re.findall(r"/([\w@.\-]+\.service)", cg)
    return m[-1] if m and m[-1] != "user@%d.service" % os.getuid() else ""


def human_age(sec):
    """Mirror of the page's ago(): 50 min / 27 h / 8 d."""
    if sec is None:
        return ""
    if sec < 3600:
        return "%d min" % max(0, round(sec / 60))
    if sec < 172800:
        return "%d h" % round(sec / 3600)
    return "%d d" % round(sec / 86400)


DOCKER_UP = re.compile(r"^Up (?:(About an?|Less than an?|\d+) )?(second|minute|hour|day|week|month|year)s?", re.I)
DOCKER_UNIT = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800, "month": 2592000, "year": 31536000}


def docker_age(status):
    """'Up 29 hours' -> '29 h'; anything else stays as docker wrote it, lowercased."""
    m = DOCKER_UP.match(status)
    if not m:
        return status.lower()
    n = m.group(1) or "1"
    n = 1 if not n.isdigit() else int(n)
    return human_age(n * DOCKER_UNIT[m.group(2).lower()])


def docker_ps():
    """Running containers with their published host ports."""
    out = []
    for line in run(["docker", "ps", "-a", "--format", "{{.Names}}\t{{.State}}\t{{.Status}}\t{{.Ports}}"], 15).splitlines():
        f = line.split("\t")
        if len(f) < 4:
            continue
        ports = sorted({int(p) for p in re.findall(r":(\d+)->", f[3])})
        out.append({"name": f[0], "state": f[1], "status": docker_age(f[2]), "ports": ports})
    return out


def http_code(url, method):
    """Status code of one request, None when nothing answers within 3 s."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=3) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


def answer(url):
    """HEAD, then GET when HEAD is refused: (state, why); down when nothing answers."""
    for method in ("HEAD", "GET"):
        code = http_code(url, method)
        if code is None:
            return "down", "no HTTP answer"
        if code < 400 or method == "GET":
            return ("up", None) if code < 400 else ("warn", "HTTP %d" % code)


def probe(port, path="/"):
    """answer() on the local port and path, v4 then v6: (state, ms, why)."""
    t0 = time.time()
    for host in ("127.0.0.1", "[::1]"):
        state, why = answer("http://%s:%d%s" % (host, port, path))
        if state != "down":
            break
    return state, int((time.time() - t0) * 1000), why and "%s on :%d%s" % (why, port, path)


def serve_fronts():
    """tailscale serve https front port -> the local port it proxies."""
    try:
        web = json.loads(run(["tailscale", "serve", "status", "--json"], 5) or "{}").get("Web") or {}
    except ValueError:
        return {}
    out = {}
    for hostport, conf in web.items():
        m = re.search(r"https?://(?:127\.0\.0\.1|localhost|\[::1\]):(\d+)/?$", ((conf.get("Handlers") or {}).get("/") or {}).get("Proxy", ""))
        if m and hostport.rpartition(":")[2].isdigit():
            out[int(hostport.rpartition(":")[2])] = int(m.group(1))
    return out


def declared_ports():
    """Ports something on this machine still declares: a compose file under ~/moodle-envs, or a host service of ours."""
    out = {p for p, (n, w, sc, ts, g) in SITES.items() if g == "mine" or g == "metrics"}
    if os.environ.get("EYE_RETIRED") == "1":
        out.discard(8644)
    for yml in glob.glob(os.path.join(HOME, "moodle-envs/*/docker-compose.yml")):
        out.update(int(m) for m in re.findall(r'"(?:[\d.]+:)?(\d+):\d+"', open(yml).read()))
    return out


def test_site():
    """Links to the test site's index and lesson board on its tailnet https front."""
    return [{"name": n, "url": "https://%s:%d%s" % (PUBLIC_HOST, SITES[8072][3], p)} for p, n in TEST_SITE]


def rows_for(port, name, what, url, group):
    """One row per page when the listener holds several sites, else the listener's own row."""
    pages = PAGES.get(port)
    if not pages:
        return [{"port": port, "path": "/", "name": name, "what": what, "url": url, "group": group}]
    return [{"port": port, "path": path, "name": pn, "what": pw, "url": url and url.rstrip("/") + path, "group": group}
            for path, pn, pw in pages]


def secret_link(path):
    """The link the secret page's CLI prints right now (never stored); '' when it prints none."""
    try:
        out = run(BAR_SECRETS.get(path) or SECRETS[path][0], 10).strip()
    except Exception:
        return ""
    return out if out.startswith("https://") else ""


def trusted(ip, fwd=None):
    """True for a tailnet address or loopback; behind the loopback tailnet front, the last X-Forwarded-For hop (fwd) is judged instead; the LAN is not."""
    try:
        a = ipaddress.ip_address(ip.strip().split("%")[0])
    except ValueError:
        return False
    a = getattr(a, "ipv4_mapped", None) or a
    if a.is_loopback and fwd:
        return trusted(fwd.split(",")[-1])
    return a.is_loopback or any(a in n for n in TAILNET if n.version == a.version)


def secret_route(h, path):
    """302 to the secret link for the owner's own login, 403 for anyone else, 503 when the CLI has no link."""
    from dash.services.chat import is_owner  # chat imports this module
    if not is_owner(h):
        return h.send(403, b"owner only\n", "text/plain")
    link = secret_link(path)
    if not link:
        return h.send(503, b"no link\n", "text/plain")
    h.send_response(302)
    h.send_header("Location", link)
    h.send_header("Cache-Control", "no-store")
    h.send_header("Referrer-Policy", "no-referrer")
    h.send_header("Content-Length", "0")
    h.end_headers()


for _p in (*SECRETS, *BAR_SECRETS):
    route("GET", _p)(secret_route)


def config_value(key):
    """key's value in the harness config.env, read now; '' when absent."""
    try:
        with open(os.environ.get("HARNESS_CONFIG") or os.path.join(HOME, ".config", "pc-harness", "config.env")) as f:
            for line in f:
                k, eq, v = line.strip().partition("=")
                if eq and k == key:
                    return v.strip().strip("\"'")
    except OSError:
        pass
    return ""


def has_login(port):
    """True when the site has a login and machine config holds its password."""
    return port in LOGINS and bool(config_value(LOGINS[port][1]))


@route("GET", "/api/sites/login")
def login_route(h, path):
    """User and password of one site with a login, from machine config at request time, for the owner's own login; never cached."""
    from dash.services.chat import is_owner  # chat imports this module
    if not is_owner(h):
        return h.send(403, b'{"error": "owner only"}', "application/json", cache="no-store")
    port = parse_qs(h.path.partition("?")[2]).get("port", [""])[0]
    login = LOGINS.get(int(port)) if port.isdigit() else None
    pw = login and config_value(login[1])
    if not pw:
        return h.send(404, b'{"error": "no login"}', "application/json", cache="no-store")
    h.send(200, json.dumps({"user": login[0], "password": pw}).encode(), "application/json", cache="no-store")


def secret_rows():
    """One row per secret page: url is the dashboard resolver, host and state come from the live link."""
    rows = []
    for path, (cmd, name, what) in SECRETS.items():
        link = secret_link(path)
        u = urlsplit(link)
        state, why = answer(link) if link else ("down", "%s printed no link" % " ".join(cmd))
        rows.append({"port": u.port, "path": path, "name": name, "what": what, "url": path,
                     "host": u.netloc, "group": "mine", "state": state, "why": why,
                     "unit": "", "pid": None, "uptime": "", "proc": "", "tls": True, "ms": None})
    return rows


def sites():
    """Every listener worth a link, live from ss and probed over HTTP; unknown ones go to "other" by unit, stray when unowned."""
    secret = secret_rows()
    hidden = {r["port"] for r in secret}
    rows = []
    live = listeners()
    owner = {p: c["name"] for c in docker_ps() for p in c["ports"]}
    fronts = {f: b for f, b in serve_fronts().items() if f != b}
    front_of = {b: f for f, b in fronts.items()}
    hidden |= {fronts[p] for p in hidden if p in fronts}
    for port, info in sorted(live.items()):
        if port in SKIP_PORTS or port in hidden or port in fronts or port > 30000:
            continue
        known = SITES.get(port)
        name, what, scheme, ts, group = known or ("port %d" % port, info["proc"] or "unknown listener", "http", front_of.get(port), None)
        url = ""
        if scheme == "https" or ts:
            url = "https://%s:%d/" % (PUBLIC_HOST, ts or port)
        elif scheme == "http" and not info.get("loopback"):
            url = "http://%s:%d/" % (PUBLIC_HOST, port)
        unit = owner.get(port) or (proc_unit(info["pid"]) if info["pid"] else "")
        if not known and unit:
            name, group = re.sub(r"\.service$", "", unit), "other"
        for r in rows_for(port, name, what, url, group):
            r.update({"state": "up" if known or unit else "stray", "unit": unit, "why": None, "pid": info["pid"],
                      "uptime": human_age(proc_started(info["pid"])) if info["pid"] else "",
                      "proc": info["proc"], "tls": bool(ts or scheme == "https"), "ms": None})
            rows.append(r)
    with ThreadPoolExecutor(8) as pool:
        probed = list(pool.map(lambda r: probe(r["port"], r["path"]) if r["url"] else (None, None, None), rows))
    for r, (state, ms, why) in zip(rows, probed):
        r["ms"] = ms
        if r["group"] == "other" and state in ("down", "warn"):
            r["url"], r["tls"] = "", False
        elif state and r["state"] == "up":
            r["state"], r["why"] = state, why
    declared = declared_ports()
    for port, (name, what, scheme, ts, group) in sorted(SITES.items()):
        if port not in live and port not in SKIP_PORTS and scheme and port in declared:
            for r in rows_for(port, name, what, "", group):
                r.update({"ms": None, "state": "down", "why": "nothing listening on :%d" % port, "unit": "", "pid": None, "uptime": "", "proc": "", "tls": False})
                rows.append(r)
    rows += secret
    for r in rows:
        r["login"] = has_login(r["port"])
    order = list(SITES)
    rows.sort(key=lambda r: ({"stray": 0, "down": 1, "warn": 2, "up": 3}[r["state"]],
                             order.index(r["port"]) if r["port"] in order else 99))
    return rows
