#!/usr/bin/env python3
"""bake.py <plan.json> <out dir> [view ...]: draws the pictures of the new Office that the plan asks for and are not there yet.

plan: {view: {kind, rows, ceo?, sig}} from dash/services/building.py. Each view is one Blender run (house.py) that gives the
picture at rest and the same picture with every room at work, with helpers, asking and away; here each room is cut out of those
with a soft edge, so the page only lays the rooms that are not at rest on top. index.json says where everything is; a view is
replaced when it is done, so the page always has a whole building. Runs at idle weight, one render at a time."""
import fcntl, json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = ["uv", "run", "--no-project", "--python", "3.11", "--with", "bpy==5.0.1", "python"]      # the packaged Blender has no denoiser
SHARP = {"whole": 1.3, "desk": 1.25, "phone": 2.2}
WAVE = [dict(t=1.6, arms=[[-.1, 0, -.35], [-.15, 0, 2.6]], head=[-.22, -.12, .12], eyes=[-1, 1]), dict(t=2.1, arms=[[-.15, 0, -2.6], [-.1, 0, .35]], head=[-.2, -.1, -.1], eyes=[-.6, .8])]
ACT = {"mooblox": dict(pose="idle", t=1.2, arms=[[-1.5, 0, .35], [-1.7, 0, -.2]]), "fourd": dict(pose="idle", t=2, head=[-.3, .3, .05], arms=[[-.2, 0, -.4], [-.6, 0, 1.7]]),
       "discord-bot": dict(pose="talking", t=1.3), "tiny-epic-narrator": dict(pose="talking", t=2.2, head=[-.15, .3, 0]), "narrador-interactivo-ia": dict(pose="talking", t=.7, head=[-.1, .4, 0]),
       "mosaico": dict(pose="idle", t=.6, arms=[[-.2, 0, -.3], [-1.2, 0, 1.1]], head=[-.1, .5, 0], eyes=[1, .3]), "drum-tab-karaoke": dict(pose="idle", t=3, arms=[[-1.5, 0, -.5], [-1.9, 0, .5]], head=[-.1, 0, .12]),
       "la-ciudadela": dict(pose="idle", t=1.9, arms=[[-.1, 0, -.3], [-1, 0, 1.2]], head=[-.1, .45, 0], eyes=[1, -.3])}


def cast(view):
    """Who stands in the view, in every state: asleep, at work (his own way when he has one), waving."""
    out = {"help%d" % j: dict(id="T%d" % (2884 + j), role="worker", pose="working", t=(j * 5 + 6) % 7) for j in range(8)}
    if view.get("ceo"):
        out.update({view["ceo"] + ":" + s: dict(role="ceo", pose=p) for s, p in (("rest", "idle"), ("work", "working"), ("need", "talking"))})
    for r in (r for f in view["rows"] for t in f["teams"] for r in t["rooms"]):
        n = sum(map(ord, r["id"]))
        who = dict(id=r["id"], role=r["role"])
        out[r["id"] + ":rest"] = dict(who, pose="sleep", t=1 + n % 5 * .7)
        out[r["id"] + ":work"] = dict(who, **ACT.get(r["id"], dict(pose="working", t=1 + n % 5 * .7)))
        out[r["id"] + ":need"] = dict(who, pose="idle", **WAVE[n % 2])
    return out


def cyan(im):
    """The film look greys what glows; only what is truly cyan gets its colour back."""
    im = np.asarray(im.convert("RGB")).astype(float) / 255
    lum = (im @ np.array([.2126, .7152, .0722]))[..., None]
    k = np.clip((im[..., 2] - im[..., 0]) / .28 - .35, 0, 1)[..., None]
    rich = np.clip(lum + (im - lum) * 1.75, 0, 1) * np.array([1, 1.03, .99])
    return Image.fromarray((np.clip(im * (1 - k) + rich * k, 0, 1) * 255 + .5).astype("uint8"))


def hull(pts):
    """The convex outline round points."""
    pts = sorted(map(tuple, pts))
    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def cut(im, box, k, pts, soft, path):
    """Saves the part of `im` (which covers `box` of the page) inside the outline of pts with a soft edge; returns its page rectangle."""
    x0, y0 = max(box[0], min(p[0] for p in pts) - soft * 2), max(box[1], min(p[1] for p in pts) - soft * 2)
    x1, y1 = min(box[2], max(p[0] for p in pts) + soft * 2), min(box[3], max(p[1] for p in pts) + soft * 2)
    px = [round((x0 - box[0]) * k), round((y0 - box[1]) * k), round((x1 - box[0]) * k), round((y1 - box[1]) * k)]
    mask = Image.new("L", (px[2] - px[0], px[3] - px[1]))
    ImageDraw.Draw(mask).polygon([((x - box[0]) * k - px[0], (y - box[1]) * k - px[1]) for x, y in hull(pts)], fill=255)
    part = im.crop(px).convert("RGB")
    part.putalpha(mask.filter(ImageFilter.GaussianBlur(soft * k * .6)))
    part.save(path, quality=84, alpha_quality=80, method=6)
    return [round(v / k + o, 2) for v, o in zip(px, (box[0], box[1], box[0], box[1]))]


def pictures(name, view, tmp, out):
    """Draws and cuts one view; returns its entry of index.json."""
    k, prefix, spec = SHARP[view["kind"]], os.path.join(tmp, name), os.path.join(tmp, name + ".spec")
    for path, what in ((spec, {**view, "k": k}), (prefix + ".cast", cast(view))):
        with open(path, "w") as f:
            json.dump(what, f)
    subprocess.run(["node", os.path.join(HERE, "cast.mjs"), prefix + ".cast", prefix + "-cast"], check=True)
    extra = os.environ.get("HOUSE", "").split()
    subprocess.run(["heavy", "run", "--ticket", "office", "--", "taskset", "-c", "0-9", *BLENDER, os.path.join(HERE, "house.py"), "--", "spec=" + spec, "cast=" + prefix + "-cast", "out=" + prefix, *extra],
                   check=True, stdout=open(prefix + ".log", "w"), stderr=subprocess.STDOUT)
    with open(prefix + ".json") as f:
        at = json.load(f)
    k = next((float(x[2:]) for x in extra if x.startswith("k=")), k)
    file = lambda what: "%s-%s-%s.webp" % (name, view["sig"], what)
    base = cyan(Image.open(prefix + "-rest.png"))
    base.save(os.path.join(out, file("base")), quality=86, method=6)
    if name == "whole":
        base.crop([round(v * k) for v in (at["box"][0] - 80, at["box"][1] - 20, at["box"][2] + 80, at["box"][3] + 20)]).resize((360, round(360 * (at["box"][3] - at["box"][1] + 40) / (at["box"][2] - at["box"][0] + 160))), Image.LANCZOS).save(os.path.join(out, file("small")), quality=84, method=6)
    layer = {n: cyan(Image.open("%s-%s.png" % (prefix, n))) for n in ("work", "help", "away", *("need%d" % g for g in set(at["groups"].values())))}
    tile = lambda im, pts, soft, what: {"src": file(what), "at": cut(im, at["box"], k, pts, soft, os.path.join(out, file(what)))}
    soft, rooms = 6 if view["kind"] == "whole" else 7, {}
    for rid, c in at["rooms"].items():
        r = rooms[rid] = {"room": c["room"], "work": tile(layer["work"], c["room"], soft / 3, rid + "-work"), "need": tile(layer["need%d" % at["groups"].get(rid, 0)], c["need"], soft / 2, rid + "-need"),
                          "help": [tile(layer["help"], p, soft, "%s-help%d" % (rid, j)) for j, p in enumerate(c["help"])]}
        if "label" in c:
            r.update({x: c[x] for x in ("label", "out", "wide")}, away=tile(layer["away"], c["room"], soft / 3, rid + "-away"))
    return {"sig": view["sig"], "w": at["w"], "h": at["h"], "box": at["box"], "base": file("base"), "small": file("small") if name == "whole" else "", "rooms": rooms, "marks": at["marks"], "rows": at["rows"]}


def main(plan, out, *only):
    os.makedirs(out, exist_ok=True)
    guard = open(os.path.join(out, ".baking"), "w")
    fcntl.flock(guard, fcntl.LOCK_EX)
    with open(plan) as f:
        want = json.load(f)
    path = os.path.join(out, "index.json")
    try:
        with open(path) as f:
            index = json.load(f)
    except (OSError, ValueError):
        index = {}
    for name, view in want.items():
        if index.get(name, {}).get("sig") == view["sig"] or (only and name not in only):
            continue
        keep = os.environ.get("KEEP")
        with tempfile.TemporaryDirectory(prefix="office-") as tmp:
            index[name] = pictures(name, view, keep or tmp, out)
        index = {n: v for n, v in index.items() if n in want}
        with open(path + ".tmp", "w") as f:
            json.dump(index, f)
        os.replace(path + ".tmp", path)
    if set(index) >= set(want):
        used = {"index.json", "plan.json", ".baking"} | {x for v in index.values() for x in [v["base"], v["small"]] + [t["src"] for r in v["rooms"].values() for t in [r["work"], r["need"], *r["help"], *([r["away"]] if "away" in r else [])]]}
        for f in set(os.listdir(out)) - used:
            os.remove(os.path.join(out, f))


if __name__ == "__main__":
    main(*sys.argv[1:])
