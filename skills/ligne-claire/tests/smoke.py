"""Smoke test: one panel (sky, cloud, sea, galley, figure, caption box, balloon, SFX) at full colour and mid draw-on."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["FONTCONFIG_FILE"] = os.path.join(HERE, "..", "fonts", "fonts.conf")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import cairo  # noqa: E402
import numpy as np  # noqa: E402

import art  # noqa: E402
import lc  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/lc-smoke"
os.makedirs(out, exist_ok=True)
fails = 0


def check(name, ok, info=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (" " + info if info else ""))
    fails += 0 if ok else 1


def panel(reveal):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 640, 560)
    c = cairo.Context(s)
    c.set_source_rgb(*lc.PAPER)
    c.paint()
    c.scale(0.64, 0.64)
    lc.MODE["ink_only"] = reveal is not None
    lc.MODE["reveal"] = reveal
    art.sky(c, 1000, 860, [(0, lc.hexc("#9fcde6")), (420, lc.hexc("#e8ddc0"))])
    lc.cloud(c, 60, 120, 240, 80, 3)
    art.sea(c, 1000, 860, 520, 0.0, seed=1)
    art.ship(c, 500, 660, 0.9, np.zeros(art.NP), 0.0, sail="set")
    art.fore(c, 1000, 860, 660, 0.0)
    art.figure(c, 120, 840, 0.5, "dressed")
    lc.caption_box(c, [[("WHAT", lc.INK), ("MAKES", lc.INK), ("YOU", lc.RED), ("YOU?", lc.RED)]], 500, 24, 52)
    lc.balloon(c, 800, 200, 260, 110, (900, 330), [[("SAME", lc.INK), ("SHIP!", lc.INK)]], 40)
    lc.sfx(c, "TOK!", 760, 420, 80)
    lc.MODE["ink_only"], lc.MODE["reveal"] = False, None
    s.flush()
    a = np.ndarray((560, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :640, :3].copy()
    s.write_to_png(os.path.join(out, "panel-%s.png" % ("full" if reveal is None else "r%02d" % int(reveal * 100))))
    return a


full = panel(None)
half = panel(0.5)
ink = lambda a: int((a.max(-1) < 60).sum())  # noqa: E731
check("full panel has ink lines", ink(full) > 4000, str(ink(full)))
check("full panel has colour", float(np.std(full)) > 30, "%.1f" % np.std(full))
check("draw-on at 0.5 shows part of the ink", 0 < ink(half) < ink(full), "%d < %d" % (ink(half), ink(full)))
ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 10, 10))
lc.font(ctx, 40)
w_cn = lc.text_w(ctx, "WHAT MAKES YOU YOU?")
lc.font(ctx, 40, "Bangers", False)
w_bg = lc.text_w(ctx, "WHAT MAKES YOU YOU?")
check("Comic Neue and Bangers resolve to different faces", abs(w_cn - w_bg) > 5, "%.0f vs %.0f" % (w_cn, w_bg))
tile, _ = lc.paper_tile(256, 1)
check("paper tile 256x256", tile.get_width() == 256)
sys.exit(1 if fails else 0)
