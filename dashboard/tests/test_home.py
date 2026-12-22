"""The new Home: who gets a slice, what makes one slide out, and his answer reaching whoever asked; a fake $HOME, no agent woken, nothing sent."""
import json, os, sys, tempfile, threading, time, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: F401
from dash.http import Handler
from dash.services import home, office, system

LOGIN = "owner@example.com"
NOW = time.strftime("%Y-%m-%dT%H:%M:%S%z")
SEATS = [{"id": "orchestrator", "name": "DarkSaddler", "area": "Fleet", "runner": {}}] + \
        [{"id": "p%d" % i, "name": "Seat %d" % i, "area": "Area %d" % i, "runner": {"state": "idle", "last": {"end": "2026-01-0%dT10:00:00+00:00" % i}}} for i in range(1, 10)]
OFFICE = {"seats": SEATS, "sessions": [], "staff": [], "agents": {"subagents": []}}
PUSH = {"t": NOW, "kind": "push", "prio": "high", "text": "[p1] Keep the old name?"}


class Home(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.events, self.said, self.ran, self.gone = [dict(PUSH)], [], [], set()
        os.makedirs(os.path.join(t, "po-p1", "state", "picks"))
        self.pick = os.path.join(t, "po-p1", "state", "picks", "abc.json")
        with open(self.pick, "w") as f:
            json.dump({"id": "abc", "msg": "Keep the old name?", "options": {"A": "Keep it", "B": "Change it"}, "answer": None, "push": system.push_key(PUSH)}, f)
        verdict = lambda: {"needs": [{"id": system.push_key(e), "kind": "push", "t": e["t"], "text": e["text"]} for e in self.events if system.push_key(e) not in self.gone]}
        for target, name, value in (
                (home, "AGENTS_DIR", t), (home, "HIDDEN", os.path.join(t, "later.json")), (home, "BRIEFS", t),
                (home, "say", lambda seat, text: self.said.append((seat, text))),
                (home, "resolve", lambda nid, how: self.gone.add(nid)),
                (home, "run", lambda cmd, **k: self.ran.append(cmd) or "ok"),
                (home, "drops", lambda: []), (home.todo, "checked", lambda: ([], "")),
                (home.chat.chat_store, "recent", lambda *a, **k: []), (home.chat.chat_store, "channels", lambda *a: []),
                (system, "payload", lambda: {"verdict": verdict(), "status": {}, "sites": []}),
                (system, "swr", lambda blocks: {"events": self.events}), (system, "resolved", lambda: self.gone),
                (home, "cached", lambda *a, **k: json.loads(json.dumps(OFFICE))), (office, "office_payload", lambda: OFFICE)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        env = mock.patch.dict(os.environ, CHAT_OWNER_LOGIN=LOGIN)
        env.start()
        self.addCleanup(env.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, body=None, login=LOGIN):
        path = "/api/home" + ("/answer" if body else "")
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.srv.server_address[1], path), json.dumps(body).encode() if body else None,
                                     {"Tailscale-User-Login": login, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_nine_slices_and_the_one_who_asks_is_among_them(self):
        d = self.call()[1]
        self.assertEqual(len(d["crew"]), 9)
        self.assertEqual(d["crew"][0]["name"], "DarkSaddler")
        self.assertEqual([p["id"] for p in d["crew"] if p.get("hot")], ["p1"], "the seat that rested longest still gets its slice when it asks")

    def test_a_pick_reaches_the_manager_and_the_slice_goes_home(self):
        n = self.call()[1]["needs"][0]
        self.assertEqual((n["kind"], [o["label"] for o in n["options"]]), ("pick", ["Keep it", "Change it"]))
        code, d = self.call({"id": n["id"], "act": "pick", "key": "B"})
        self.assertEqual((code, d["needs"]), (200, []))
        self.assertEqual(self.ran[0][1], "p1")
        self.assertIn("abc: B = Change it", self.ran[0][-1])
        with open(self.pick) as f:
            self.assertEqual(json.load(f)["answer"]["key"], "B")

    def test_his_words_go_to_the_one_who_asked(self):
        os.remove(self.pick)
        n = self.call()[1]["needs"][0]
        self.assertEqual(self.call({"id": n["id"], "act": "say", "text": "Yes"})[1]["needs"], [])
        self.assertEqual(self.said[0][0], "p1")
        self.assertTrue(self.said[0][1].startswith("Yes\n"))

    def test_later_puts_it_off_and_says_nothing(self):
        n = self.call()[1]["needs"][0]
        d = self.call({"id": n["id"], "act": "later"})[1]
        self.assertEqual((d["needs"], self.said, self.gone), ([], [], set()))
        self.assertIn("Asks again", next(p["line"] for p in d["crew"] if p["id"] == "p1"))

    def test_only_his_login_answers(self):
        n = self.call()[1]["needs"][0]
        self.assertEqual(self.call({"id": n["id"], "act": "pick", "key": "A"}, login="friend@example.com")[0], 403)
        self.assertEqual((self.ran, self.said), ([], []))

    def test_a_question_he_only_read_still_waits_in_chat(self):
        ask = {"id": int(time.time() * 1000) - 5000, "ch": "dm-owner--p1", "from": "p1", "kind": "ask", "text": "Keep it?"}
        rows, store = [ask], home.chat.chat_store
        with mock.patch.object(store, "recent", lambda *a, **k: rows), mock.patch.object(store, "cursor", lambda *a: ask["id"]):
            d = self.call()[1]
            self.assertEqual(([n["kind"] for n in d["needs"]], [n["text"] for n in d["read"]]), (["pick"], ["Keep it?"]))
            rows.append({"id": ask["id"] + 1, "ch": ask["ch"], "from": home.chat.OWNER, "kind": "msg", "text": "Yes"})
            self.assertEqual(self.call()[1]["read"], [], "his reply settles it")


if __name__ == "__main__":
    unittest.main()
