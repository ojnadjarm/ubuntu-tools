"""Tests of the marks (S2): least width, drawn lines (on a surface, in the air, flowing), a mark's ends at its corner
and at what hides it, a thin mover's sub-frame step."""
import dataclasses
import json
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, HERE)

from atelier import marks  # noqa: E402
from atelier.anchor import SeedBank  # noqa: E402
from atelier.medium import oil  # noqa: E402
from atelier.medium.oil import OilMedium  # noqa: E402
from atelier.paint import solve  # noqa: E402
from fixtures.scenes import box  # noqa: E402
from test_anchor import cam_at  # noqa: E402
from test_paint import flat_ref  # noqa: E402

SIZE = (320, 180)
PPM = 32.0  # picture px a metre on a wall 10 m off (cam_at's lens)
with open(os.path.join(HERE, "..", "looks", "oil-tight.json")) as fh:
    LOOK = json.load(fh)
FLAT = dict(LOOK, canvas=dict(LOOK["canvas"], relief=0.0), broken=0.0)
FAR = (10.0, -20, 20, -20, 20, 1, (0.4, 0.4, 0.4))
NEAR = (5.0, -20, 0.0, -20, 20, 2, (0.2, 0.2, 0.2))  # the left half of the picture
CAM = cam_at(0.0, 0.0)


def line(x0, x1, y=10.0, z=0.0, **kw):
    kw = dict(dict(width_m=0.06, kind=marks.AIR), **kw)
    return marks.Lines(np.array([[x0, y, z]], float), np.array([[x1, y, z]], float), np.array([7]), **kw)


def ends(st):
    """Each stroke's two ends on the picture, (k, 2, 2)."""
    d = 0.5 * st.length[:, None] * np.column_stack([np.cos(st.ang), np.sin(st.ang)])
    c = np.column_stack([st.x, st.y])
    return np.stack([c - d, c + d], 1)


def px(x):
    return SIZE[0] / 2 - 0.5 + PPM * x


class Width(unittest.TestCase):
    def test_mark_min_width(self):
        """A crease's mark and a drawn line far thinner than a pixel are laid at least 1.5 px wide (T2043); the thinner
        one lays less ink."""
        ref = flat_ref(CAM, [FAR])
        base = OilMedium().composite(solve(ref, marks.place(line(-2, 2, width_m=0.0), CAM, 6.0), FLAT, SIZE), ref, FLAT, SIZE)
        ink = []
        for w in (0.02, 0.006):  # 0.64 and 0.19 px
            st = solve(ref, marks.place(line(-2, 2, width_m=w, glow=(1.0, 1.0, 1.0), tone=0.0), CAM, 6.0),
                       dict(FLAT, mark=dict(LOOK["mark"], width=0.2)), SIZE)
            self.assertTrue(len(st.order) and (st.width < oil.MIN_PX).all())
            d = np.abs(OilMedium().composite(st, ref, FLAT, SIZE).astype(int) - base).sum(-1)
            wide = (d[:, 100:220] > 6).sum(0)  # the line's width in each column
            self.assertGreaterEqual(np.median(wide), 2)
            ink.append(d.sum())
        self.assertGreater(ink[0], 1.3 * ink[1])
        V, F = box([-1, 9.5, -0.5], [1, 10.5, 0.5])
        s = SeedBank(V, F, 0, 7, "course", 0.5, 5, mark_width=0.004).marks(V, CAM, 6.0)
        st = solve(flat_ref(CAM, [(9.5, -1, 1, -0.5, 0.5, 7, (0.5, 0.5, 0.5))]), s, dict(FLAT, mark=dict(LOOK["mark"], width=0.2, fade=(0.0, 0.05))), SIZE)
        self.assertTrue(len(st.order) and (st.width < oil.MIN_PX).all() and (st.opacity > 0).all())


class Lines(unittest.TestCase):
    def test_lines_anchored(self):
        """A drawn line's marks lie on it, along it, with ids that hold as the camera moves; nearer, more of them."""
        ln = line(-2, 2)
        a, b, c = marks.place(ln, CAM, 6.0), marks.place(ln, cam_at(0.5, 0.2), 6.0), marks.place(ln, cam_at(0.0, 5.0), 6.0)
        self.assertGreater(len(a.id), 20)
        self.assertEqual(len(np.unique(a.id)), len(a.id))
        self.assertTrue((a.kind == marks.AIR).all())
        np.testing.assert_allclose(a.P[:, 1:], [[10.0, 0.0]] * len(a.id), atol=1e-9)
        self.assertTrue((np.abs(a.P[:, 0]) <= 2).all())
        np.testing.assert_allclose(np.abs(a.T[:, 0]), 1.0)
        np.testing.assert_allclose(a.span.sum(1), 4.0, atol=1e-5)
        common, ia, ib = np.intersect1d(a.id, b.id, return_indices=True)
        self.assertGreater(len(common), 0.8 * len(a.id))
        np.testing.assert_allclose(a.P[ia], b.P[ib], atol=1e-9)
        self.assertGreater(len(c.id), 1.5 * len(a.id))
        self.assertTrue(np.isin(a.id[a.opacity == 1], c.id).all())

    def test_line_colour(self):
        """A line on a surface takes the colour under it times its tone; a glowing one its own light."""
        ref = flat_ref(CAM, [FAR])
        dark = solve(ref, marks.place(line(-2, 2, kind=marks.ON, tone=0.5), CAM, 6.0), LOOK, SIZE)
        np.testing.assert_allclose(dark.c1, 0.2, atol=0.01)
        lit = solve(ref, marks.place(line(-2, 2, tone=0.0, glow=(0.9, 0.5, 0.1)), CAM, 6.0), LOOK, SIZE)
        np.testing.assert_allclose(lit.c1, [[0.9, 0.5, 0.1]] * len(lit.order), atol=0.01)
        hazy = dataclasses.replace(ref, air=np.full(ref.lit.shape, 0.1, np.float32))  # of the wall's 0.4, 0.1 is the haze's
        glazed = dict(LOOK, glaze=1)
        on = solve(hazy, marks.place(line(-2, 2, kind=marks.ON, tone=0.5), CAM, 6.0), glazed, SIZE)
        np.testing.assert_allclose(on.c1, 0.5 * 0.3 + 0.1, atol=0.01)  # the haze lies over a line on the wall
        air = solve(hazy, marks.place(line(-2, 2, tone=0.5), CAM, 6.0), glazed, SIZE)
        np.testing.assert_allclose(air.c1, 0.5 * 0.4, atol=0.01)  # a line in the air darkens all that is behind it

    def test_rank_orders(self):
        """Lines of a higher rank are drawn after those of a lower one, whatever their ids."""
        s = marks.place(marks.join([line(-2, 2, rank=2), line(-2, 2, z=0.1, rank=0), line(-2, 2, z=0.2, rank=1)]), CAM, 6.0)
        st = solve(flat_ref(CAM, [FAR]), s, LOOK, SIZE)
        rank = np.round((SIZE[1] / 2 - 0.5 - st.y) / (0.1 * PPM)).astype(int)  # from its height: 0 -> rank 2, 1 -> 0, 2 -> 1
        self.assertTrue((np.diff(np.array([2, 0, 1])[rank]) >= 0).all())

    def test_single_dab(self):
        """A speck is one mark at its middle, whatever the distance."""
        for cam in (CAM, cam_at(0.0, 7.0)):
            s = marks.place(line(0.0, 0.01, single=True), cam, 6.0)
            self.assertEqual(len(s.id), 1)
            np.testing.assert_allclose(s.P[0], [0.005, 10.0, 0.0])
        self.assertEqual(marks.place(line(0.0, 0.01, single=True), CAM, 6.0).id[0], s.id[0])


class Fall(unittest.TestCase):
    def fall(self, t):
        return marks.Lines(np.array([[0.0, 10.0, 2.0]]), np.array([[0.0, 10.0, -2.0]]), np.array([3]), width_m=0.05, kind=marks.AIR,
                           tone=1.5, flow=0.8 * t)

    def test_fall_flows_pure(self):
        """A fall's strokes move down with t, fade in at its top and out at its foot; a frame alone equals the frame
        in a run."""
        alone = marks.place(self.fall(1.0), CAM, 6.0)
        run = [marks.place(self.fall(t), CAM, 6.0) for t in (0.0, 0.5, 1.0, 1.0 + 1 / 24)]
        for k in ("id", "P", "opacity", "span"):
            np.testing.assert_array_equal(getattr(alone, k), getattr(run[2], k))
        a, b = run[2], run[3]
        common, ia, ib = np.intersect1d(a.id, b.id, return_indices=True)
        self.assertGreater(len(common), 0.9 * len(a.id))
        dz = b.P[ib, 2] - a.P[ia, 2]
        same = dz < 0  # the others went round from the foot to the top
        self.assertGreater(same.mean(), 0.9)
        np.testing.assert_allclose(dz[same], -0.8 / 24, atol=1e-9)
        self.assertTrue((a.opacity[ia][~same] < 0.3).all() and (b.opacity[ib][~same] < 0.3).all())
        ref = flat_ref(CAM, [FAR])
        s0 = solve(ref, alone, LOOK, SIZE)
        solve(ref, run[0], LOOK, SIZE)
        s1 = solve(ref, run[2], LOOK, SIZE)
        for k in ("x", "y", "length", "opacity", "c1", "order"):
            np.testing.assert_array_equal(getattr(s0, k), getattr(s1, k))


class Depth(unittest.TestCase):
    def test_mark_depth(self):
        """A mark behind a wall is not drawn and one that runs behind it ends at the wall's outline; a mark ends at
        its corner; a line on a surface is not drawn where its surface is not."""
        ref = flat_ref(CAM, [FAR, NEAR])
        st = solve(ref, marks.place(line(-3, 3, y=9.9, glow=(1, 1, 1)), CAM, 6.0), FLAT, SIZE)
        self.assertGreater(len(st.order), 5)
        self.assertGreaterEqual(ends(st)[..., 0].min(), px(0.0) - 1.0)  # the wall's outline: x = 0 (at any depth)
        self.assertLessEqual(ends(st)[..., 0].max(), px(3.0 * 10 / 9.9) + 1.0)
        base = OilMedium().composite(solve(ref, marks.place(line(-3, 3, width_m=0.0), CAM, 6.0), FLAT, SIZE), ref, FLAT, SIZE)
        d = np.abs(OilMedium().composite(st, ref, FLAT, SIZE).astype(int) - base).sum(-1)
        self.assertEqual(d[:, :int(px(0.0)) - 2].sum(), 0)
        self.assertGreater(d[:, int(px(0.0)) + 4:].sum(), 0)

        st = solve(flat_ref(CAM, [FAR]), marks.place(line(-1, 1), CAM, 6.0), FLAT, SIZE)  # a line's own ends
        self.assertGreaterEqual(ends(st)[..., 0].min(), px(-1.0) - 1.0)
        self.assertLessEqual(ends(st)[..., 0].max(), px(1.0) + 1.0)

        V, F = box([-1, 9.5, -0.5], [1, 10.5, 0.5])  # a box's creases: no mark runs past its corners
        s = SeedBank(V, F, 0, 7, "course", 0.5, 5).marks(V, CAM, 6.0)
        front = np.isclose(s.P[:, 1], 9.5)
        st = solve(flat_ref(CAM, [(9.5, -1, 1, -0.5, 0.5, 7, (0.5, 0.5, 0.5))]), s, FLAT, SIZE)
        e = ends(st)[np.isin(st.order, s.id[front])]
        self.assertGreater(len(e), 20)
        k = PPM * 10 / 9.5
        self.assertTrue((np.abs(e[..., 0] - px(0.0)) <= k * 1.0 + 1.0).all(), np.abs(e[..., 0] - px(0.0)).max() - k)
        self.assertTrue((np.abs(e[..., 1] - (SIZE[1] / 2 - 0.5)) <= k * 0.5 + 1.0).all())

        inside = solve(flat_ref(CAM, [FAR, (9.8, -1, 1, -1, 1, 3, (0.3, 0.3, 0.3))]), marks.place(line(-0.5, 0.5, lift=0.3), CAM, 6.0), FLAT, SIZE)
        self.assertGreater(len(inside.order), 3)  # a line inside a thing, lifted to its skin, is drawn

        gap = flat_ref(CAM, [(10.0, -20, 0.0, -20, 20, 1, (0.4, 0.4, 0.4))])  # the wall is only left of x = 0
        on = solve(gap, marks.place(line(-3, 3, kind=marks.ON), CAM, 6.0), FLAT, SIZE)
        air = solve(gap, marks.place(line(-3, 3), CAM, 6.0), FLAT, SIZE)
        self.assertLessEqual(ends(on)[..., 0].max(), px(0.0) + 1.0)
        self.assertGreater(ends(air)[..., 0].max(), px(2.0))


class Mover(unittest.TestCase):
    def test_thin_mover_substep(self):
        """A thin thing moving 12 px a frame: over a tenth of a frame its strokes move a tenth as far, and nothing
        else about them changes."""
        ref = flat_ref(CAM, [FAR])
        at = lambda t: solve(ref, marks.place(line(-1 + 9.0 * t, 1 + 9.0 * t, y=9.0, z=0.3 * np.sin(t)), CAM, 6.0), LOOK, SIZE)
        a, b, c = at(0.1), at(0.1 + 1 / 240), at(0.1 + 1 / 24)
        np.testing.assert_array_equal(a.order, b.order)
        np.testing.assert_array_equal(a.order, c.order)
        np.testing.assert_allclose((b.x - a.x) / (c.x - a.x), 0.1, atol=1e-3)
        for k in ("length", "width", "opacity", "c1"):
            np.testing.assert_allclose(getattr(a, k), getattr(b, k), rtol=2e-3, atol=2e-3)


if __name__ == "__main__":
    unittest.main()
