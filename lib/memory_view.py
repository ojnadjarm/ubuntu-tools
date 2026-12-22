"""The memory as a picture for the dashboard's Network tab: lines, pages and the words they share; PRIVATE pages by name only."""
import datetime
import os
import re

import memory_route
import memory_store

STOP = set("a an the of to in on for and or is are be was it its his he him with at by from as that this not no never only when "
           "what which does do how who where than then into out up any all one every each per after before i should can now "
           "you me my we please if but so just also very too some such there these those they them their our your were been being "
           "have has had will would could might may why both own same again once el la los las un una de del al en que se su sus "
           "por para es lo le les mi tu este esta como cuando muy mas pero ya".split())
MAX_FAN = 20  # a word on more lines than this ties nothing together


def _place(page):
    """A page's domain: `core`, or the folder under domains/."""
    return page.split("/")[1] if page.startswith("domains/") else "core"


def _weight(dates, today):
    """Newer lines draw bigger: minus the age in years of the newest date (two years when undated)."""
    ages = [2.0]
    for d in dates:
        try:
            ages.append(max(0, (today - datetime.date(2000 + int(d[:2]), int(d[3:5]), int(d[6:8]))).days) / 365)
        except ValueError:
            pass
    return round(-min(ages), 3)


def export(store):
    """{memories [id, place, weight, 0], places, concepts [word, lines], links [c:word, m:id, 1], stats}: one memory per list line."""
    today, mems, words, places = datetime.date.today(), [], {}, []
    for page in store.pages():
        if memory_route.seats_of(store, page) is not None:
            places.append({"place": page, "domain": _place(page), "private": True})
            continue
        if page.endswith("/ledger.md"):
            continue
        n = 0
        for at, line in enumerate(store.lines(page), 1):
            if not line.raw.lstrip().startswith("- "):
                continue
            mid, n = line.id or f"{os.path.splitext(page)[0]}:{at}", n + 1
            mems.append([mid, page, _weight(line.dates, today), 0])
            for w in set(re.findall(r"[a-záéíóúñü]{4,}", memory_store.strip_ids(line.raw).lower())) - STOP:
                words.setdefault(w, []).append(mid)
        places.append({"place": page, "domain": _place(page), "n": n})
    words = {w: ms for w, ms in sorted(words.items()) if 2 <= len(ms) <= MAX_FAN}
    links = [["c:" + w, "m:" + m, 1] for w, ms in words.items() for m in ms]
    private = sum(1 for p in places if p.get("private"))
    return {"v": 1, "built": True, "memories": mems, "places": places, "concepts": [[w, len(ms)] for w, ms in words.items()],
            "links": links, "rivals": [], "fresh": [],
            "stats": {"memories": len(mems), "concepts": len(words), "links": len(links), "places": len(places) - private,
                      "private places": private, "rivals": 0}}


def trial(store, text):
    """The hints are switched off for good (owner, 2026-12-22): the Network tab's try box gets its `off` answer."""
    return {"off": True, "block": "", "cues": [], "hints": []}
