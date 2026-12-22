"""Sites registry: one listener can hold several sites, each its own row, probed on its own path; no live ports or services are touched."""
import json, os, tempfile, unittest
from unittest import mock

from dash.services import sites as S

HOST = S.PUBLIC_HOST


def run(live, answers, containers=(), units=None, fronts=None, methods=None, loopback=(), link=""):
    """sites() over fake listeners and an empty home; answers maps (port, path) -> HTTP code, anything else does not answer; methods narrows the answering verbs; loopback ports bind 127.0.0.1 only; link is what the secret CLI prints."""
    def code(url, method):
        if methods and method not in methods:
            return 501
        return answers.get((int(url.split(":")[-1].split("/")[0]), "/" + url.split("/", 3)[3]))
    units = units or {}
    with tempfile.TemporaryDirectory() as home, mock.patch.object(S, "HOME", home), mock.patch.object(S, "run", return_value=link), \
            mock.patch.object(S, "listeners", return_value={p: {"port": p, "pid": p if p in units else None, "proc": "caddy", "loopback": p in loopback} for p in live}), \
            mock.patch.object(S, "docker_ps", return_value=list(containers)), \
            mock.patch.object(S, "proc_unit", side_effect=lambda pid: units.get(pid, "")), \
            mock.patch.object(S, "proc_started", return_value=60), \
            mock.patch.object(S, "serve_fronts", return_value=fronts or {}), \
            mock.patch.object(S, "http_code", side_effect=code):
        return S.sites()


class SitesRows(unittest.TestCase):
    def test_local_sites_are_one_row_each_with_https_links(self):
        rows = run([8072], {(8072, "/ailearning/"): 200, (8072, "/portfolio/"): 200})
        mine = {r["name"]: r for r in rows if r["port"] == 8072}
        self.assertEqual(set(mine), {"ailearning", "Portfolio"})
        self.assertEqual(mine["ailearning"]["url"], "https://%s:8472/ailearning/" % HOST)
        self.assertEqual(mine["Portfolio"]["url"], "https://%s:8472/portfolio/" % HOST)
        for r in mine.values():
            self.assertEqual((r["group"], r["state"], r["tls"]), ("mine", "up", True))
            self.assertTrue(r["what"])

    def test_each_site_is_probed_on_its_own_path(self):
        rows = run([8072], {(8072, "/ailearning/"): 200, (8072, "/portfolio/"): 404})
        state = {r["name"]: r["state"] for r in rows if r["port"] == 8072}
        self.assertEqual(state, {"ailearning": "up", "Portfolio": "warn"})

    def test_sites_service_down_shows_both_sites_down(self):
        rows = run([], {})
        down = {r["name"] for r in rows if r["state"] == "down"}
        self.assertTrue({"ailearning", "Portfolio"} <= down, down)

    def test_retired_preview_and_tailscale_fronts_are_gone(self):
        rows = run([8071, 8470, 8472], {})
        self.assertNotIn(8071, S.SITES)
        self.assertEqual([r["port"] for r in rows if r["port"] in (8470, 8472)], [])
        self.assertEqual([r["state"] for r in rows if r["port"] == 8071], ["stray"])


class OwnedListeners(unittest.TestCase):
    def test_a_listener_with_a_unit_or_container_is_up_under_other_not_stray(self):
        rows = run([3000, 6379], {(3000, "/"): 200}, containers=[{"name": "acme-services-redis-1", "state": "running", "status": "1 h", "ports": [6379]}],
                   units={3000: "acme-frontend.service"})
        other = {r["port"]: r for r in rows if r["port"] in (3000, 6379)}
        self.assertEqual({p: (r["group"], r["state"], r["name"]) for p, r in other.items()},
                         {3000: ("other", "up", "acme-frontend"), 6379: ("other", "up", "acme-services-redis-1")})
        self.assertEqual(other[3000]["url"], "http://%s:3000/" % HOST)
        self.assertEqual(other[6379]["url"], "")

    def test_selenium_novnc_port_without_novnc_is_unlisted_and_up_unlinked(self):
        rows = run([4444, 5900, 7900], {(4444, "/"): 200}, containers=[{"name": "moodle-selenium", "state": "running", "status": "1 h", "ports": [4444, 5900, 7900]}])
        self.assertNotIn(7900, S.SITES)
        self.assertIn(5900, S.SITES)
        r = [r for r in rows if r["port"] == 7900][0]
        self.assertEqual((r["group"], r["state"], r["url"]), ("other", "up", ""))

    def test_a_tailscale_front_maps_to_the_site_it_fronts(self):
        rows = run([3001, 8446], {(3001, "/"): 200}, units={3001: "acme-frontend-proxy.service", 8446: "tailscaled.service"}, fronts={8446: 3001})
        self.assertEqual([r["port"] for r in rows if r["port"] == 8446], [])
        r = [r for r in rows if r["port"] == 3001][0]
        self.assertEqual((r["url"], r["tls"], r["state"]), ("https://%s:8446/" % HOST, True, "up"))

    def test_health_page_is_one_of_mine_with_its_tailnet_link(self):
        r = [r for r in run([8481], {(8481, "/"): 200}, units={8481: "health-web.service"}, fronts={8480: 8481}, loopback=[8481]) if r["port"] == 8481][0]
        self.assertEqual((r["name"], r["group"], r["state"], r["url"]), ("Health", "mine", "up", "https://%s:8480/" % HOST))

    def test_a_secret_page_backend_hides_with_its_front_and_a_self_front_stays(self):
        rows = run([8475, 8644], {(8474, "/FAKESECRETTOKEN/"): 200, (8644, "/"): 200}, units={8475: "finance-web.service"}, fronts={8474: 8475, 8644: 8644}, link=LINK + "\n")
        self.assertEqual(sorted(r["port"] for r in rows if r["port"] in (8474, 8475, 8644)), [8474, 8644])

    def test_a_loopback_only_listener_gets_no_tailnet_http_link(self):
        rows = run([3000, 3001], {(3000, "/"): 200, (3001, "/"): 200}, units={3000: "acme-frontend.service", 3001: "acme-frontend-proxy.service"},
                   fronts={8446: 3001}, loopback={3000, 3001})
        url = {r["port"]: (r["url"], r["state"]) for r in rows if r["port"] in (3000, 3001)}
        self.assertEqual(url, {3000: ("", "up"), 3001: ("https://%s:8446/" % HOST, "up")})

    def test_a_unit_listener_that_does_not_speak_http_is_up_and_unlinked(self):
        rows = run([9229], {(9229, "/"): 400}, units={9229: "dark-eye.service"})
        self.assertEqual([(r["group"], r["state"], r["why"], r["url"], r["tls"]) for r in rows if r["port"] == 9229],
                         [("other", "up", None, "", False)])

    def test_stray_only_without_unit_or_container(self):
        rows = run([3002], {(3002, "/"): 200})
        self.assertEqual([r["state"] for r in rows if r["port"] == 3002], ["stray"])

    def test_every_warn_or_down_row_says_why(self):
        rows = run([7900, 8072], {(8072, "/ailearning/"): 404}, units={7900: "x.service"})
        bad = [r for r in rows if r["state"] in ("warn", "down")]
        self.assertTrue(bad)
        self.assertEqual([r["name"] for r in bad if not r["why"]], [])
        self.assertIn("HTTP 404", [r["why"] for r in rows if r["name"] == "ailearning"][0])

    def test_run_starts_no_process_and_reads_no_real_compose_file(self):
        with mock.patch("subprocess.run", return_value=mock.Mock(stdout="")) as proc, mock.patch.object(S.glob, "glob", wraps=S.glob.glob) as found:
            run([8072], {(8072, "/ailearning/"): 200})
        self.assertEqual(proc.call_count, 0)
        self.assertFalse([c for c in found.call_args_list if c.args[0].startswith(os.path.expanduser("~"))])


SS_OUT = ('tcp LISTEN 0 4096 127.0.0.1:8070 0.0.0.0:* users:(("python3",pid=42,fd=3))\n'
          'tcp LISTEN 0 4096 [::1]:8070 [::]:* users:(("python3",pid=42,fd=4))\n'
          'tcp LISTEN 0 4096 0.0.0.0:3000 0.0.0.0:*\n'
          'tcp LISTEN 0 4096 127.0.0.53%lo:53 0.0.0.0:*\n'
          'udp UNCONN 0 0 127.0.0.1:323 0.0.0.0:*\n')


class ListenerCache(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        cache = mock.patch.object(S, "LISTENERS_CACHE", os.path.join(self.dir.name, "pc-cache", "listeners"))
        cache.start()
        self.addCleanup(cache.stop)

    def test_two_refreshes_within_ttl_ask_sudo_once(self):
        with mock.patch.object(S, "run", return_value=SS_OUT) as ss:
            a, b = S.listeners(), S.listeners()
        self.assertEqual([c.args[0][:2] for c in ss.call_args_list], [["sudo", "-n"]])
        self.assertEqual(a, b)
        self.assertEqual((a[3000]["loopback"], a[53]["loopback"]), (False, True))
        a = {8070: a[8070]}
        self.assertEqual(a, {8070: {"port": 8070, "pid": 42, "proc": "python3", "loopback": True}})

    def test_stale_cache_reads_again(self):
        with mock.patch.object(S, "run", return_value=SS_OUT) as ss:
            S.listeners()
            with mock.patch.object(S.time, "time", return_value=S.time.time() + S.LISTENERS_TTL + 1):
                S.listeners()
        self.assertEqual(ss.call_count, 2)

    def test_refused_sudo_falls_back_unprivileged_and_caches_nothing(self):
        with mock.patch.object(S, "run", side_effect=lambda cmd, t: "" if cmd[0] == "sudo" else SS_OUT) as ss:
            S.listeners()
            S.listeners()
        self.assertEqual([c.args[0][0] for c in ss.call_args_list], ["sudo", "ss", "sudo", "ss"])
        self.assertFalse(os.path.exists(S.LISTENERS_CACHE))


LINK = "https://%s:8474/FAKESECRETTOKEN/" % HOST


OWNER_LOGIN = "owner@example.com"


def owner(login=OWNER_LOGIN, ip="127.0.0.1"):
    """A request through the tailnet front, signed in as login."""
    h = Fake(ip)
    h.headers = {"Tailscale-User-Login": login}
    return h


class Fake:
    """Handler stand-in: records the response of a route."""

    def __init__(self, ip):
        self.client_address, self.code, self.headers_out, self.headers = (ip, 0), None, {}, {}

    def send(self, code, body, ctype):
        self.code = code

    def send_response(self, code):
        self.code = code

    def send_header(self, k, v):
        self.headers_out[k] = v

    def end_headers(self):
        pass


class FinanceTile(unittest.TestCase):
    def rows(self, answers):
        return run([8474], answers, link=LINK + "\n")

    def test_tile_points_at_the_resolver_and_never_carries_the_token(self):
        rows = self.rows({(8474, "/FAKESECRETTOKEN/"): 200})
        fin = [r for r in rows if r["port"] == 8474]
        self.assertEqual([(r["name"], r["url"], r["group"], r["state"]) for r in fin], [("Finances", "/finance", "mine", "up")])
        self.assertEqual(fin[0]["host"], "%s:8474" % HOST)
        self.assertNotIn("FAKESECRETTOKEN", json.dumps(rows))

    def test_tile_is_down_when_the_page_does_not_answer(self):
        self.assertEqual([(r["state"], r["why"]) for r in self.rows({}) if r["port"] == 8474], [("down", "no HTTP answer")])

    def test_tile_is_up_when_head_is_refused_but_get_answers(self):
        rows = run([8474], {(8474, "/FAKESECRETTOKEN/"): 200}, methods={"GET"}, link=LINK + "\n")
        self.assertEqual([(r["state"], r["why"]) for r in rows if r["port"] == 8474], [("up", None)])

    def test_tile_warn_says_the_http_code(self):
        fin = [r for r in self.rows({(8474, "/FAKESECRETTOKEN/"): 500}) if r["port"] == 8474]
        self.assertEqual([(r["state"], r["why"]) for r in fin], [("warn", "HTTP 500")])

    def test_tailnet_and_loopback_are_trusted_lan_is_not(self):
        for ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1", "100.100.1.2", "fd7a:115c:a1e0::1"):
            self.assertTrue(S.trusted(ip), ip)
        for ip in ("192.168.50.20", "::ffff:192.168.50.20", "10.0.0.5", "172.17.0.2", "fe80::1"):
            self.assertFalse(S.trusted(ip), ip)

    def setUp(self):
        env = mock.patch.dict(os.environ, {"CHAT_OWNER_LOGIN": OWNER_LOGIN})
        env.start()
        self.addCleanup(env.stop)

    def test_resolver_redirects_the_owner_only(self):
        with mock.patch.object(S, "run", return_value=LINK + "\n") as cli:
            ok, other, none, lan = owner(), owner("someone@example.com"), Fake("127.0.0.1"), owner(ip="192.168.50.20")
            for h in (ok, other, none, lan):
                S.secret_route(h, "/finance")
        self.assertEqual((ok.code, ok.headers_out["Location"], ok.headers_out["Cache-Control"]), (302, LINK, "no-store"))
        self.assertEqual([(h.code, h.headers_out) for h in (other, none, lan)], [(403, {})] * 3)
        self.assertEqual(cli.call_count, 1)

    def test_resolver_follows_the_cli_each_time(self):
        h = owner()
        with mock.patch.object(S, "run", return_value="https://%s:9999/NEWTOKEN/\n" % HOST):
            S.secret_route(h, "/finance")
        self.assertEqual(h.headers_out["Location"], "https://%s:9999/NEWTOKEN/" % HOST)

    def test_resolver_503_when_the_cli_prints_nothing(self):
        h = owner()
        with mock.patch.object(S, "run", return_value=""):
            S.secret_route(h, "/finance")
        self.assertEqual(h.code, 503)



class DeclaredPorts(unittest.TestCase):
    def test_compose_ports_with_a_host_ip_prefix_are_declared(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, "moodle-envs/m53"))
            with open(os.path.join(home, "moodle-envs/m53/docker-compose.yml"), "w") as f:
                f.write('ports:\n  - "127.0.0.1:8053:80"\n  - "8045:80"\n')
            with mock.patch.object(S, "HOME", home):
                ports = S.declared_ports()
        self.assertTrue({8053, 8045} <= ports, ports)

    def test_deleted_moodle_45_is_no_row_even_when_its_folder_declares_it(self):
        with mock.patch.object(S, "declared_ports", return_value={8045, 5445, 8052}):
            rows = run([], {})
        self.assertFalse({8045, 8445, 5445} & {r["port"] for r in rows})
        self.assertIn(8052, {r["port"] for r in rows})

    def test_retired_eye_is_no_down_row(self):
        with mock.patch.dict(os.environ, {"EYE_RETIRED": "1"}):
            rows = run([], {})
        self.assertNotIn(8644, {r["port"] for r in rows})
        with mock.patch.dict(os.environ, {"EYE_RETIRED": "0"}):
            rows = run([], {})
        self.assertIn((8644, "down"), {(r["port"], r["state"]) for r in rows})

if __name__ == "__main__":
    unittest.main()
