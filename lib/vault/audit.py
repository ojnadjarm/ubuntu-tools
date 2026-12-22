"""Append-only log of every vault event and the per-secret summary the list and the dashboard read."""
import json
import os
import threading
import time
from array import array
from bisect import bisect_left, insort
from collections import deque

WEEK = 7 * 86400
KEEP = 2000   # newest events held in memory, overall and per secret
FIELDS = ("event", "secret", "ticket", "agent", "target", "result", "uid", "lease", "status", "cost", "asked", "why")


class Audit:
    """One JSON line per event in a 600 file, never a value; what was read stays in memory, so an answer costs only the new lines."""

    def __init__(self, path, clock=time.time):
        self.path, self._clock, self._lock = path, clock, threading.Lock()
        self._forget()

    def log(self, event):
        """Append one event; only the known fields are kept."""
        row = {"ts": round(self._clock(), 3)}
        row.update({k: event[k] for k in FIELDS if event.get(k) not in (None, "")})
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")

    def _rows(self):
        try:
            with open(self.path) as f:
                for line in f:
                    try:
                        yield json.loads(line)
                    except ValueError:
                        continue
        except FileNotFoundError:
            return

    def _forget(self):
        self._file, self._at, self._last, self._names = None, 0, deque(maxlen=KEEP), {}

    def _catch_up(self):
        """Read what the file gained since the last call; a file that is gone, replaced or shorter is read anew."""
        try:
            f = open(self.path, "rb")
        except FileNotFoundError:
            return self._forget()
        with f:
            st = os.fstat(f.fileno())
            if st.st_ino != self._file or st.st_size < self._at:
                self._forget()
                self._file = st.st_ino
            f.seek(self._at)
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    if not line.endswith(b"\n"):
                        break   # still being written: read again next time
                    r = None
                if r is not None:
                    self._add(r)
                self._at += len(line)

    def _add(self, r):
        self._last.append(r)
        name, ts = r.get("secret"), r.get("ts", 0)
        if not name:
            return
        s = self._names.get(name)
        if s is None:
            s = self._names[name] = {"last": deque(maxlen=KEEP), "used": None, "uses": array("d"), "refusals": array("d"), "costs": []}
        s["last"].append(r)
        if r.get("event") == "use" and r.get("cost"):
            s["costs"].append((ts, float(r["cost"])))
        if r.get("result") == "refused":
            insort(s["refusals"], ts)
        elif r.get("event") == "use" and r.get("result") == "ok":
            s["used"] = r.get("ts")
            insort(s["uses"], ts)

    def tail(self, n=20, name=None):
        """The last n events, oldest first, optionally for one secret; only n over KEEP reads the whole file."""
        with self._lock:
            self._catch_up()
            last = self._last if name is None else self._names.get(name, {}).get("last", ())
            if n <= KEEP or len(last) < KEEP:
                return list(last)[-n:] if n > 0 else []
        return list(deque((r for r in self._rows() if name is None or r.get("secret") == name), maxlen=n))

    def summary(self):
        """{secret: {last_used, uses_7d, refusals_7d}} built from `use` events and refusals."""
        since = self._clock() - WEEK

        def recent(times):
            del times[:bisect_left(times, since - 86400)]   # a day of room for a clock set back
            return len(times) - bisect_left(times, since)
        with self._lock:
            self._catch_up()
            return {name: {"last_used": s["used"], "uses_7d": recent(s["uses"]), "refusals_7d": recent(s["refusals"])}
                    for name, s in self._names.items()}

    def month_spend(self, name):
        """Dollars logged on name's `use` events in this calendar month (local time)."""
        start = time.mktime(time.localtime(self._clock())[:2] + (1, 0, 0, 0, 0, 0, -1))
        with self._lock:
            self._catch_up()
            return sum(cost for ts, cost in self._names.get(name, {}).get("costs", ()) if ts >= start)
