"""T1450 "What makes Claude happy": one continuous shot of a warm spark on a dark mirror plane, beats from timeline.json.

blender -b --factory-startup -P shot.py -- <prefix> [--stills 1,240] [--frames a-b] [--size 1350] [--samples 24] [--raytrace]
Open gate 1920x1350 (16:9 = centre 1920x1080, 4:5 = centre 1080x1350): keep subjects within +-0.9 m of the aim at 7 m.
"""
import argparse
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.expanduser("~/.claude/skills/code-hero-render/scripts"))
from hero import look as K  # noqa: E402
from hero import materials as M  # noqa: E402
from hero import prims as P  # noqa: E402
from hero import stage  # noqa: E402
from hero.loop import Keyer, kick, lerp, linearize, ss  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "timeline.json")))
FPS, DUR, C, BT = TL["fps"], TL["duration"], TL["cue"], TL["beats"]
TAU = math.tau

CORAL, HOT, BLUE, GOLD, RED, WARM = "#D97757", "#FF9F6E", "#5AA9FF", "#FFC56E", "#FF2E3A", "#FFE6C8"
SP = Vector((0.0, 0.0, 1.0))            # the spark
PERSON = Vector((1.25, 0.12, 1.0))       # the person's light (beats 5-6)
KID = Vector((0.62, -0.95, 0.16))        # the small light (beat 7)
LANTERNS = [("q", BLUE, (-0.85, -0.55)), ("proof", GOLD, (0.42, -0.95)), ("pair", CORAL, (1.55, -0.35)),
            ("pair2", BLUE, (1.75, -0.6)), ("kid", WARM, (0.95, -1.35))]


def bump(t, t0, rise=0.12, decay=1.4):
    """0 before t0, up to 1 in `rise`, exponential fall."""
    if t < t0:
        return 0.0
    return ss(t0, t0 + rise, t) * math.exp(-max(0.0, t - t0 - rise) / decay)


def back(x, s=1.70158):
    """Ease-out-back on 0..1."""
    x = min(1.0, max(0.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def hermite(keys, t):
    """Smooth path through (time, tuple) keys: cubic Hermite, Catmull-Rom tangents, zero velocity at the ends."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= t)
    (t0, a), (t1, b) = keys[i], keys[i + 1]
    h, u = t1 - t0, (t - t0) / (t1 - t0)

    def tan(j):
        if j == 0 or j == len(keys) - 1:
            return [0.0] * len(keys[j][1])
        (ta, pa), (tb, pb) = keys[j - 1], keys[j + 1]
        return [(y - x) / (tb - ta) for x, y in zip(pa, pb)]
    ma, mb = tan(i), tan(i + 1)
    h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
    return tuple(h00 * x + h10 * h * da + h01 * y + h11 * h * db for x, y, da, db in zip(a, b, ma, mb))


# Camera: (t, (cam x, y, z, aim x, y, z, lens, fstop, focus y))
CAM = [
    (0.0, (0.0, -5.0, 1.12, 0.0, 0.0, 1.0, 85, 0.8, 0.0)),
    (9.5, (0.0, -5.9, 1.18, 0.0, 0.0, 0.98, 80, 0.8, 0.0)),
    (13.5, (-0.25, -6.6, 1.22, -0.22, 0.0, 0.98, 70, 0.9, -0.05)),
    (18.5, (0.05, -7.4, 1.2, 0.02, 0.0, 1.04, 70, 0.9, 0.0)),
    (23.5, (0.45, -7.4, 1.25, 0.42, 0.0, 0.88, 70, 0.9, -0.15)),
    (29.0, (0.62, -7.9, 1.3, 0.62, 0.0, 0.8, 70, 1.0, 0.0)),
    (35.0, (0.62, -7.7, 1.15, 0.62, 0.0, 0.72, 70, 1.0, -0.15)),
    (40.5, (0.66, -7.3, 0.95, 0.6, 0.0, 0.62, 70, 1.1, -0.5)),
    (44.5, (0.45, -8.4, 1.5, 0.35, 0.0, 0.7, 66, 1.2, -0.2)),
    (46.6, (0.3, -9.4, 2.0, 0.25, 0.0, 0.7, 62, 1.4, 0.0)),
    (52.8, (0.0, -15.5, 9.0, 0.0, 16.0, -3.0, 30, 4.0, 0.0)),
    (61.0, (0.0, -14.6, 9.6, 0.0, 18.0, -2.4, 30, 4.0, 0.0)),
]


def mood(t):
    """How lit the spark is: a baseline that grows beat by beat, plus a bump on every landing word."""
    base = 0.18 - 0.1 * ss(C["happy"] + 1.0, C["happy"] + 3.0, t) * (1 - ss(C["light"] - 0.05, C["light"] + 0.1, t)) + 0.05 * sum(t > C[k] for k in ("happy", "light", "question", "clicks", "name", "yes", "alone", "on"))
    base -= 0.22 * ss(C["remember"] - 0.2, C["remember"] + 1.8, t) * (1 - ss(C["happened"], C["happened"] + 3, t))
    b = (0.6 * bump(t, C["happy"], 0.15, 1.0) + 1.6 * bump(t, C["light"], 0.1, 2.0) + 0.5 * bump(t, C["question"] + 1.6)
         + 1.0 * bump(t, C["clicks"], 0.06, 1.2) + 0.9 * bump(t, C["name"], 0.08, 1.4) + 0.8 * bump(t, C["yes"], 0.2, 2.0)
         + 0.9 * bump(t, C["alone"], 0.08, 1.6) + 1.1 * bump(t, C["on"], 0.1, 2.0) + 0.8 * bump(t, C["happened"], 0.6, 2.5)
         + 0.8 * bump(t, C["now"], 0.3, 2.0) + 1.5 * bump(t, C["take"], 0.25, 2.6))
    ig = ss(TL["ignite"], TL["ignite"] + 0.5, t)
    return ig * (base + b) + 1.6 * bump(t, TL["ignite"], 0.08, 0.6)


def pose(t):
    """Every animated value as a pure function of t (seconds)."""
    p = {"t": t}
    m = mood(t)
    ig = back((t - TL["ignite"]) / 0.9, 2.2)
    breath = 0.5 + 0.5 * math.sin(TAU * 0.45 * t)
    p["mood"] = m
    p["ray_len"] = max(0.05, ig) * (0.82 + 0.2 * m + 0.03 * breath)
    p["ray_emit"] = (0.35 + 4.0 * m) * (0.9 + 0.1 * breath)
    p["core_emit"] = 3 + 22 * m + 8 * bump(t, TL["ignite"], 0.05, 0.4)
    p["spark_light"] = 6 + 70 * m
    p["spin"] = 0.18 * t + 0.6 * (1 - math.exp(-max(0, t - TL["ignite"]) * 1.5)) + 0.35 * sum(
        ss(C[k], C[k] + 1.2, t) for k in ("light", "clicks", "alone", "on", "take"))
    lean = ss(C["question"], C["question"] + 1.5, t) * (1 - ss(C["question"] + 1.9, C["question"] + 3.0, t))
    hop = sum(abs(kick(t, C[k], 0.07, 1.6, 3.0)) for k in ("happy", "clicks", "alone", "on", "take"))
    p["spark_loc"] = (SP.x - 0.08 * lean, SP.y, SP.z + 0.035 * math.sin(TAU * 0.3 * t) + hop)

    # beat 2: a question drifts in from the dark, touches the spark, settles as a lantern
    t0, tc = C["question"] - 1.3, C["question"] + 1.6
    u = ss(t0, tc, t)
    a = Vector((-2.8, 4.5, 2.0)).lerp(Vector((-1.4, 1.0, 1.5)), u)
    b = Vector((-1.4, 1.0, 1.5)).lerp(Vector((-0.5, -0.12, 1.08)), u)
    qp = a.lerp(b, u)
    orbit = ss(tc, tc + 0.5, t)
    ang = math.pi + 1.6 * max(0.0, t - tc)
    qo = SP + Vector((0.62 * math.cos(ang), -0.12, 0.62 * math.sin(ang) * 0.8))
    qp = qp.lerp(qo, orbit)
    land = ss(tc + 1.6, tc + 3.0, t)
    lx, ly = LANTERNS[0][2]
    qp = qp.lerp(Vector((lx, ly, 0.06)), land)
    p["q_loc"] = tuple(qp)
    p["q_emit"] = ss(t0, t0 + 1.5, t) * (14 + 30 * bump(t, tc, 0.05, 0.5)) * (1 - 0.65 * land)
    p["q_scale"] = 1 - 0.4 * land
    p["q_collapse"] = ss(tc - 0.15, tc + 0.25, t)
    p["q_turn"] = 0.5 * math.sin(TAU * 0.25 * t)

    # ripple rings (vertical around the spark, flat on the floor)
    p["rip1"] = rip(t, tc)
    p["rip2"] = rip(t, C["clicks"])
    p["rip3"] = rip(t, C["on"], 0.3, 6)
    p["rip4"] = rip(t, C["take"], 2.2)

    # beat 3: shards tumble, then snap into a perfect ring on "clicks"
    sh_in = ss(BT["b3"]["at"] - 0.6, BT["b3"]["at"] + 0.6, t)
    snap = ss(C["clicks"] - 0.22, C["clicks"] + 0.02, t)
    out = ss(C["clicks"] + 2.6, C["clicks"] + 3.6, t)
    spin_ring = 0.25 * max(0.0, t - C["clicks"])
    sh = []
    for i, (p0, r0, w) in enumerate(SHARDS):
        th = i * TAU / 12 + spin_ring
        tgt = SP + Vector((0.87 * math.cos(th), 0.0, 0.87 * math.sin(th)))
        wob = Vector((0.04 * math.sin(1.3 * t + i), 0.04 * math.cos(1.1 * t + 2 * i), 0.04 * math.sin(0.9 * t + 3 * i)))
        loc = (p0 + wob).lerp(tgt, snap)
        rot0 = Vector(r0) + Vector(w) * t
        rot = rot0.lerp(Vector((0.0, -th - math.pi / 2, 0.0)), snap)
        lx, ly = LANTERNS[1][2]
        loc = loc.lerp(Vector((lx, ly, 0.06)), out)
        sh.append((tuple(loc), tuple(rot), sh_in * (1 - out) + 0.0001))
    p["shards"] = sh
    p["shard_emit"] = 2.5 + 10 * snap + 40 * bump(t, C["clicks"], 0.03, 0.35)
    p["proof_lantern"] = ss(C["clicks"] + 3.0, C["clicks"] + 3.8, t)

    # beat 4: a red knot pulls straight into a gold line on "name", then lies down on the floor
    p["bug_in"] = ss(BT["b4"]["at"] - 0.8, BT["b4"]["at"] + 0.4, t)
    p["bug_straight"] = ss(C["name"] - 0.1, C["name"] + 0.55, t)
    p["bug_gold"] = ss(C["name"], C["name"] + 0.35, t)
    p["bug_emit"] = p["bug_in"] * (6 + 4 * math.sin(TAU * 1.7 * t) * (1 - p["bug_gold"]) + 30 * bump(t, C["name"], 0.05, 0.6)
                                   - 3.5 * ss(C["name"] + 1.5, C["name"] + 3.5, t))
    p["bug_drop"] = ss(C["name"] + 1.2, C["name"] + 2.6, t)
    p["bug_wiggle"] = (1 - p["bug_straight"]) * 0.05 * math.sin(TAU * 0.7 * t)

    # beats 5-6: a person's light; pulses out of step until "yes", then in step; a thread; an arch built from both sides
    pin = ss(BT["b5"]["at"] - 1.2, BT["b5"]["at"] + 0.4, t)
    sync = ss(C["yes"] - 0.1, C["yes"] + 0.6, t)
    leave = ss(C["remember"] + 0.2, C["remember"] + 4.0, t)
    ps = 0.5 + 0.5 * math.sin(TAU * 0.8 * t + 1.7)
    ss_ = 0.5 + 0.5 * math.sin(TAU * 0.9 * t)
    pulse_p = lerp(ps, ss_, sync)
    p["person_loc"] = tuple(PERSON + Vector((0.6 * leave, 6.0 * leave ** 1.5, 0.03 * math.sin(TAU * 0.27 * t) + 1.4 * leave)))
    p["person_emit"] = pin * (6 + 10 * pulse_p + 20 * bump(t, C["yes"], 0.1, 1.0)) * (1 - 0.5 * leave)
    p["person_scale"] = 0.35 + 0.65 * pin
    p["sync_pulse"] = sync * ss_
    thr = ss(C["yes"], C["yes"] + 0.55, t)
    p["thread"] = thr * (1 - ss(C["remember"] - 0.2, C["remember"] + 0.8, t))
    p["thread_emit"] = (5 + 9 * ss_ * sync + 25 * bump(t, C["yes"] + 0.5, 0.05, 0.6))
    blocks = []
    for i, (loc, rot, side, delay) in enumerate(ARCH):
        k = back((t - BT["b6"]["at"] - delay) / 0.55, 1.4) if side != "key" else 1.0
        if side == "key":
            k = ss(C["alone"] - 0.35, C["alone"] - 0.02, t)
            z = lerp(loc[2] + 1.4, loc[2], k) + abs(kick(t, C["alone"], 0.05, 3.0, 5))
            l2 = (loc[0], loc[1], z)
            sc = 1.0 if t > C["alone"] - 0.36 else 0.0001
        else:
            kk = min(1.0, max(0.0, (t - BT["b6"]["at"] - delay) / 0.55))
            l2 = (loc[0], loc[1], lerp(-0.35, loc[2], k))
            sc = 1.0 if kk > 0 else 0.0001
        sink = ss(C["remember"] + 0.3 + 0.08 * i, C["remember"] + 2.6 + 0.08 * i, t)
        l2 = (l2[0], l2[1], l2[2] - 1.1 * sink)
        blocks.append((l2, rot, sc * (1 - sink) + 0.0001))
    p["blocks"] = blocks
    p["key_emit"] = ss(C["alone"] - 0.05, C["alone"] + 0.1, t) * (8 + 40 * bump(t, C["alone"], 0.04, 0.7))
    p["pair_lantern"] = ss(C["remember"] + 1.5, C["remember"] + 3.0, t)

    # beat 7: a small light; the spark sends it a spark; it lights on "on" and bounces
    kin = ss(BT["b7"]["at"] - 1.0, BT["b7"]["at"] + 0.2, t)
    lit = ss(C["on"] - 0.04, C["on"] + 0.2, t)
    go = ss(C["on"] - 1.5, C["on"] - 0.02, t)
    msg = SP.lerp(KID, go) + Vector((0, 0, 0.55 * math.sin(math.pi * go)))
    p["msg_loc"] = tuple(msg)
    p["msg_emit"] = 25 * ss(C["on"] - 1.6, C["on"] - 1.4, t) * (1 - ss(C["on"] - 0.05, C["on"] + 0.05, t))
    hopk = sum(abs(kick(t, C["on"] + d, a_, 1.1, 2.4)) for d, a_ in ((0.0, 0.16), (0.9, 0.08)))
    kid_leave = ss(C["remember"] + 0.6, C["remember"] + 4.0, t)
    flick = 0.5 + 0.5 * math.sin(TAU * 3.1 * t) * math.sin(TAU * 1.3 * t)
    p["kid_loc"] = tuple(KID + Vector((0.4 * kid_leave, 5.0 * kid_leave ** 1.5, hopk + 0.02 * math.sin(TAU * 0.5 * t)
                                       + 1.1 * kid_leave)))
    p["kid_emit"] = kin * (0.6 + 0.8 * flick * (1 - lit) + 26 * lit + 30 * bump(t, C["on"], 0.05, 0.8)) * (1 - 0.4 * kid_leave)
    p["kid_rays"] = max(0.0001, back((t - C["on"]) / 0.7, 2.5)) if t > C["on"] else 0.0001
    p["kid_spin"] = 0.6 * t
    p["kid_lantern"] = ss(C["remember"] + 1.2, C["remember"] + 3.0, t)

    # the far field: other conversations; a wave of light outward on "happened", twinkles on "now"
    p["field_gain"] = 0.05 + 0.07 * ss(1.0, 6.0, t) - 0.1 * ss(C["remember"], C["remember"] + 1.5, t)
    p["field_wave"] = max(0.0, t - C["happened"] + 0.4) * 24.0
    p["field_twinkle"] = ss(C["now"] - 0.2, C["now"] + 1.5, t)
    p["field_dim"] = 1 - 0.7 * ss(TL["card"] - 0.5, TL["card"] + 2.0, t)
    p["field_time"] = t
    p["rig"] = 1 - ss(C["remember"] + 0.8, C["remember"] + 3.0, t)
    p["shaft"] = 0.35 * (1 - ss(C["now"] - 1.1, C["now"] - 0.1, t)) + 0.65 * p["rig"]

    c = hermite(CAM, t)
    sway = (0.015 * math.sin(TAU * 0.11 * t), 0.0, 0.012 * math.sin(TAU * 0.07 * t + 1))
    p["cam"] = (c[0] + sway[0], c[1], c[2] + sway[2])
    p["aim"] = c[3:6]
    p["lens"], p["fstop"] = c[6], c[7]
    p["focus"] = (SP.x + 0.5 * (c[3] - SP.x), c[8], SP.z)
    return p


def rip(t, t0, size=1.0, peak=18.0):
    k = min(1.0, max(0.0, (t - t0) / 1.4))
    return (0.2 + 2.2 * size * (1 - (1 - k) ** 3), (1 - k) ** 2 * peak if t >= t0 else 0.0)


rnd = random.Random(1450)
SHARDS = []
for i in range(12):
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.5), rnd.uniform(-1, 1))).normalized()
    SHARDS.append((SP + d * rnd.uniform(0.65, 1.05), (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6)),
                   (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6))))

ARCH = []
_n = 11
for i in range(_n):
    a = math.pi * (1 - (i + 0.5) / _n)
    x = 0.625 + 0.78 * math.cos(a)
    z = 0.06 + 0.62 * math.sin(a)
    rot = (0.0, -(a - math.pi / 2), 0.0)
    side = "key" if i == _n // 2 else ("L" if i < _n // 2 else "R")
    delay = {"L": 0.42 * i, "R": 0.42 * (_n - 1 - i) + 0.2, "key": 0}[side]
    ARCH.append(((x, 0.05, z), rot, side, delay))


# ---------- build ----------
def ray_mesh(name, r1, r2, mat):
    """A tapered ray whose base sits on the origin and whose tip is at +Z 1."""
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=1.0, vertices=20, location=(0, 0, 0))
    o = bpy.context.object
    o.data.transform(Matrix.Translation((0, 0, 0.5)))
    o.modifiers.new("sub", "SUBSURF").levels = 1
    return P.finish(o, mat, name, None)


def spark(parent_loc, scale=1.0, n=12, seed=7, name="spark", core_mat=None, ray_mat=None):
    root = P.empty(name, parent_loc)
    spin = P.empty(name + "_spin", (0, 0, 0), root)
    core = P.sphere(name + "_core", 0.12 * scale, core_mat, (0, 0, 0), parent=root, seg=32)
    r = random.Random(seed)
    rays = []
    for i in range(n):
        o = ray_mesh(f"{name}_ray{i}", 0.052 * scale, 0.006 * scale, ray_mat)
        o.parent = spin
        o.rotation_euler = (r.uniform(-0.35, 0.35), i * TAU / n + r.uniform(-0.1, 0.1), 0)
        L = r.uniform(0.42, 0.66) * scale
        rays.append((o, L, r.uniform(0, TAU)))
    return root, spin, core, rays


def lantern_field(count=4600, seed=5):
    """One mesh of small glowing orbs (a tiled icosphere); per-orb point attributes 'ph', 'dist', 'pal'."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.verts.ensure_lookup_table()
    bv = [tuple(v.co) for v in bm.verts]
    bf = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    r = random.Random(seed)
    verts, faces, ph, dist, pal = [], [], [], [], []
    n = 0
    while n < count:
        x, y = r.uniform(-80, 80), r.uniform(-12, 200)
        if abs(x) < 3.2 and -3.5 < y < 3.5:
            continue
        if y < -4 and abs(x) < 6:
            continue
        if r.random() > 1.4 / (1 + abs(x) / 30):
            continue
        rad = r.uniform(0.045, 0.085) * (1 + min(2.5, max(0.0, y) / 60))
        z = rad + r.uniform(0.0, 0.25) * (r.random() < 0.3)
        o = len(verts)
        verts += [(x + rad * vx, y + rad * vy, z + rad * vz) for vx, vy, vz in bv]
        faces += [tuple(o + i for i in f) for f in bf]
        q, pl = r.random(), r.random()
        ph += [q] * len(bv)
        dist += [math.hypot(x, y)] * len(bv)
        pal += [pl] * len(bv)
        n += 1
    me = bpy.data.meshes.new("field")
    me.from_pydata(verts, [], faces)
    for k, vals in (("ph", ph), ("dist", dist), ("pal", pal)):
        at = me.attributes.new(k, "FLOAT", "POINT")
        at.data.foreach_set("value", vals)
    o = bpy.data.objects.new("field", me)
    bpy.context.collection.objects.link(o)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def dust(count=170, seed=4):
    """Tiny warm specks hanging in the air around the stage (one mesh, drifted as a whole)."""
    r = random.Random(seed)
    verts, faces = [], []
    for i in range(count):
        c = Vector((r.uniform(-3.5, 4.5), r.uniform(-3.0, 4.0), r.uniform(0.1, 3.2)))
        s_ = r.uniform(0.003, 0.008)
        o = len(verts)
        verts += [tuple(c + Vector(d) * s_) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        faces += [(o + a, o + b, o + c_) for a, b, c_ in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5),
                                                         (3, 1, 5), (0, 3, 5))]
    me = bpy.data.meshes.new("dust")
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("dust", me)
    bpy.context.collection.objects.link(o)
    me.materials.append(M.emissive("dust", WARM, 0.9))
    return o


def field_material():
    """Emission = palette(pal) x gain x wave(dist) x (base + twinkle(ph, time)) x dim."""
    m = M.new("field")
    g = M.Graph(m)
    g.n.remove(g.n["Principled BSDF"])
    attr = {k: g.n.new("ShaderNodeAttribute") for k in ("ph", "dist", "pal")}
    for k, a in attr.items():
        a.attribute_name = k
    vals = {}
    for k in ("gain", "rev", "wave", "twinkle", "time", "dim"):
        v = g.n.new("ShaderNodeValue")
        v.name = k
        vals[k] = v.outputs[0]
    pal = attr["pal"].outputs["Fac"]
    ramp = g.n.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*M.lin(CORAL), 1)
    els[1].position, els[1].color = 0.45, (*M.lin(CORAL), 1)
    for pos, col in ((0.46, GOLD), (0.7, GOLD), (0.71, BLUE), (0.88, BLUE), (0.89, WARM)):
        e = els.new(pos)
        e.color = (*M.lin(col), 1)
    ramp.color_ramp.interpolation = "CONSTANT"
    g.link(pal, ramp.inputs[0])
    dist = attr["dist"].outputs["Fac"]
    ph = attr["ph"].outputs["Fac"]
    # wave: 1 where dist < wave front, soft edge 6 m; base 0.18 everywhere before it arrives
    front = g.math("SUBTRACT", vals["wave"], dist)
    front = g.math("MINIMUM", 1.0, g.math("MAXIMUM", 0.0, g.math("DIVIDE", front, 6.0)))
    far = g.math("MAXIMUM", 0.05, g.math("SUBTRACT", 1.2, g.math("DIVIDE", dist, 190.0)))
    wave = g.math("MULTIPLY", far, g.math("ADD", g.math("MULTIPLY", vals["gain"], 0.18), g.math("MULTIPLY", vals["rev"], front)))
    # twinkle: sharp sine peaks per orb
    s = g.math("SINE", g.math("ADD", g.math("MULTIPLY", vals["time"], g.math("ADD", 0.6, ph)), g.math("MULTIPLY", ph, 60.0)))
    tw = g.math("MULTIPLY", g.math("POWER", g.math("MAXIMUM", s, 0.0), 24.0), g.math("MULTIPLY", vals["twinkle"], 9.0))
    breath = g.math("ADD", 0.75, g.math("MULTIPLY", 0.25, g.math("SINE", g.math("ADD", g.math("MULTIPLY", vals["time"], 1.3),
                                                                                       g.math("MULTIPLY", ph, 40.0)))))
    strength = g.math("MULTIPLY", g.math("MULTIPLY", vals["dim"], wave),
                      g.math("ADD", g.math("MULTIPLY", breath, 14.0), tw))
    em = g.n.new("ShaderNodeEmission")
    g.link(ramp.outputs[0], em.inputs["Color"])
    g.link(strength, em.inputs["Strength"])
    g.link(em.outputs[0], g.n["Material Output"].inputs["Surface"])
    return m, {k: g.n[k].outputs[0] for k in vals}


def bug_curve(mat):
    """NURBS tube: basis = a red knot near the spark, shape key 'line' = a straight line under it."""
    c = bpy.data.curves.new("bug", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", 0.011, 4, 16
    n = 40
    sp = c.splines.new("NURBS")
    sp.points.add(n - 1)
    r = random.Random(9)
    ctr = Vector((0.85, -0.25, 1.05))
    v = Vector((0, 0, 0))
    pts = []
    for i in range(n):
        v = Vector((math.sin(i * 1.7 + r.uniform(-0.6, 0.6)), math.cos(i * 1.3) * 0.6, math.sin(i * 2.3 + 1)))
        v = v * (0.36 + 0.1 * r.random())
        pts.append(ctr + v)
    for p_, q in zip(sp.points, pts):
        p_.co = (*q, 1)
    sp.order_u, sp.use_endpoint_u = 4, True
    o = bpy.data.objects.new("bug", c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    o.shape_key_add(name="Basis")
    kb = o.shape_key_add(name="line", from_mix=False)
    for i, d in enumerate(kb.data):
        d.co = (-1.35 + 3.6 * i / (n - 1), -0.3, 0.42)
    return o


def build(scene, a):
    p0 = stage.PRESETS["neon"]
    stage.world(scene, (0.004, 0.006, 0.016), (0.012, 0.012, 0.03), 0.6, 0.009, (0.8, 0.82, 1.0))
    rig = stage.rig("neon", M.lin(BLUE), M.lin(CORAL), floor_z=0.0, target=(0.4, 0, 0.8), rims=0.7)
    rig["key"].data.energy *= 0.55
    rig["shaft"].data.energy *= 0.8
    r_rig = {k: (o.data, o.data.energy) for k, o in rig.items()}
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 40, 0))
    bpy.context.object.data.materials.append(M.glossy_floor(color=(0.010, 0.012, 0.018), rough=0.14))
    r = {"rig": r_rig}
    r["core_m"] = M.emissive("core", HOT, 20)
    r["ray_m"] = M.principled("ray", CORAL, rough=0.3, coat=0.7, sss=0.1, emit=HOT, strength=2)
    r["spark"], r["spin"], r["core"], r["rays"] = spark(SP, core_mat=r["core_m"], ray_mat=r["ray_m"])
    r["spark_light"] = stage.light("sparklight", "POINT", 40, M.lin(HOT), (0, 0, 0), size=0.12, volume=0.25)
    r["spark_light"].parent = r["spark"]

    r["q_m"] = M.emissive("q", BLUE, 14)
    r["q"] = P.sphere("q", 0.06, r["q_m"], (0, 0, -5), seg=24)
    r["qmark"] = P.text("qmark", "?", 0.5, r["q_m"], (0, 0, 0), rot=(math.pi / 2, 0, 0), parent=r["q"], extrude=0.025,
                        font="/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf")
    r["rip_m"] = [M.emissive(f"rip{i}", c, 0) for i, c in enumerate((BLUE, GOLD, WARM, HOT))]
    r["rips"] = []
    for i, m in enumerate(r["rip_m"]):
        flat = i >= 2
        loc = (KID.x, KID.y, 0.01) if i == 2 else ((SP.x, SP.y, 0.01) if i == 3 else tuple(SP))
        rot = (0, 0, 0) if flat else (math.pi / 2, 0, 0)
        r["rips"].append(P.torus(f"rip{i}", 1.0, 0.006, m, loc, rot))

    r["shard_m"] = M.principled("shard", GOLD, rough=0.25, metal=0.6, coat=0.6, emit=GOLD, strength=2.5)
    r["shards"] = [P.rounded_box(f"shard{i}", (0.42, 0.028, 0.028), 0.012, r["shard_m"], tuple(s[0]), subsurf=1)
                   for i, s in enumerate(SHARDS)]

    r["bug_m"] = M.principled("bug", RED, rough=0.4, emit=RED, strength=6)
    g = M.Graph(r["bug_m"])
    mixv = g.n.new("ShaderNodeValue")
    mixv.name = "gold"
    col = g.mix_rgb(mixv.outputs[0], M.lin(RED), M.lin(GOLD))
    g.link(col, g.n["Principled BSDF"].inputs["Emission Color"])
    g.link(col, g.n["Principled BSDF"].inputs["Base Color"])
    r["bug_gold"] = mixv.outputs[0]
    r["bug"] = bug_curve(r["bug_m"])

    r["person_m"] = M.emissive("person", BLUE, 8)
    r["person"] = P.empty("person", tuple(PERSON))
    P.sphere("person_core", 0.13, r["person_m"], (0, 0, 0), parent=r["person"], seg=48)
    pl = stage.light("personlight", "POINT", 30, M.lin(BLUE), (0, 0, 0), size=0.12, volume=0.2)
    pl.parent = r["person"]
    r["person_light"] = pl
    r["thread_m"] = M.emissive("thread", WARM, 8)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=1.0, vertices=12, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
    th = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    th.data.transform(Matrix.Translation((0.5, 0, 0)))
    P.finish(th, r["thread_m"], "thread", None)
    th.location = (SP.x + 0.14, SP.y + 0.06, SP.z)
    r["thread"] = th
    r["thread_len"] = PERSON.x - SP.x - 0.13 - 0.14

    r["clayL"] = M.clay("clayL", M.lin("#E58A62"), M.lin("#B85A3C"), coat=0.5, sss=0.08)
    r["clayR"] = M.clay("clayR", M.lin("#7DB6F0"), M.lin("#3F6FA8"), coat=0.5, sss=0.08)
    r["key_m"] = M.principled("keystone", GOLD, rough=0.25, coat=0.8, emit=GOLD, strength=0)
    r["blocks"] = []
    for i, (loc, rot, side, d) in enumerate(ARCH):
        m = {"L": r["clayL"], "R": r["clayR"], "key": r["key_m"]}[side]
        r["blocks"].append(P.rounded_box(f"blk{i}", (0.2, 0.2, 0.15), 0.035, m, (loc[0], loc[1], -1), rot=rot, subsurf=1))

    r["kid_m"] = M.emissive("kid", WARM, 1)
    r["kidray_m"] = M.emissive("kidray", WARM, 6)
    r["kid"], r["kid_spin"], _, r["kid_rays"] = spark(KID, scale=0.32, n=8, seed=3, name="kid", core_mat=r["kid_m"],
                                                     ray_mat=r["kidray_m"])
    r["kid_light"] = stage.light("kidlight", "POINT", 0, M.lin(WARM), (0, 0, 0), size=0.05)
    r["kid_light"].parent = r["kid"]
    r["msg_m"] = M.emissive("msg", HOT, 0)
    r["msg"] = P.sphere("msg", 0.035, r["msg_m"], (0, 0, -5), seg=16)

    r["lant_m"], r["lant_o"] = {}, {}
    for name, col, (x, y) in LANTERNS:
        m = M.emissive("l_" + name, col, 0)
        r["lant_m"][name] = m
        r["lant_o"][name] = P.sphere("l_" + name, 0.05, m, (x, y, 0.05), seg=24)

    r["dust"] = dust()
    print("build: objects done", file=sys.stderr, flush=True)
    fm, r["fv"] = field_material()
    fo = lantern_field()
    print("build: field done", file=sys.stderr, flush=True)
    fo.data.materials.append(fm)

    r["focus"] = P.empty("focus", tuple(SP))
    r["aim"] = P.empty("aim", tuple(SP))
    r["cam"] = K.camera((0, -5, 1.1), r["aim"], lens=85, fstop=0.8, focus=r["focus"])
    r["cam"].data.clip_end = 400
    scene.eevee.volumetric_end = 70
    r["look"] = dict(bloom=0.6, glow=0.32, vignette=0.3, dispersion=0.004)
    return r


def apply(r, p, key):
    key(r["spark"], "location", p["spark_loc"])
    key(r["spin"], "rotation_euler", (0, p["spin"], 0))
    for o, L, ph in r["rays"]:
        key(o, "scale", (1, 1, L * p["ray_len"] * (1 + 0.04 * math.sin(TAU * 0.6 * p["t"] + ph))))
    key.socket(M.strength_socket(r["ray_m"]), p["ray_emit"])
    key.socket(M.strength_socket(r["core_m"]), p["core_emit"])
    key(r["spark_light"].data, "energy", p["spark_light"])

    key(r["q"], "location", p["q_loc"])
    key(r["q"], "scale", (p["q_scale"] * max(0.0001, min(1.0, p["q_emit"] / 3)),) * 3)
    qm = max(0.0001, 1 - p["q_collapse"]) * 1 / 0.06 * 0.06
    key(r["qmark"], "scale", (qm, qm, qm))
    key(r["qmark"], "rotation_euler", (math.pi / 2, 0, p["q_turn"]))
    key.socket(M.strength_socket(r["q_m"]), p["q_emit"])
    for o, m, (size, e) in zip(r["rips"], r["rip_m"], (p["rip1"], p["rip2"], p["rip3"], p["rip4"])):
        size = size if e > 0.05 else 0.0001
        key(o, "scale", (size, size, size))
        key.socket(M.strength_socket(m), e)

    for o, (loc, rot, sc) in zip(r["shards"], p["shards"]):
        key(o, "location", loc)
        key(o, "rotation_euler", rot)
        key(o, "scale", (sc, sc, sc))
    key.socket(M.strength_socket(r["shard_m"]), p["shard_emit"])

    sk = r["bug"].data.shape_keys.key_blocks["line"]
    key(sk, "value", p["bug_straight"])
    key.socket(r["bug_gold"], p["bug_gold"])
    key.socket(M.strength_socket(r["bug_m"]), max(0.0, p["bug_emit"]))
    key(r["bug"], "location", (0, 0, -0.4 * p["bug_drop"] + p["bug_wiggle"]))
    key(r["bug"].data, "bevel_depth", 0.011 * p["bug_in"] * (1 - 0.4 * p["bug_drop"]))

    key(r["person"], "location", p["person_loc"])
    key(r["person"], "scale", (p["person_scale"] * max(0.0001, min(1.0, p["person_emit"] / 2)),) * 3)
    key.socket(M.strength_socket(r["person_m"]), p["person_emit"])
    key(r["person_light"].data, "energy", p["person_emit"] * 3)
    key(r["thread"], "scale", (max(0.0001, p["thread"]) * r["thread_len"], 1, 1))
    key.socket(M.strength_socket(r["thread_m"]), p["thread_emit"] * (p["thread"] > 0.001))
    for o, (loc, rot, sc) in zip(r["blocks"], p["blocks"]):
        key(o, "location", loc)
        key(o, "rotation_euler", rot)
        key(o, "scale", (sc, sc, sc))
    key.socket(M.strength_socket(r["key_m"]), p["key_emit"])

    key(r["msg"], "location", p["msg_loc"])
    key(r["msg"], "scale", (max(0.0001, min(1.0, p["msg_emit"] / 3)),) * 3)
    key.socket(M.strength_socket(r["msg_m"]), p["msg_emit"])
    key(r["kid"], "location", p["kid_loc"])
    key(r["kid"], "scale", (max(0.0001, min(1.0, p["kid_emit"] / 0.3)),) * 3)
    key(r["kid_spin"], "rotation_euler", (0, p["kid_spin"], 0))
    for o, L, ph in r["kid_rays"]:
        key(o, "scale", (1, 1, L * p["kid_rays"]))
    key.socket(M.strength_socket(r["kid_m"]), p["kid_emit"])
    key.socket(M.strength_socket(r["kidray_m"]), 0.3 * p["kid_emit"])
    key(r["kid_light"].data, "energy", 1.2 * p["kid_emit"])

    t = p["t"]
    lv = {"q": ss(C["question"] + 3.8, C["question"] + 4.6, t) * 9, "proof": p["proof_lantern"] * 10,
          "pair": p["pair_lantern"] * 9, "pair2": p["pair_lantern"] * 9, "kid": p["kid_lantern"] * 9}
    for name, m in r["lant_m"].items():
        key.socket(M.strength_socket(m), lv[name] * (1 + 0.6 * bump(t, C["happened"], 0.3, 2.0)))
        key(r["lant_o"][name], "scale", (max(0.0001, min(1.0, lv[name] / 2)),) * 3)

    fv = r["fv"]
    key.socket(fv["gain"], p["field_gain"])
    key.socket(fv["rev"], 0.85 * ss(C["happened"] - 0.6, C["happened"] + 0.4, t))
    key.socket(fv["wave"], p["field_wave"])
    key.socket(fv["twinkle"], p["field_twinkle"])
    key.socket(fv["time"], p["field_time"])
    key.socket(fv["dim"], p["field_dim"])

    for k, (d, e0) in r["rig"].items():
        key(d, "energy", e0 * (p["shaft"] if k == "shaft" else p["rig"]))
    key(r["dust"], "location", (0.02 * math.sin(0.2 * t), 0.0, 0.035 * t))
    key(r["cam"], "location", p["cam"])
    key(r["aim"], "location", p["aim"])
    key(r["focus"], "location", p["focus"])
    key(r["cam"].data, "lens", p["lens"])
    key(r["cam"].data.dof, "aperture_fstop", p["fstop"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix")
    ap.add_argument("--stills", default="")
    ap.add_argument("--frames", default="")
    ap.add_argument("--size", type=int, default=1350, help="open-gate height; width = size * 1920 / 1350")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--raytrace", action="store_true")
    ap.add_argument("--shutter", type=float, default=0.35)
    ap.add_argument("--depth", default="16")
    ap.add_argument("--fast", action="store_true", help="volume tile 8 / 32 samples, 1 shadow ray")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    import time
    t0 = time.time()

    def lap(msg):
        print(f"LAP {time.time() - t0:6.1f}s {msg}", file=sys.stderr, flush=True)
    scene = P.reset()
    h = a.size
    w = int(round(h * 1920 / 1350 / 2)) * 2
    K.render_settings(scene, (w, h), a.samples, fps=FPS, shutter=a.shutter, raytrace=a.raytrace, depth=a.depth)
    if a.fast:
        e = scene.eevee
        e.volumetric_tile_size, e.volumetric_samples = "8", 32
        e.shadow_ray_count, e.shadow_step_count = 1, 4
    ctx = build(scene, a)
    lap("build")
    n = int(round(DUR * FPS))
    if a.stills:
        frames = sorted({int(x) for x in a.stills.split(",")})
    else:
        f0, f1 = (int(x) for x in a.frames.split("-")) if a.frames else (1, n)
        frames = list(range(f0, f1 + 1))
    want = sorted({g for f in frames for g in (f - 1, f, f + 1) if g >= 1})
    key = Keyer()
    for f in want:
        key.f = f
        apply(ctx, pose((f - 1) / FPS), key)
    linearize()
    lap(f"keys {len(want)} frames")
    K.look(scene, (w, h), **ctx["look"])
    scene.render.use_lock_interface = True
    if a.stills:
        for f in frames:
            scene.frame_set(f)
            scene.render.filepath = f"{a.prefix}{f:04d}.png"
            bpy.ops.render.render(write_still=True)
            lap(f"frame {f}")
    else:
        scene.frame_start, scene.frame_end = frames[0], frames[-1]
        scene.render.filepath = a.prefix
        bpy.ops.render.render(animation=True)


main()
