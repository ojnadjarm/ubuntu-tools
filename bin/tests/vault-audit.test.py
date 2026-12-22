#!/usr/bin/env python3
"""The vault's audit log (lib/vault/audit.py): same answers as reading the whole file, at a cost that does not grow with it. Invented log only."""
import json
import os
import random
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "lib"))
from vault.audit import Audit, WEEK  # noqa: E402

NOW = time.mktime((2026, 12, 22, 16, 0, 0, 0, 0, -1))
NAMES = ["fix-a", "fix-b", "fix-c", "fix-rare"]


class Whole:
    """The reference: every answer from a full read of the file, as the broker did until 2026-12-22."""

    def __init__(self, path, clock):
        self.path, self.clock = path, clock

    def rows(self):
        out = []
        if os.path.exists(self.path):
            for line in open(self.path):
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
        return out

    def tail(self, n=20, name=None):
        rows = [r for r in self.rows() if name is None or r.get("secret") == name]
        return rows[-n:] if n > 0 else []

    def summary(self):
        out, since = {}, self.clock() - WEEK
        for r in self.rows():
            if not r.get("secret"):
                continue
            row = out.setdefault(r["secret"], {"last_used": None, "uses_7d": 0, "refusals_7d": 0})
            recent = r.get("ts", 0) >= since
            if r.get("result") == "refused":
                row["refusals_7d"] += recent
            elif r.get("event") == "use" and r.get("result") == "ok":
                row["last_used"] = r.get("ts")
                row["uses_7d"] += recent
        return out

    def month_spend(self, name):
        start = time.mktime(time.localtime(self.clock())[:2] + (1, 0, 0, 0, 0, 0, -1))
        return sum(float(r.get("cost") or 0) for r in self.rows()
                   if r.get("secret") == name and r.get("event") == "use" and r.get("ts", 0) >= start)


def row(rnd, ts):
    r = {"ts": round(ts, 3), "event": rnd.choice(["use"] * 8 + ["grant", "scan"]), "result": rnd.choice(["ok"] * 8 + ["refused", "error"])}
    if rnd.random() < .97:
        r["secret"] = rnd.choice(NAMES[:3]) if rnd.random() < .999 else NAMES[3]
    if rnd.random() < .05:
        r["cost"] = round(rnd.random(), 6)
    return r


class Log(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(prefix="vault-audit-")
        self.addCleanup(self.dir.cleanup)
        self.path, self.now, self.rnd = os.path.join(self.dir.name, "uses.jsonl"), NOW, random.Random(7)
        self.audit, self.whole = Audit(self.path, lambda: self.now), Whole(self.path, lambda: self.now)

    def write(self, rows):
        with open(self.path, "a") as f:
            f.writelines(json.dumps(r, separators=(",", ":")) + "\n" for r in rows)

    def fill(self, n, days):
        self.write(row(self.rnd, self.now - days * 86400 * (1 - i / n)) for i in range(n))

    def same(self, why=""):
        self.assertEqual(self.audit.summary(), self.whole.summary(), why)
        for name in NAMES + ["nobody"]:
            self.assertEqual(self.audit.month_spend(name), self.whole.month_spend(name), f"{why} {name}")
        for n in (0, 1, 20, 2000, 2500, 10**6):
            for name in (None, "fix-a", "fix-rare", "nobody", ""):
                self.assertEqual(self.audit.tail(n, name), self.whole.tail(n, name), f"{why} {n} {name}")

    def test_same_answers_while_the_log_grows_and_time_passes(self):
        self.same("no file yet")
        self.fill(9000, 45)
        self.same("first read")
        for step in range(8):
            self.now += 86400 * 1.7   # over the week's edge and into January
            self.audit.log({"event": "use", "secret": "fix-b", "result": "ok", "cost": .25})
            self.write(row(self.rnd, self.now) for _ in range(40))   # a line from outside this object counts too
            self.same(f"step {step}")
        self.now -= 3600 * 5
        self.same("the clock went back")

    def test_odd_lines(self):
        self.fill(50, 3)
        use = '{"ts":%s,"event":"use","secret":"fix-a","result":"ok","cost":2.5}' % self.now
        self.write([{"ts": self.now - 20 * 86400, "event": "use", "secret": "fix-a", "result": "ok"}])   # out of order
        with open(self.path, "a") as f:
            f.write("not json\n\n" + use)   # whole, its newline not there yet
        self.same("no newline yet")
        with open(self.path, "a") as f:
            f.write("\n" + use[:30])
        self.same("half a line")
        with open(self.path, "a") as f:
            f.write(use[30:] + "\n")
        self.same("the other half")

    def test_a_replaced_log_is_read_anew(self):
        self.fill(300, 3)
        self.same()
        os.unlink(self.path)
        self.same("gone")
        self.fill(100, 2)
        self.same("a new one")

    def test_cost_does_not_grow_with_the_log(self):
        self.fill(120000, 10)
        self.audit.summary()

        def cpu():
            t = time.thread_time()
            for _ in range(5):
                self.audit.log({"event": "use", "secret": "fix-a", "result": "ok"})
                self.audit.summary(), self.audit.tail(2000), self.audit.tail(20, "fix-rare"), self.audit.month_spend("fix-a")
            return (time.thread_time() - t) / 5
        self.assertLess(cpu(), .02)
        self.assertEqual(self.audit.summary(), self.whole.summary())


if __name__ == "__main__":
    unittest.main()
