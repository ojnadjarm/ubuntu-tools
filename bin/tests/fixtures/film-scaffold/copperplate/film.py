"""Fixture: a 2-second copperplate film, small cuts; frame(t, cut) -> RGB uint8."""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.expanduser("~/.claude/skills/copperplate/scripts"))
import copperplate as cp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "timeline.json")))
FPS, DUR = TL["fps"], TL["duration"]
CUTS = {"16x9": (640, 360), "4x5": (432, 540)}
PRESS = {}


def frame(t, cut):
    W, H = CUTS[cut]
    x0, y0, x1, y1 = cp.plate_rect(W, H)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = W * (0.3 + 0.4 * t / DUR)
    r = np.hypot(X - cx, Y - H / 2) / (0.4 * min(W, H))
    T = np.clip(1 - r, 0, 1) * min(1.0, 0.3 + t)
    ink = cp.engrave(T, Y * 0.02, (X + 0.6 * Y) * 0.02, cp.Burin(H, W, pose=int(t * 12)))
    full = np.zeros((H, W), np.float32)
    full[y0:y1, x0:x1] = ink[y0:y1, x0:x1]
    if cut not in PRESS:
        PRESS[cut] = cp.Press(W, H, (x0, y0, x1, y1))
    return PRESS[cut].print(full, int(math.floor(t * 12)))


def init():
    pass
