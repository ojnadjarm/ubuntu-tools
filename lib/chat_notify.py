"""Phone alert (T1515, T2364): an agent's --urgent message to the owner pings notify-owner at once, a --needs one only
when still unread DELAY s later, an informative one never; at most PER_DAY a day per seat."""
import contextlib
import fcntl
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "bin"))
import chat_dispatch  # noqa: E402
import chat_route  # noqa: E402
import chat_store  # noqa: E402
import org  # noqa: E402
import protectedlib  # noqa: E402

PER_DAY = 3
LIMIT = 200
DELAY = 600
STALE_MS = (DELAY + 60) * 1000


def _now_ms():
    return int(time.time() * 1000)


def to_owner(msg):
    """True when an agent's message is a direct message to the owner or names @owner."""
    if msg["from"] == "owner":
        return False
    dm = msg["ch"][3:].split("--") if msg["ch"].startswith("dm-") else []
    return ("owner" in dm or "owner" in (msg.get("to") or [])
            or "owner" in chat_route.MENTION.findall(msg["text"].lower()))


def _protected(seat):
    """True for a pull seat or a seat whose folder is in a protected project; fails closed."""
    try:
        if seat.get("wake") == "pull":
            return True
        folder = os.path.expanduser(seat["match"]) if seat.get("match") else ""
        return bool(folder) and protectedlib.project(protectedlib.eres("path"), folder) is not None
    except Exception:
        return True


def line(msg, seat, n=1):
    """The push text: seat, where, the unread count past one, one line of the message cut to LIMIT; a protected seat's
    text is never sent."""
    more = f" ({n} unread)" if n > 1 else ""
    if _protected(seat):
        return f"[{seat['id']}] wrote to you{more}; read it on the Chat screen"
    where = "to you" if msg["ch"].startswith("dm-") else f"#{msg['ch']}"
    text = f"[{seat['id']}] {where}{more}: {' '.join(msg['text'].split())}"
    return text if len(text) <= LIMIT else text[:LIMIT - 1] + "…"


@contextlib.contextmanager
def _locked():
    """The counters folder under the alerts lock."""
    folder = os.path.join(chat_store.root(), "counters")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, ".alerts.lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield folder


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save(path, data):
    with open(f"{path}.tmp", "w") as f:
        json.dump(data, f)
    os.replace(f"{path}.tmp", path)


def _push(seat, text):
    """paused|cap|sent|fail; a failed push is not counted."""
    with _locked() as folder:
        path = os.path.join(folder, f"alerts-{time.strftime('%Y-%m-%d')}.json")
        today = _load(path)
        if chat_dispatch.paused():
            return "paused"
        if today.get(seat["id"], 0) >= PER_DAY:
            return "cap"
        try:
            rc = subprocess.run(["notify-owner", "-t", f"chat: {seat['name']}", text],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30).returncode
        except (OSError, subprocess.TimeoutExpired):
            rc = 1
        if rc:
            return "fail"
        today[seat["id"]] = today.get(seat["id"], 0) + 1
        _save(path, today)
        return "sent"


def _arm(sid, ch, seconds):
    """One transient user timer that runs `flush <seat> <ch>` in `seconds`; True when systemd took it."""
    home = os.environ.get("HARNESS_HOME") or os.path.expanduser("~/agents")
    cmd = ["systemd-run", "--user", "--quiet", "--collect", f"--unit=chat-alert-{sid}-{_now_ms()}",
           f"--on-active={seconds}", "--timer-property=RemainAfterElapse=no", f"--setenv=PATH={os.environ.get('PATH', '')}",
           f"--setenv=HARNESS_HOME={home}", sys.executable, os.path.realpath(__file__), "flush", sid, ch]
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _defer(sid, ch, mid):
    """deferred: mid joins the seat's batch in ch, a timer armed unless one is due; False when no timer could be armed."""
    with _locked() as folder:
        path = os.path.join(folder, "alerts-pending.json")
        pending = _load(path)
        key = f"{sid} {ch}"
        batch = pending.setdefault(key, {"ids": [], "armed": 0})
        if batch["armed"] < _now_ms() - STALE_MS:
            if not _arm(sid, ch, DELAY):
                return False
            batch["armed"] = _now_ms()
        batch["ids"].append(mid)
        _save(path, pending)
        return True


def alert(msg, seats=None):
    """sent|cap|paused|fail for an urgent message to the owner, deferred for a --needs one (audited); None for an
    informative message or one not his."""
    if not to_owner(msg) or not msg.get("needs"):
        return None
    seats = {s["id"]: s for s in (org.seats() if seats is None else seats)}
    seat = seats[msg["from"]]
    if not msg.get("urgent") and _defer(seat["id"], msg["ch"], msg["id"]):
        outcome = "deferred"
    else:
        outcome = _push(seat, line(msg, seat))
    chat_store.audit({"alert": seat["id"], "id": msg["id"], "outcome": outcome})
    return outcome


def flush(sid, ch, seats=None):
    """The timer's check: once the oldest unread message of the batch is DELAY old, one push for all its unread ones;
    read ones are dropped (audit read); younger unread ones re-arm. Returns the outcome or None."""
    seen = chat_store.cursor("owner", ch)
    now = _now_ms()
    with _locked() as folder:
        path = os.path.join(folder, "alerts-pending.json")
        pending = _load(path)
        key = f"{sid} {ch}"
        ids = pending.pop(key, {}).get("ids", [])
        unread = [i for i in ids if i > seen]
        due = bool(unread) and unread[0] <= now - DELAY * 1000
        if unread and not due:
            wait = -(-(unread[0] + DELAY * 1000 - now) // 1000)
            pending[key] = {"ids": unread, "armed": now if _arm(sid, ch, wait) else 0}
        _save(path, pending)
    read = [i for i in ids if i <= seen]
    if read:
        chat_store.audit({"alert": sid, "id": read[-1], "outcome": "read", "n": len(read)})
    if not due:
        return "read" if read else None
    seats = {s["id"]: s for s in (org.seats() if seats is None else seats)}
    got = chat_store.read(ch, after=unread[-1] - 1, limit=1)
    if sid not in seats or not got or got[0]["id"] != unread[-1]:
        return None
    outcome = _push(seats[sid], line(got[0], seats[sid], len(unread)))
    chat_store.audit({"alert": sid, "id": unread[-1], "outcome": outcome, "n": len(unread)})
    return outcome


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "flush":
        sys.exit("usage: chat_notify.py flush <seat> <ch>")
    flush(sys.argv[2], sys.argv[3])
