"""Smoke test: a 4-plane diorama renders, shadows fall right-down of a card, a hole lets the glow through, edges get a rim."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import numpy as np
import papercut as pc

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/papercut-smoke.png"
cam = pc.Cam(960, 540, view_w=400, dist=700)
L = pc.Light(pool=(-60, 60, 320))
ps = [pc.Piece(pc.rect(900, 600), z=0, color="dusk", paper="watercolour", seed=1),
      pc.Piece(pc.circle(40, 120, 50), z=4, color="sunlight", glow=1.6, seed=9),
      pc.Piece([pc.cut(pc.rect(900, 600), 2), pc.cut(pc.circle(30, 120, 50), 3)], z=8, color="night", seed=2),
      pc.Piece(pc.cut(pc.blob(60, 4), 4), x=-60, y=-20, z=30, color="terracotta", seed=3, jit=0.3),
      pc.Piece(pc.cut(pc.rect(420, 60), 5), y=-110, z=60, color="kraft", paper="kraft", seed=4,
               text=[("PAPER", 0, -8, 22, "Archivo Black", "ink", "c")]),
      pc.Piece(pc.cut(pc.rect(300, 26), 6), x=480, y=500, z=0, color="ivory", seed=5, screen=True,
               text=[("hand-cut caption strip", 0, -6, 18, "Nimbus Mono PS", "ink", "c")])]
pc.render(ps, cam, L, pose=2, focus=30, dof=0.5)
t0 = time.time()
img = pc.render(ps, cam, L, pose=3, focus=30, dof=0.5)
dt = time.time() - t0
u8 = pc.finish(img, 3)
import cv2
cv2.imwrite(out, u8[..., ::-1])
lum = u8.mean(2)
def at(x, y): return float(lum[y, x])
# blob centre (-60,-20) at z=30 -> px; its shadow falls right-down on the night card
s30 = cam.s(30); cx, cy = cam.c()
bx, by = cx + (-60) * s30, cy + 20 * s30
right_edge = int(bx + 60 * s30)
sh = at(min(959, right_edge + 6), int(by + 18))
lit = at(min(959, right_edge + 6), int(by - 70))
hole = at(int(cx + 120 * cam.s(8)), int(cy - 50 * cam.s(8)))
ok = [("render under 2.5 s at 960x540 (textures warm)", dt < 2.5, "%.2f s" % dt),
      ("shadow right-down of the blob is darker than the open card", sh < lit - 2, "%.1f < %.1f" % (sh, lit)),
      ("hole shows the glow behind", hole > 160, "%.1f" % hole),
      ("image not flat", lum.std() > 10, "%.1f" % lum.std())]
for name, good, val in ok:
    print(("PASS" if good else "FAIL"), name, val)
sys.exit(0 if all(g for _, g, _ in ok) else 1)
