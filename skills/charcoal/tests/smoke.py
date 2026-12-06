"""Smoke test for charcoal.py and schwarzschild.py: zero pressure, deposit ramp, hatch LOD, lettering font, the hole's image."""
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import charcoal as ch  # noqa: E402
import schwarzschild as sw  # noqa: E402

fails = 0


def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (" (" + detail + ")" if detail else ""))
    fails += 0 if ok else 1


h, w = 200, 480
p = ch.Paper(h, w, 3)
check("tooth is equalised 0..1", abs(float(p.tooth.mean()) - 0.5) < 0.01 and p.tooth.min() >= 0 and p.tooth.max() <= 1)
check("zero pressure leaves bare paper", float(ch.deposit(np.zeros((h, w), np.float32), p).max()) == 0.0)
ramp = [float(ch.deposit(np.full((h, w), v, np.float32), p).mean()) for v in (0.2, 0.5, 0.8, 1.1)]
check("deposit grows with pressure, near P", all(np.diff(ramp) > 0) and abs(ramp[1] - 0.45) < 0.12, " ".join("%.2f" % r for r in ramp))
Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
k = np.exp2(X / w * 4)
P = ch.hatch(Y * 0.01 * k, X * 0.01, np.full((h, w), 0.6, np.float32), s=9.0, seg=0.6)
cl, cr = P[:, 30] > 0.3, P[:, w - 30] > 0.3
nl, nr = int(np.sum(np.diff(cl.astype(int)) == 1)), int(np.sum(np.diff(cr.astype(int)) == 1))
check("hatch LOD keeps stroke spacing (16x denser field)", nl > 3 and 0.4 < nr / max(nl, 1) < 2.5, "strokes %d vs %d" % (nl, nr))
F = ch.Frame(p)
F.lay(ch.deposit(P, p), ch.CHALK)
img = F.photograph()
check("frame photographs to uint8 RGB", img.dtype == np.uint8 and img.shape == (h, w, 3) and img.max() > 150)
sh = ch.Sheet(300, 80)
sh.text("chalk", 150, 60, 52)
fm = subprocess.run(["fc-match", ch.HAND, "file"], capture_output=True, text=True, env=dict(os.environ)).stdout
check("Caveat resolves and draws", "Caveat" in fm and sh.array().sum() > 200, fm.strip())
with tempfile.TemporaryDirectory() as d:
    hole = sw.Hole(os.path.join(d, "t.npz"))
    s = 12.0
    im = hole.image((X - w / 2) / s, -(Y - h / 2) / s)
    hit = im["n"] >= 0
    left = im["I"][:, : w // 2][hit[:, : w // 2]].mean()
    right = im["I"][:, w // 2:][hit[:, w // 2:]].mean()
    above = hit[: h // 2 - int(sw.BC * s) - 2, w // 2].any()
    check("hole: shadow, lensed disk over the top, approaching side brighter",
          bool(im["shadow"][h // 2, w // 2]) and bool(above) and left > right,
          "hit %.2f, L/R %.2f" % (hit.mean(), left / right))
check("one long word wraps to itself", ch.wrap_balanced("Supercalifragilistic", 80, 200) == ["Supercalifragilistic"])
sys.exit(1 if fails else 0)
