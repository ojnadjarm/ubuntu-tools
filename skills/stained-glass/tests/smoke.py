"""Smoke test for stainedglass.py and lancet.py: label raster, glass colour, leads, re-leading, grisaille, lancet, font."""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import stainedglass as sg  # noqa: E402
from lancet import Lancet  # noqa: E402

fails = 0


def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (" (" + detail + ")" if detail else ""))
    fails += 0 if ok else 1


def sky(xs, ys):
    return np.full((len(ys), len(xs), 1), 1.75, np.float32)


cam = sg.Cam(0, 0, 8.0, 320, 160)
blue = sg.Piece([[-20, -10], [0, -10], [0, 10], [-20, 10]], "blue", seed=1)
ruby = sg.Piece([[0, -10], [20, -10], [20, 10], [0, 10]], "ruby", seed=2)
lab = sg.labels([blue, ruby], cam)
check("label raster holds both pieces", np.unique(lab).tolist() == [1, 2], str(np.unique(lab).tolist()))
img = sg.render([blue, ruby], cam, sky, grain=0)
check("render gives uint8 RGB", img.dtype == np.uint8 and img.shape == (160, 320, 3))
b, r = img[80, 80].astype(int), img[80, 240].astype(int)
check("blue glass reads blue, ruby reads red", b[2] > b[0] + 40 and r[0] > r[2] + 40, "blue %s ruby %s" % (b, r))
row = img[80].astype(int).sum(1)
check("lead darkens the seam (halation fills it a little)", row[150:170].min() < 0.65 * min(row[140], row[180]),
      "seam %d, sides %d %d" % (row[150:170].min(), row[140], row[180]))
img2 = sg.render([blue, ruby.moved(dx=6.0)], cam, sky, grain=0)
row2 = img2[80].astype(int).sum(1)
check("a moved piece is re-leaded where it now meets", row2[198:218].min() < 0.65 * row2[240], "new seam %d" % row2[198:218].min())
paint = sg.Paint(cam)
paint.line([(-15, 0), (-5, 0)], 0.8)
img3 = sg.render([blue, ruby], cam, sky, paint=paint, grain=0)
tr = img3[70:90, 80].astype(int).sum(1).min()
check("grisaille trace darkens the glass", tr < 0.65 * b.sum(), "trace %d, glass %d" % (tr, b.sum()))
L = Lancet(-50, 50, -30, 410, my=[0, 84])
ps = L.border() + L.mosaic() + L.frame(0)
check("lancet builds border, mosaic and frame pieces", len(ps) > 300, "%d pieces" % len(ps))
fm = subprocess.run(["fc-match", sg.SERIF, "file"], capture_output=True, text=True, env=dict(os.environ)).stdout
check("IM FELL font resolves", "IMFe" in fm, fm.strip())
sys.exit(1 if fails else 0)
