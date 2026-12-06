"""riso-print smoke: a two-ink press prints paper, both inks, the overprint, halftone tints and an off-register plate."""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import riso  # noqa: E402


def ok(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (" " + info if info else ""))
    return cond


W, H = 640, 360
t0 = time.time()
P = riso.Press(W, H, seed=3)
blue, pink = riso.Plate(W, H), riso.Plate(W, H)
for pl, x0 in ((blue, 40), (pink, 240)):
    pl.ctx.rectangle(x0, 40, 360, 120)
    pl.ctx.fill()
blue.ctx.set_source_rgba(0, 0, 0, 0.5)
blue.ctx.rectangle(40, 220, 200, 100)
blue.ctx.fill()
riso.text(blue.ctx, "RISO", 400, 300, 60)
img = P.print([blue.density(), pink.density()], 0).astype(float)
dt = time.time() - t0
res = []
paper = img[200:215, 560:620].reshape(-1, 3).mean(0)
res.append(ok("paper", np.abs(paper - riso.PAPERS["natural"]).max() < 14, str(paper.round())))
b = np.median(img[70:130, 60:200].reshape(-1, 3), 0)
res.append(ok("blue solid", np.abs(b - riso.INKS["blue"]).max() < 30, str(b)))
p = np.median(img[70:130, 440:580].reshape(-1, 3), 0)
res.append(ok("pink solid", np.abs(p - riso.INKS["fluorescent_pink"]).max() < 30, str(p)))
o = np.median(img[70:130, 260:380].reshape(-1, 3), 0)
res.append(ok("overprint is purple", o[2] > o[1] + 40 and o[0] > 40, str(o)))
tint = img[230:310, 60:220]
frac = (tint.mean(2) < 200).mean()
res.append(ok("50% tint is halftone dots", 0.3 < frac < 0.7, "inked %.2f" % frac))
dens = pink.density()
cov = P.register(P.coverage(1, dens, 0), 1, 0)
dx = np.argmax(cov[100] > 0.5) - np.argmax(dens[100] > 0.5)
res.append(ok("pink plate off register", 1 <= abs(dx) <= 8, "dx %d px" % dx))
res.append(ok("speed", dt < 5, "%.2fs" % dt))
sys.exit(0 if all(res) else 1)
