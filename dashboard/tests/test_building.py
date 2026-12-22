"""The new Office: where everyone sits, that their states are Home's, and that a new project only redraws its own floor; made-up seats, no picture is drawn."""
import json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: F401
from dash.services import building, home

seat = lambda i, parent="orchestrator", role="po", **k: {"id": i, "name": i.title(), "area": i + " project", "role": role, "parent": parent, **k}
member = lambda i: {"id": i, "name": i.title(), "rank": "Clerk"}


def team(projects):
    return {"seats": [seat("orchestrator", "owner", "ceo"), seat("game"), seat("discord")] + [seat("d%d" % i, "discord", "manager") for i in range(projects)],
            "sessions": [{"name": "T7 Draw the map", "state": "working", "parent": "game", "pid": 1}],
            "staff": [{"id": "money", "name": "Finance", "members": [member("tax"), member("books")]}, {"id": "checks", "name": "Quality", "members": [member("tests")], "status": {"label": "Away"}},
                      {"id": "voices", "name": "Voices", "members": [member("bot")]}],
            "floors": [{"id": "ceo", "name": "CEO", "teams": ["orchestrator"]}, {"id": "discord", "name": "Discord", "teams": ["discord", "voices"], "head": "discord"},
                       {"id": "own", "name": "Own projects", "teams": ["game"]}, {"id": "ops", "name": "Operations", "teams": ["money", "checks"]}],
            "agents": {"subagents": [], "claims": []}}


HOME = {"people": {"game": {"line": "game project, drawing", "on": True}, "bot": {"line": "On call", "on": True}, "d1": {"line": "d1 project, rests", "on": False}},
        "needs": [{"id": "n", "who": "d1", "name": "D1", "kind": "yes", "t": 1767000000, "text": "Go?", "options": []}], "read": [], "working": 1, "parts": {}}


class Building(unittest.TestCase):
    def compose(self, projects=3):
        with mock.patch.object(home, "compose", lambda: json.loads(json.dumps(HOME))), mock.patch.object(home, "slow_parts", lambda: (team(projects), None)), \
                mock.patch.object(home, "brief_title", lambda t: ""), mock.patch.object(building, "bake", lambda want: False):
            return building.compose()

    def test_everyone_has_one_room_and_homes_state(self):
        page = self.compose()
        rooms = [p for b in page["blocks"] for t in b["teams"] for p in t["rooms"]]
        self.assertEqual(sorted(p["id"] for p in rooms), ["books", "bot", "d0", "d1", "d2", "discord", "game", "tax", "tests"])
        state = {p["id"]: p["state"] for p in rooms}
        self.assertEqual([state[i] for i in ("game", "bot", "d1", "d0", "tests")], ["work", "work", "need", "rest", "away"])
        self.assertEqual([p["workers"] for p in rooms if p["id"] == "game"], [[{"name": "T7", "job": "Draw the map", "since": ""}]])

    def test_the_live_page_gets_a_room_for_everyone_and_a_new_project_at_once(self):
        for n in (3, 4):
            page = self.compose(n)
            people = {p["id"] for b in page["blocks"] for t in b["teams"] for p in t["rooms"]}
            self.assertEqual({r["id"] for f in page["views"]["whole"]["rows"] for t in f["teams"] for r in t["rooms"]}, people)
            self.assertIn("d%d" % (n - 1), people)

    def test_floors_hold_a_big_team_and_no_row_is_too_long(self):
        for n in (6, 12, 24, 40):
            rows = building.views(building.blocks(team(n)))
            for name, wide in (("whole", building.WIDE), ("desk-discord", building.WIDE), ("phone-discord", 3)):
                sizes = [sum(len(t["rooms"]) for t in r["teams"]) for r in rows[name]["rows"]]
                self.assertLessEqual(max(sizes), wide, name)
            self.assertEqual(sum(len(t["rooms"]) for r in rows["whole"]["rows"] for t in r["teams"]), n + 6)

    def test_a_new_project_redraws_only_its_own_views(self):
        sig = lambda n: {k: building.signature(v) for k, v in building.views(building.blocks(team(n))).items()}
        a, b = sig(12), sig(13)
        self.assertEqual({k for k in a if a[k] != b[k]}, {"whole", "desk-discord", "phone-discord"})

    def test_the_pictures_are_ordered_once_per_team(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(building, "ART", t), mock.patch.object(building.subprocess, "Popen") as run:
            want = {"whole": {"rows": [], "sig": "a"}}
            self.assertTrue(building.bake(want) and building.bake(want))
            self.assertEqual(run.call_count, 1)
            with open(os.path.join(t, "index.json"), "w") as f:
                json.dump({"whole": {"sig": "a"}}, f)
            self.assertFalse(building.bake(want))
            self.assertTrue(building.bake({"whole": {"rows": [], "sig": "b"}}))
            self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
