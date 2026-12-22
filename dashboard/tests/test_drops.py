"""The new Drop: name, work and picture of each drop, putting one aside, and no way out of ~/drop; a throwaway home, no photo taken."""
import json, os, sys, tempfile, threading, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: F401
from PIL import Image
from dash import cache
from dash.http import Handler
from dash.services import drops, files, home


class Drops(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.drop, self.briefs = os.path.join(t, "drop"), os.path.join(t, "briefs")
        os.makedirs(self.briefs)
        self.put("T1/phone.png", size=(40, 90))
        self.put("T1/desk.png", size=(90, 40))
        self.put("T2/app/index.html", "<title>Noon</title>")
        self.put("T2/app/icon.png", size=(9, 9))
        self.put("plugin/a.zip", "z")
        os.makedirs(os.path.join(self.drop, "T3"))
        with open(os.path.join(self.briefs, "T1-x.md"), "w") as f:
            f.write("# T1 · Two pictures\nMemory: memory load mooblox · Guides: none\n")
        with open(os.path.join(self.briefs, "T9-x.md"), "w") as f:
            f.write("# T9 · Pack it\nGoes to ~/drop/plugin\nMemory: memory load mooblox\n")
        self.shot = []
        for target, name, value in ((files, "DROP", self.drop), (home, "BRIEFS", self.briefs), (drops, "COVERS", os.path.join(t, "covers")), (drops, "SETTLED_S", -1),
                                    (drops, "shoot", lambda *a: self.shot.append(a)), (drops.office, "office_payload", lambda: {"seats": [{"id": "mooblox", "area": "Mooblox"}]})):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        cache._cache.clear()
        self.addCleanup(cache._cache.clear)

    def put(self, rel, text="", size=None):
        p = os.path.join(self.drop, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if size:
            return Image.new("RGB", size).save(p)
        with open(p, "w") as f:
            f.write(text)

    def by_id(self):
        return {d["id"]: d for d in drops.listing()}

    def test_a_drop_says_what_it_is_and_whose(self):
        d = self.by_id()
        self.assertEqual(sorted(d), ["T1", "T2", "plugin"], "an empty folder is no drop")
        self.assertEqual((d["T1"]["name"], d["T1"]["work"], d["T1"]["images"]), ("Two pictures", "Mooblox", 2))
        self.assertEqual(d["T1"]["shown"][0]["path"], "T1/desk.png", "the wide picture first")
        self.assertEqual((d["T2"]["name"], d["T2"]["shown"]), ("Noon", []), "a page's own icons are not its picture")
        self.assertTrue(d["T2"]["site"].endswith("/T2/app/"))
        self.assertEqual(self.shot[0][1], d["T2"]["site"])
        self.assertEqual((d["plugin"]["work"], d["plugin"]["names"]), ("Mooblox", ["a.zip"]))

    def test_put_away_and_back(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def post(body):
            r = urllib.request.Request("http://127.0.0.1:%d/api/drops/away" % srv.server_address[1], json.dumps(body).encode(), {"Content-Type": "application/json"})
            try:
                return urllib.request.urlopen(r, timeout=10).status
            except urllib.error.HTTPError as e:
                return e.code

        self.assertEqual(post({"id": "T1", "away": True}), 200)
        self.assertTrue(self.by_id()["T1"]["away"])
        self.assertEqual(post({"id": "T1", "away": False}), 200)
        self.assertFalse(self.by_id()["T1"]["away"])
        for bad in ("../briefs", "T1/desk.png", "none", "", None):
            self.assertEqual(post({"id": bad, "away": True}), 404, bad)


if __name__ == "__main__":
    unittest.main()
