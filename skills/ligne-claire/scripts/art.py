"""Drawn subjects for T1462 in ligne claire: the galley (plank by plank), the standing figure, skies, sea, quay, Athens."""
import math

import numpy as np

import lc
from lc import INK, hexc, mix

OLD = [hexc(h) for h in ("#7d4f2c", "#875733", "#73482a", "#8e5d36", "#7a4c2e")]
NEW = [hexc(h) for h in ("#ecce8e", "#f1d699", "#e6c684", "#efd292", "#e9ca8a")]
BRONZE = hexc("#b98b3e")
SAIL = hexc("#f1e4c4")
SAIL_BAND = hexc("#c9452e")

# ---------- the galley: ship-local px, stern at x<0, bow at x>0, waterline y=0, up is negative ----------
X0, X1 = -392.0, 384.0
KEEL = 62.0
K = 5  # strakes


def top(x):
    u = x / 400
    return -84 + 8 * u * u - 122 * max(0.0, (-u - 0.45) / 0.53) ** 2.2 - 44 * max(0.0, (u - 0.52) / 0.46) ** 2


def bottom(x):
    u = x / 400
    e = min(1.0, max(0.0, (abs(u) - 0.5) / 0.48)) ** (1.3 if u < 0 else 1.6)
    return KEEL + (top(x) - KEEL) * e


def strake_y(x, k):
    """k in 0..K: 0 = sheer, K = keel."""
    f = k / K
    t, b = top(x), bottom(x)
    return t + (b - t) * (f ** 1.08)


def _plank_table():
    rng = np.random.default_rng(1462)
    planks = []
    for k in range(K):
        n = 5
        cuts = np.linspace(X0, X1, n + 1)
        off = (cuts[1] - cuts[0]) * (0.5 if k % 2 else 0.0)
        inner = [c + off for c in cuts[1:-1]]
        if k % 2:
            inner = [c for c in inner if c < X1 - 40]
        edges = [X0] + inner + [X1]
        for a, b in zip(edges[:-1], edges[1:]):
            planks.append({"k": k, "x0": a, "x1": b, "tone": int(rng.integers(0, 5))})
    return planks


PLANKS = _plank_table()
NP = len(PLANKS)
ORDER = list(np.random.default_rng(7).permutation(NP))
VISIBLE_FIRST = sorted(range(NP), key=lambda i: (PLANKS[i]["k"] > 2, ORDER.index(i)))


def plank_poly(p, n=18):
    xs = np.linspace(p["x0"], p["x1"], n)
    a = np.array([[x, strake_y(x, p["k"])] for x in xs])
    b = np.array([[x, strake_y(x, p["k"] + 1)] for x in xs[::-1]])
    return np.vstack([a, b])


def plank_colour(p, s):
    o, nw = OLD[p["tone"]], NEW[p["tone"]]
    return mix(o, nw, s)


def ship(ctx, x, y, s, st, t, flip=False, sail="furled", water=True, oars=False, drop=None, extra=None, lw=2.6,
         eye=True, rock=1.0, hull_only=False, built=None):
    """st: per-plank newness 0..1 (array NP). drop: {i: (dx, dy, rot, alpha)} displaces planks (popping/falling/flying).
    built: per-plank 0..1 visibility (Hobbes' shed); planks with 0 are not drawn."""
    ctx.save()
    bob = rock * (2.5 * math.sin(t * 1.1 + x * 0.01))
    ang = rock * 0.008 * math.sin(t * 0.9 + 1 + x * 0.02)
    ctx.translate(x, y + bob)
    ctx.rotate(ang)
    ctx.scale(-s if flip else s, s)
    w = lw / s
    if not hull_only:
        _rig(ctx, t, sail, w)
    drop = drop or {}
    stern_s = float(np.mean(st[:K]))
    # stern ornament (aplustre): a thick curl, behind the hull
    if built is None or built.min() > 0.99:
        ys = top(X0)
        c = cr_band(np.array([[X0 + 10, ys + 22], [X0 - 4, ys - 20], [X0 - 10, ys - 64], [X0 + 4, ys - 96], [X0 + 30, ys - 104],
                              [X0 + 44, ys - 88], [X0 + 34, ys - 72], [X0 + 20, ys - 78]]), 20, 6)
        lc.shape(ctx, c, plank_colour({"tone": 2}, stern_s), w)
        yb = top(X1)
        c = cr_band(np.array([[X1 - 12, yb + 18], [X1 + 2, yb - 10], [X1 + 6, yb - 36], [X1 + 22, yb - 46], [X1 + 30, yb - 38]]), 14, 6)
        lc.shape(ctx, c, plank_colour({"tone": 1}, float(np.mean(st[-5:]))), w)
    hull = np.vstack([[[xx, top(xx)] for xx in np.linspace(X0, X1, 60)],
                      [[xx, bottom(xx)] for xx in np.linspace(X1, X0, 60)]])
    # planks
    for i, p in enumerate(PLANKS):
        if built is not None and built[i] <= 0:
            continue
        P = plank_poly(p)
        ctx.save()
        if i in drop:
            dx, dy, rot, al = drop[i]
            c = P.mean(0)
            ctx.translate(c[0] + dx / s, c[1] + dy / s)
            ctx.rotate(rot)
            ctx.translate(-c[0], -c[1])
        else:
            al = 1.0
        if built is not None and built[i] < 1:
            c = P.mean(0)
            k = 1 - built[i]
            ctx.translate(c[0] + 520 * k, c[1] - 260 * k * (1 - k) * 4 - 120 * k)
            ctx.rotate(0.6 * k)
            ctx.translate(-c[0], -c[1])
        col = plank_colour(p, float(st[i]))
        lc.fill(ctx, P, col, al)
        _grain(ctx, p, float(st[i]), w, al)
        lc.stroke(ctx, P, w * 0.8, True, alpha=al)
        # trenails at both ends
        for xe in (p["x0"] + 9, p["x1"] - 9):
            ym = 0.5 * (strake_y(xe, p["k"]) + strake_y(xe, p["k"] + 1))
            if lc.dots_ok():
                ctx.arc(xe, ym, 1.9, 0, 2 * math.pi)
                ctx.set_source_rgba(*INK, al)
                ctx.fill()
        ctx.restore()
    if built is None or built.min() > 0.99:
        # wale and sheer line
        sheer = np.array([[xx, top(xx)] for xx in np.linspace(X0, X1, 70)])
        if not lc.MODE["ink_only"]:
            lo = sheer.copy()
            lo[:, 1] += 22 - 8 * np.abs(sheer[:, 0] / 400) ** 4
            sh = np.vstack([sheer + [0, 10], lo[::-1]])
            lc.path(ctx, sh, True)
            ctx.set_source_rgba(0.12, 0.06, 0.02, 0.22)
            ctx.fill()
        lc.stroke(ctx, sheer, w * 2.2)
        lc.stroke(ctx, sheer + [0, 9], w * 0.7)
        # oar ports
        for xx in np.linspace(-270, 250, 13):
            if lc.dots_ok():
                ctx.arc(xx, top(xx) + 17, 4.2, 0, 2 * math.pi)
                ctx.set_source_rgb(*INK)
                ctx.fill()
        # the ram
        ram = np.array([[318, -16], [380, -12], [416, -2], [380, 9], [318, 12]])
        lc.shape(ctx, ram, BRONZE, w)
        lc.stroke(ctx, np.array([[330, -2], [404, -2]]), w * 0.6)
        if eye:
            _eye(ctx, 318, top(318) + 34, w)
        if oars:
            for xx in np.linspace(-250, 230, 12):
                ph = t * 2.6 + xx * 0.004
                a0 = np.array([xx, top(xx) + 17])
                a1 = np.array([xx + 70 + 30 * math.sin(ph), 30])
                lc.stroke(ctx, np.array([a0, a1]), w * 1.4)
        # steering oar
        so = np.array([[-318, top(-318) - 14], [-292, -8]])
        lc.stroke(ctx, so, w * 3.2)
        lc.stroke(ctx, so, w * 1.4, col=hexc("#9a6a3c"))
        lc.shape(ctx, np.array([[-300, -22], [-284, -24], [-280, 6], [-296, 8]]), hexc("#9a6a3c"), w * 0.8)
    if extra:
        extra(ctx, w)
    ctx.restore()


def cr_band(center, wid, n=5):
    C = lc.cr(center, n)
    d = np.gradient(C, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.maximum(np.hypot(*nrm.T), 1e-9)[:, None]
    u = np.linspace(0, 1, len(C))[:, None]
    hw = wid / 2 * (1 - 0.55 * u)
    return np.vstack([C + nrm * hw, (C - nrm * hw)[::-1]])


def _grain(ctx, p, s, w, al):
    rng = np.random.default_rng(int(p["x0"] * 7 + p["k"] * 131) & 0xFFFF)
    col = mix(OLD[p["tone"]], NEW[p["tone"]], s)
    dark = tuple(c * (0.72 if s < 0.5 else 0.86) for c in col)
    for j in range(2 if s > 0.5 else 3):
        f = rng.uniform(0.3, 0.7)
        xa = p["x0"] + (p["x1"] - p["x0"]) * rng.uniform(0.05, 0.3)
        xb = p["x1"] - (p["x1"] - p["x0"]) * rng.uniform(0.05, 0.3)
        xs = np.linspace(xa, xb, 10)
        P = np.array([[xx, strake_y(xx, p["k"] + f) if False else
                       strake_y(xx, p["k"]) + f * (strake_y(xx, p["k"] + 1) - strake_y(xx, p["k"]))] for xx in xs])
        lc.brush(ctx, P, w * 0.9, 0.45, dark, al)
    if s < 0.5:
        xx = p["x0"] + (p["x1"] - p["x0"]) * rng.uniform(0.25, 0.75)
        yy = strake_y(xx, p["k"]) + 0.5 * (strake_y(xx, p["k"] + 1) - strake_y(xx, p["k"]))
        P = lc.circle_pts(xx, yy, 6, 3, 18)
        lc.stroke(ctx, P, w * 0.6, True, col=dark, alpha=al * (1 - 2 * s))


def _eye(ctx, x, y, w):
    a = np.linspace(0, math.pi, 20)
    up = np.stack([x + 24 * np.cos(a)[::-1] * -1, y - 11 * np.sin(a)], 1)
    dn = np.stack([x + 24 * np.cos(a), y + 9 * np.sin(a)], 1)
    P = np.vstack([up, dn])
    lc.shape(ctx, P, hexc("#fbf7ec"), w * 0.9)
    if lc.dots_ok():
        ctx.arc(x + 3, y, 7, 0, 2 * math.pi)
        ctx.set_source_rgb(*INK)
        ctx.fill()
    lc.stroke(ctx, P + [0, 0], w * 0.8, True, col=lc.RED)


def _rig(ctx, t, sail, w):
    mx = 30
    mast_top = -455
    lc.shape(ctx, np.array([[mx - 6, top(mx) + 2], [mx + 6, top(mx) + 2], [mx + 4, mast_top], [mx - 4, mast_top]]),
             hexc("#9a6a3c"), w)
    # stays
    lc.stroke(ctx, np.array([[mx, mast_top + 10], [X1 - 6, top(X1 - 6)]]), w * 0.6)
    lc.stroke(ctx, np.array([[mx, mast_top + 10], [X0 + 30, top(X0 + 30)]]), w * 0.6)
    yard_y = mast_top + 30
    if sail == "set":
        fl = 4 * math.sin(t * 2.1)
        L, R, B = mx - 196, mx + 196, -168
        foot = lc.cr(np.array([[R, B - 6], [mx + 60, B + 10 + fl], [mx - 60, B + 10 + fl], [L, B - 6]]), 8)
        right = lc.cr(np.array([[R - 4, yard_y + 4], [R + 4 + fl * 0.4, (yard_y + B) / 2], [R, B - 6]]), 8)
        left = lc.cr(np.array([[L, B - 6], [L - 4 + fl * 0.4, (yard_y + B) / 2], [L + 4, yard_y + 4]]), 8)
        P = np.vstack([right, foot[1:-1], left])
        lc.shape(ctx, P, SAIL, w)
        ctx.save()
        lc.path(ctx, P, True)
        ctx.clip()
        yb = yard_y + 0.62 * (B - yard_y)
        lc.fill(ctx, np.array([[L - 20, yb], [R + 20, yb], [R + 20, yb + 26], [L - 20, yb + 26]]), SAIL_BAND)
        lc.stroke(ctx, np.array([[L - 20, yb], [R + 20, yb]]), w * 0.7)
        lc.stroke(ctx, np.array([[L - 20, yb + 26], [R + 20, yb + 26]]), w * 0.7)
        ctx.restore()
        for xx in np.linspace(L + 56, R - 56, 5):
            bow_ = (xx - mx) / 196
            lc.stroke(ctx, lc.cr(np.array([[xx, yard_y + 6], [xx + 6 * bow_, (yard_y + B) / 2], [xx + 2 * bow_, B + 8 + fl - 14 * bow_ ** 2]]), 6),
                      w * 0.55)
        lc.stroke(ctx, np.array([[L, B - 6], [L - 50, -110]]), w * 0.6)
        lc.stroke(ctx, np.array([[R, B - 6], [R + 60, -116]]), w * 0.6)
    yard = lc.cr(np.array([[mx - 222, yard_y + 2], [mx, yard_y - 5], [mx + 222, yard_y + 2], [mx + 222, yard_y + 8], [mx, yard_y + 5], [mx - 222, yard_y + 8]]), 5, True)
    lc.shape(ctx, yard, hexc("#9a6a3c"), w)
    if sail == "furled":
        P = lc.cr(np.array([[mx - 216, yard_y + 4], [mx - 100, yard_y + 20], [mx, yard_y + 24], [mx + 100, yard_y + 20],
                            [mx + 216, yard_y + 4], [mx + 100, yard_y + 8], [mx - 100, yard_y + 8]]), 6, True)
        lc.shape(ctx, P, SAIL, w)
        for xx in (-150, -60, 30, 120, 190):
            lc.stroke(ctx, np.array([[mx + xx - 160 * 0 + 0, yard_y + 6], [mx + xx + 8, yard_y + 18]]), w * 0.6)


# ---------- the figure: profile facing right, feet at y=0, head top at about -505 ----------
SIL = np.array([
    [0, -500], [22, -494], [31, -481], [34, -470], [31, -465], [35, -460], [45, -450], [37, -446], [37, -441],
    [34, -438], [36, -435], [32, -428], [24, -423], [12, -418], [11, -405], [17, -393], [27, -376], [31, -350],
    [27, -310], [22, -280], [25, -250], [25, -210], [20, -140], [16, -60], [14, -24], [30, -15], [44, -6], [45, 0],
    [-20, 0], [-23, -10], [-15, -32], [-21, -100], [-15, -140], [-23, -210], [-31, -246], [-25, -286], [-29, -340],
    [-31, -374], [-24, -392], [-14, -404], [-14, -418], [-22, -434], [-33, -446], [-37, -464], [-33, -482],
    [-21, -495]])
ARM = np.array([[-12, -380], [-13, -340], [-9, -300], [-3, -262], [-1, -238], [-1, -222], [7, -207], [16, -213],
                [16, -238], [14, -262], [10, -300], [12, -340], [13, -380], [2, -392]])
EYE = (22, -466)
HAIR = np.array([[33, -480], [24, -494], [0, -503], [-22, -499], [-36, -484], [-40, -462], [-35, -444], [-24, -432],
                 [-14, -442], [-12, -460], [-2, -472], [14, -476], [26, -474]])
BRAIN = np.array([[-31, -458], [-33, -476], [-22, -492], [0, -497], [20, -491], [29, -480], [27, -471], [10, -470],
                  [-6, -466], [-20, -458]])
SKIN = hexc("#f3c9a2")


def sil_poly():
    return lc.cr(SIL, 6, True)


def figure(ctx, x, y, s, mode, t=0.0, st=None, lw=2.6, brain=0.0, lens=0.0, hl=None):
    """mode 'planks': the body built from strakes (st newness per strake, top to bottom); 'dressed': flat colours."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    w = lw / s
    S = sil_poly()
    A = lc.cr(ARM, 6, True)
    if mode == "planks":
        n = len(st)
        ys = np.linspace(-506, 4, n + 1)

        def bands(clipP, arm=False):
            ctx.save()
            lc.path(ctx, clipP, True)
            ctx.clip()
            for i in range(n):
                tone = (i * 3 + (2 if arm else 0)) % 5
                col = mix(OLD[tone], NEW[tone], float(st[i]))
                y0 = ys[i] + 2.5 * math.sin(i * 1.3)
                y1 = ys[i + 1] + 2.5 * math.sin((i + 1) * 1.3)
                P = np.array([[-80, y0], [80, y0 + 2], [80, y1 + 2], [-80, y1]])
                lc.fill(ctx, P, col)
                lc.stroke(ctx, P[:2], w * 0.7)
                if not arm:
                    xj = (14 if i % 2 else -12) + 5 * math.sin(i * 2.1)
                    lc.stroke(ctx, np.array([[xj, y0], [xj, y1]]), w * 0.6)
                    if lc.dots_ok():
                        ctx.arc(xj - 4.5, 0.5 * (y0 + y1), 2.4 / s, 0, 2 * math.pi)
                        ctx.set_source_rgb(*INK)
                        ctx.fill()
                    g = np.array([[xj + (18 if i % 2 else -40), 0.5 * (y0 + y1) + 1], [xj + (36 if i % 2 else -20), 0.5 * (y0 + y1) - 1]])
                    lc.brush(ctx, g, w * 0.6, 0.4, tuple(c * 0.8 for c in col))
            ctx.restore()

        bands(S)
        if brain > 0:
            B = lc.cr(BRAIN, 6, True)
            lc.fill(ctx, B, OLD[3], brain)
            ctx.save()
            ctx.set_dash([5 / s * 1.6, 4 / s * 1.6])
            lc.stroke(ctx, B, w * 0.8, True, alpha=brain)
            ctx.restore()
            for g in ([[-26, -470], [-16, -480], [-4, -474], [8, -484], [18, -480]], [[-22, -462], [-8, -467], [8, -474], [22, -476]],
                      [[-6, -490], [6, -488], [16, -490]]):
                lc.brush(ctx, lc.cr(np.array(g, float), 5), w * 0.8, 0.4, alpha=brain)
        lc.stroke(ctx, S, w * 1.15, True)
        bands(A, arm=True)
        lc.stroke(ctx, A, w, True)
    else:
        ctx.save()
        lc.path(ctx, S, True)
        ctx.clip()
        lc.fill(ctx, lc.rect_pts(-80, -520, 160, 125), SKIN)
        lc.fill(ctx, lc.rect_pts(-80, -400, 160, 168), hexc("#3d7a8c"))
        lc.fill(ctx, lc.rect_pts(-80, -235, 160, 216), hexc("#5a5148"))
        lc.fill(ctx, lc.rect_pts(-80, -20, 160, 30), hexc("#2e2723"))
        lc.stroke(ctx, np.array([[-80, -398], [80, -398]]), w)
        lc.stroke(ctx, np.array([[-80, -234], [80, -234]]), w)
        lc.stroke(ctx, np.array([[-80, -19], [80, -19]]), w * 0.8)
        ctx.restore()
        lc.shape(ctx, lc.cr(HAIR, 5, True), hexc("#3a2a20"), w)
        lc.stroke(ctx, S, w * 1.1, True)
        lc.fill(ctx, A, hexc("#3d7a8c"))
        ctx.save()
        lc.path(ctx, A, True)
        ctx.clip()
        lc.fill(ctx, lc.rect_pts(-40, -240, 80, 60), SKIN)
        lc.stroke(ctx, np.array([[-40, -240], [40, -238]]), w * 0.8)
        ctx.restore()
        lc.stroke(ctx, A, w, True)
        # ear
        lc.brush(ctx, lc.cr(np.array([[-4, -462], [-12, -458], [-12, -450], [-4, -447]], float), 5), w * 1.1, 0.3)
    # eye: a dot (and a lens when asked)
    ex, ey = EYE
    if lens > 0:
        lc.shape(ctx, lc.circle_pts(ex, ey, 9, 6, 30), hexc("#fbf7ec"), w * 0.8)
        lc.fill(ctx, lc.circle_pts(ex + 3, ey, 4.2, 4.6, 24), OLD[3], lens)
        lc.stroke(ctx, lc.circle_pts(ex + 3, ey, 4.2, 4.6, 24), w * 0.6, True, alpha=lens)
    else:
        if lc.dots_ok():
            ctx.arc(ex, ey, 3.2, 0, 2 * math.pi)
            ctx.set_source_rgb(*INK)
            ctx.fill()
    if mode == "dressed" or lens <= 0:
        lc.brush(ctx, np.array([[ex - 9, ey - 12], [ex, ey - 15], [ex + 9, ey - 12]], float), w * 1.2, 0.4)
    if hl:
        hl(ctx, w)
    ctx.restore()


# ---------- scenery ----------
def sky(ctx, W, H, bands):
    """bands: [(y_from, colour)], flat horizontal bands top to bottom."""
    for i, (y0, c) in enumerate(bands):
        y1 = bands[i + 1][0] if i + 1 < len(bands) else H
        lc.fill(ctx, lc.rect_pts(-5, y0, W + 10, y1 - y0 + 1), c)


def sea(ctx, W, H, y, t, col=hexc("#3f88bf"), far=hexc("#6ea7cf"), seed=0, n=46):
    lc.fill(ctx, lc.rect_pts(-5, y, W + 10, H - y + 5), col)
    lc.fill(ctx, lc.rect_pts(-5, y, W + 10, 26), far)
    lc.stroke(ctx, np.array([[-5, y], [W + 5, y]]), 2.2)
    lc.waves(ctx, 0, W, y + 34, H, t, seed, n)


def fore(ctx, W, H, y, t, col=hexc("#3f88bf"), seed=0, n=12):
    """Water in front of a hull: covers everything below its waterline."""
    lc.fill(ctx, lc.rect_pts(-5, y + 2, W + 10, H - y + 5), col)
    lc.waves(ctx, 0, W, y + 30, H, t, seed + 100, n)


def waterline(ctx, x0, x1, y, t, seed=0):
    """Ink ripple lines where a hull meets the water."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(x0, x1, 7)
    for a, b in zip(xs[:-1], xs[1:]):
        if rng.uniform() < 0.25:
            continue
        P = np.array([[a + 6, y + 3 + math.sin(t * 2 + a) * 1.5], [(a + b) / 2, y + 6], [b - 6, y + 3]])
        lc.brush(ctx, P, 2.0, 0.4)


def hills(ctx, W, y, col, seed=0, amp=40, lw=2.2):
    rng = np.random.default_rng(seed)
    xs = np.linspace(-20, W + 20, 9)
    pts = [[-20, y + 200]] + [[x, y - amp * rng.uniform(0.2, 1.0)] for x in xs] + [[W + 20, y + 200]]
    P = lc.cr(pts, 8)
    lc.shape(ctx, P, col, lw)


def acropolis(ctx, x, y, s, lw=2.4):
    """The rock and a small Parthenon on it; x, y = foot centre."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    w = lw / s
    rock = lc.cr(np.array([[-330, 0], [-260, -60], [-200, -96], [-150, -110], [150, -112], [200, -98], [250, -70],
                           [330, 0]]), 8)
    lc.shape(ctx, np.vstack([rock, [[330, 40], [-330, 40]]]), hexc("#d4a86c"), w)
    for g in ([[-220, -60], [-180, -40], [-150, -44]], [[120, -80], [160, -58], [200, -60]],
              [[-60, -70], [-20, -52]], [[40, -40], [90, -30]]):
        lc.brush(ctx, np.array(g, float), w * 1.2, 0.4)
    # Parthenon
    base = -112
    lc.shape(ctx, lc.rect_pts(-95, base - 10, 190, 10), hexc("#efe2c4"), w)
    lc.shape(ctx, lc.rect_pts(-88, base - 18, 176, 8), hexc("#efe2c4"), w)
    cols = np.linspace(-78, 78, 8)
    lc.shape(ctx, lc.rect_pts(-84, base - 78, 168, 60), hexc("#e9d9b8"), w * 0.6)
    for cx in cols:
        lc.shape(ctx, lc.rect_pts(cx - 5, base - 76, 10, 58), hexc("#f7eedb"), w * 0.8)
    lc.shape(ctx, lc.rect_pts(-90, base - 92, 180, 14), hexc("#efe2c4"), w)
    lc.shape(ctx, np.array([[-92, base - 92], [0, base - 118], [92, base - 92]]), hexc("#efe2c4"), w)
    ctx.restore()


def quay(ctx, x0, x1, y, depth, t, col=hexc("#d8c49a"), lw=2.4, seed=3):
    """Stone quay seen side-on: a top edge and courses of blocks down to the water."""
    lc.shape(ctx, lc.rect_pts(x0, y, x1 - x0, depth), col, lw)
    rng = np.random.default_rng(seed)
    rows = 3
    hh = depth / rows
    for r in range(rows):
        yy = y + r * hh
        if r:
            lc.stroke(ctx, np.array([[x0, yy], [x1, yy]]), lw * 0.8)
        xx = x0 + (r % 2) * 40 + rng.uniform(10, 50)
        while xx < x1 - 10:
            lc.stroke(ctx, np.array([[xx, yy], [xx, yy + hh]]), lw * 0.8)
            xx += rng.uniform(70, 130)
    lc.fill(ctx, lc.rect_pts(x0, y, x1 - x0, 7), tuple(c * 0.86 for c in col))
    lc.stroke(ctx, np.array([[x0, y + 7], [x1, y + 7]]), lw * 0.6)


def bollard(ctx, x, y, lw=2.4):
    lc.shape(ctx, np.array([[x - 10, y], [x - 8, y - 26], [x - 13, y - 32], [x + 13, y - 32], [x + 8, y - 26],
                            [x + 10, y]]), hexc("#6b6157"), lw)


def gull(ctx, x, y, s, t, ph=0.0):
    f = math.sin(t * 5 + ph) * 0.35
    P = np.array([[x - 18 * s, y - 4 * s * (1 + f)], [x - 8 * s, y - 9 * s * (1 + f)], [x, y],
                  [x + 8 * s, y - 9 * s * (1 + f)], [x + 18 * s, y - 4 * s * (1 + f)]])
    lc.brush(ctx, lc.cr(P, 4), 2.6 * s ** 0.5, 0.3)


def sun(ctx, x, y, r, col=hexc("#f6d27a"), lw=2.4):
    lc.shape(ctx, lc.circle_pts(x, y, r, n=64), col, lw)


def town(ctx, x0, x1, y, seed=0, lw=2.0):
    """A row of small whitewashed harbour houses with tiled or flat roofs, base on y."""
    rng = np.random.default_rng(seed)
    x = x0
    while x < x1:
        w = rng.uniform(34, 62)
        h = rng.uniform(22, 44)
        yy = y - rng.uniform(0, 14)
        wall = hexc("#f4ecdc") if rng.uniform() < 0.7 else hexc("#e9cfa4")
        lc.shape(ctx, lc.rect_pts(x, yy - h, w, h + 16), wall, lw)
        if rng.uniform() < 0.6:
            lc.shape(ctx, np.array([[x - 4, yy - h], [x + w / 2, yy - h - 14], [x + w + 4, yy - h]]), hexc("#c8603e"), lw)
        for k in range(int(w // 22)):
            lc.fill(ctx, lc.rect_pts(x + 7 + k * 20, yy - h + 9, 7, 9), hexc("#2b2622"))
        x += w + rng.uniform(-6, 10)


def amphora(ctx, x, y, s=1.0, col=hexc("#c27a46"), lw=2.2):
    P = np.array([[0, 0], [-7, -10], [-15, -34], [-14, -52], [-8, -60], [-6, -68], [-9, -72], [9, -72], [6, -68],
                  [8, -60], [14, -52], [15, -34], [7, -10]]) * s + [x, y]
    lc.shape(ctx, lc.cr(P, 4, True), col, lw)
    lc.stroke(ctx, lc.cr(np.array([[-6, -66], [-16, -62], [-14, -52]]) * s + [x, y], 5), lw)
    lc.stroke(ctx, lc.cr(np.array([[6, -66], [16, -62], [14, -52]]) * s + [x, y], 5), lw)
    lc.stroke(ctx, np.array([[-14, -44], [14, -44]]) * s + [x, y], lw * 0.7)


def coil(ctx, x, y, s=1.0, lw=2.2):
    lc.shape(ctx, lc.circle_pts(x, y - 10 * s, 34 * s, 12 * s, 40), hexc("#c9a466"), lw)
    for r in (24, 14):
        lc.stroke(ctx, lc.circle_pts(x, y - 12 * s, r * s, r * 0.33 * s, 40), lw * 0.8, True)


def far_sail(ctx, x, y, s=1.0, lw=1.8):
    lc.shape(ctx, np.array([[x - 22 * s, y], [x + 22 * s, y], [x + 16 * s, y + 7 * s], [x - 16 * s, y + 7 * s]]), hexc("#6b4a30"), lw)
    lc.shape(ctx, np.array([[x - 12 * s, y - 34 * s], [x + 12 * s, y - 34 * s], [x + 12 * s, y - 6 * s], [x - 12 * s, y - 6 * s]]),
             hexc("#f1e4c4"), lw)
    lc.stroke(ctx, np.array([[x, y - 38 * s], [x, y]]), lw)


def saw(ctx, x, y, lw=2.2):
    lc.shape(ctx, np.array([[x, y], [x + 150, y + 8], [x + 150, y + 30], [x, y + 34]]), hexc("#b9bec2"), lw)
    teeth = [[x + 150 - k * 10, y + 30 + (4 if k % 2 else 0)] for k in range(16)]
    lc.stroke(ctx, np.array(teeth), lw * 0.7)
    lc.shape(ctx, np.array([[x - 40, y - 4], [x + 4, y - 2], [x + 4, y + 38], [x - 40, y + 40]]), hexc("#8a5a33"), lw)
    lc.fill(ctx, lc.circle_pts(x - 20, y + 18, 9, 11, 20), hexc("#5d6c7a"))
    lc.stroke(ctx, lc.circle_pts(x - 20, y + 18, 9, 11, 20), lw * 0.8, True)
    ctx.arc(x + 140, y + 12, 3, 0, 2 * math.pi)
    ctx.set_source_rgb(*INK)
    ctx.fill()


def adze(ctx, x, y, lw=2.2):
    lc.shape(ctx, np.array([[x - 5, y], [x + 5, y], [x + 5, y + 120], [x - 5, y + 120]]), hexc("#9a6a3c"), lw)
    lc.shape(ctx, lc.cr(np.array([[x - 4, y + 4], [x - 30, y + 10], [x - 46, y + 26], [x - 36, y + 26], [x - 20, y + 18], [x - 4, y + 16]]), 4, True),
             hexc("#8d969c"), lw)
