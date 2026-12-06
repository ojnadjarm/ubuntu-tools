"""Smoke test for copperplate.py: tone ramp, blank paper, LOD spacing, press, lettering font."""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import copperplate as cp  # noqa: E402

fails = 0


def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (" (" + detail + ")" if detail else ""))
    fails += 0 if ok else 1


h, w = 240, 600
Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
bur = cp.Burin(h, w, pose=0)
T = X / (w - 1)
ink = cp.engrave(T, Y * 0.01, (X + 0.6 * Y) * 0.01, bur)
cols = ink.reshape(h, 12, w // 12).mean(axis=(0, 2))
check("tone ramp is monotonic", bool(np.all(np.diff(cols) > -0.02)), " ".join("%.2f" % c for c in cols[::2]))
check("light end near paper, dark end dark", cols[0] < 0.06 and cols[-1] > 0.75, "%.3f .. %.3f" % (cols[0], cols[-1]))
ink0 = cp.engrave(np.zeros((h, w), np.float32), Y * 0.01, X * 0.01, bur)
check("tone 0 leaves blank paper", float(ink0.max()) < 0.02, "max %.3f" % ink0.max())
# LOD: a coordinate whose density grows 16x across the frame keeps the screen spacing near s
k = np.exp2(X / w * 4)
a = Y * 0.01 * k
fi, fr, sp = cp.family(a, np.full((h, w), 0.3, np.float32), bur, s=7.0)
col_l, col_r = fi[:, 20] > 0.5, fi[:, w - 20] > 0.5
nl, nr = int(np.sum(np.diff(col_l.astype(int)) == 1)), int(np.sum(np.diff(col_r.astype(int)) == 1))
check("LOD keeps line spacing (16x denser field)", 0.4 < nr / max(nl, 1) < 2.5, "lines %d vs %d" % (nl, nr))
pr = cp.Press(w, h, cp.plate_rect(w, h))
img = pr.print(ink, 0)
x0, y0, x1, y1 = cp.plate_rect(w, h)
check("press prints uint8 RGB", img.dtype == np.uint8 and img.shape == (h, w, 3))
check("plate tone darker than the margin", pr.paper[y0 + 20:y1 - 20, x1 - 60:x1 - 20].mean() < pr.paper[2:y0 - 4, :].mean())
sh = cp.Sheet(300, 80)
sh.text("Hilbert", 10, 60, 48, cp.ITALIC, italic=True)
fm = subprocess.run(["fc-match", cp.ITALIC + ":italic", "file"], capture_output=True, text=True, env=dict(os.environ)).stdout
check("IM FELL font resolves and draws", "IMFe" in fm and sh.array().sum() > 200, fm.strip())
check("one long word wraps to itself", cp.wrap_balanced("Supercalifragilistic", 80, 200) == ["Supercalifragilistic"])
sys.exit(1 if fails else 0)
