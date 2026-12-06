#!/usr/bin/env bash
# Smoke test: paper, a bloom, a wash bloom, a brush stroke at 480x340; checks value ranges and the time budget.
set -euo pipefail
S=$(cd "$(dirname "$0")/.." && pwd)
PY=${INKWASH_PY:-$HOME/.local/opt/inkwash/bin/python}
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
"$PY" - "$S/scripts" "$out" <<'PY'
import math, sys, time
sys.path.insert(0, sys.argv[1])
import numpy as np, cv2
import ink
t0 = time.time()
H, W = 340, 480
P = ink.Paper(H, W, seed=3)
A = ink.arrival(P.cost, [(H // 2, W // 2)])
c = ink.bloom(A, 120, 1.0)
th = np.linspace(math.radians(240), math.radians(240 - 320), 400)
path = np.stack([H / 2 + 110 * np.sin(th), W / 2 + 110 * np.cos(th)], 1)
b = ink.brush(H, W, path, 22, np.random.default_rng(1), tooth=P.tooth)
img = ink.composite(P.albedo, [("sumi", c), ("sumi", b)], P.light)
cv2.imwrite(sys.argv[2] + "/smoke.png", (np.clip(img[..., ::-1], 0, 1) * 255).astype(np.uint8))
ok = 0
def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok += bool(cond)
check("paper albedo in 0.7..1", 0.7 < P.albedo.mean() < 1.0)
check("bloom covers the centre, not the corner", c[H // 2, W // 2] > 0.5 and c[0, 0] < 0.05)
check("brush leaves ink and paper", 0.02 < (b > 0.3).mean() < 0.4)
def cov(q):
    y, x = int(q[0]), int(q[1])
    return (b[y - 8:y + 9, x - 8:x + 9] > 0.3).mean()
check("flying white: the stroke end is broken", cov(path[25]) > 0.9 and cov(path[-25]) < 0.8 * cov(path[25]))
check("ink is darker than paper", img[H // 2, W // 2].mean() < 0.4 * P.albedo.mean())
check("under 10 s", time.time() - t0 < 10)
sys.exit(0 if ok == 6 else 1)
PY
