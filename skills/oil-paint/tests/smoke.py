"""Smoke test for the oil-paint engine: brushes, seeding, compositor, broken colour, grey, lighting."""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import oilpaint as op  # noqa: E402
import cairo  # noqa: E402

ok = 0


def check(name, cond, info=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (" " + info if info else ""))
    if not cond:
        sys.exit(1)
    ok += 1


t0 = time.time()
bank = op.BrushBank(3, per=2, length=192)
m = bank.masters[0][0]
check("brush masters", len(bank.masters) == 6 and m.shape[2] == 3 and 0.2 < m[..., 0].max() <= 1.0,
      "%d variants, alpha max %.2f" % (len(bank.masters), m[..., 0].max()))
W, H = 480, 320
surf, ctx = op.cairo_surface(W, H)
ctx.set_source_rgb(0.5, 0.55, 0.62)
ctx.paint()
ctx.set_source_rgb(0.85, 0.15, 0.08)
ctx.arc(240, 170, 80, 0, 6.283)
ctx.fill()
src, al = op.surface_rgb(surf)
check("source", src.shape == (H, W, 3) and abs(src[170, 240, 0] - 0.85) < 0.02)
rng = np.random.default_rng(1)
S = op.concat(op.seed_strokes(src, 1.0, 10, rng, bank=bank),
              op.seed_strokes(src, 1.0, 3, rng, bank=bank, detail=np.abs(src - src.mean((0, 1))).sum(2), thresh=0.3))
check("seeding", len(S["x"]) > 400 and S["var"].max() < len(bank.masters), "%d strokes" % len(S["x"]))
c1 = op.broken(op.sample(src, 1.0, S["x"], S["y"]), S["jit"])
check("broken colour", c1.shape == (len(S["x"]), 3) and 0 <= c1.min() and c1.max() <= 1)
g = op.grey(c1)
check("grey", np.allclose(g[:, 0] / g[:, 2], 0.985, atol=0.01))
lin = op.Linen(W, H)
fr = op.Frame(lin, bank)
fr.paint(S["x"], S["y"], S["ang"], S["len"], S["wid"], S["var"], c1)
img = fr.finish()
red = img[150:190, 220:260].reshape(-1, 3).mean(0)
check("compositor", img.shape == (H, W, 3) and red[0] > 150 and red[1] < 90, "centre %s" % red.astype(int))
flat = fr.finish(relief=0.0)
lift = float(np.abs(img.astype(float) - flat.astype(float)).mean())
check("impasto", fr.hgt.std() > 0.05 and lift > 1.0, "height sd %.2f, light changes %.1f levels" % (fr.hgt.std(), lift))
check("speed", time.time() - t0 < 20, "%.1fs" % (time.time() - t0))
print("%d PASS" % ok)
