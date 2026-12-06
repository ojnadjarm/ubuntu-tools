"""The set: lighting rig presets (warm key + complementary rims + one volumetric shaft), world, floor, bokeh halo, depth field."""
import math
import random

import bpy

from . import materials as M
from . import prims as P

CORAL, CYAN, NAVY = (1.0, 0.36, 0.17), (0.2, 0.72, 1.0), (0.006, 0.009, 0.022)

# Each preset: world (zenith, horizon, strength, fog, fog colour), key/fill/rim colours and powers, shaft power, floor kind.
PRESETS = {
    "neon": dict(zenith=NAVY, horizon=NAVY, world=0.5, fog=0.012, fog_color=(0.75, 0.85, 1.0),
                 key=((1.0, 0.88, 0.78), 260), fill=((0.65, 0.78, 1.0), 70), shaft=((0.75, 0.86, 1.0), 2600), floor="gloss"),
    "dusk": dict(zenith=(0.012, 0.03, 0.06), horizon=(0.32, 0.12, 0.06), world=0.7, fog=0.008, fog_color=(1.0, 0.8, 0.62),
                 key=((1.0, 0.72, 0.45), 340), fill=((0.45, 0.62, 1.0), 60), shaft=((1.0, 0.78, 0.55), 2200), floor="water"),
    "studio": dict(zenith=(0.5, 0.46, 0.4), horizon=(0.62, 0.55, 0.46), world=0.35, fog=0.003, fog_color=(1.0, 0.95, 0.9),
                   key=((1.0, 0.92, 0.84), 300), fill=((0.8, 0.88, 1.0), 120), shaft=((1.0, 0.95, 0.9), 900), floor="cyclo"),
}


def world(scene, zenith, horizon, strength, fog=0.0, fog_color=(1, 1, 1)):
    """Vertical gradient sky (view direction z) plus an optional uniform volume fog."""
    w = bpy.data.worlds.new("world")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.05, 0.55
    nt.links.new(sep.outputs[2], mr.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (*horizon, 1), (*zenith, 1)
    nt.links.new(mr.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    if fog:
        v = nt.nodes.new("ShaderNodeVolumePrincipled")
        v.inputs["Density"].default_value = fog
        v.inputs["Anisotropy"].default_value = 0.55
        v.inputs["Color"].default_value = (*fog_color, 1)
        nt.links.new(v.outputs[0], nt.nodes["World Output"].inputs["Volume"])
    return w


def light(name, kind, energy, color, loc, rot=(0, 0, 0), size=1.0, spot=None, volume=0.0, specular=1.0):
    """volume defaults to 0: only the shaft should light the fog, or the frame washes out (T1415 look-dev)."""
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color, d.use_shadow, d.volume_factor, d.specular_factor = energy, color, True, volume, specular
    if kind == "AREA":
        d.shape, d.size, d.size_y = "RECTANGLE", size, size
    elif kind in ("POINT", "SPOT"):
        d.shadow_soft_size = size
    if kind == "SPOT" and spot:
        d.spot_size, d.spot_blend = spot
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    return o


def aim(obj, target):
    c = obj.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    return c


def rig(preset="neon", rim_a=CYAN, rim_b=CORAL, scale=1.0, target=(0, 0, 0), floor_z=-1.45, rims=1.0):
    """Key (warm, front left high), fill (cool, front right low), rim A (back left), rim B (back right), shaft (top back)."""
    p = PRESETS[preset]
    s, tz = scale, target[2]

    def at(x, y, z):
        return (target[0] + x * s, target[1] + y * s, tz + z * s)

    tgt = P.empty("rig_target", target)
    out = {}
    for name, col, power, loc, size in (
            ("key", *p["key"], (-2.6, -3.4, 3.2), 2.2), ("fill", *p["fill"], (3.2, -2.6, 0.2), 3.0),
            ("rimA", rim_a, 420 * rims, (-2.6, 2.4, 1.8), 1.0), ("rimB", rim_b, 380 * rims, (2.7, 2.2, 1.4), 1.0)):
        o = out[name] = light(name, "AREA", power * s * s, col, at(*loc), size=size * s)
        aim(o, tgt)
    sh = out["shaft"] = light("shaft", "SPOT", p["shaft"][1] * s * s, p["shaft"][0], at(0.6, 3.5, 7.5), size=0.25 * s,
                              spot=(math.radians(28), 0.5), volume=3.5)
    aim(sh, P.empty("shaft_t", (target[0], target[1], floor_z)))
    return out


def eyelight(color, parent, loc, energy=6.0):
    """Small point light in front of a face: lights it without a glint (specular 0)."""
    o = light("eyelight", "POINT", energy, color, loc, size=0.2, specular=0.0)
    o.parent = parent
    return o


def floor(kind="gloss", z=-1.45, color=None):
    """gloss: near-black mirror; water: dark glossy waves; cyclo: a curved backdrop that hides the horizon."""
    if kind == "cyclo":
        mat = M.principled("cyclo", color or (0.62, 0.56, 0.48), rough=0.42, coat=0.1)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z))
        o = bpy.context.object
        o.scale = (60, 60, 1)
        bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.subdivide(number_cuts=40)
        bpy.ops.object.mode_set(mode="OBJECT")
        for v in o.data.vertices:
            if v.co.y > 6:
                d = v.co.y - 6
                v.co.z += d * d * 0.18 if d < 10 else 18 + (d - 10) * 3.6
        P.finish(o, mat, "floor", None)
        return o
    mat = M.water() if kind == "water" else M.glossy_floor(color=color or (0.012, 0.014, 0.02))
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, z))
    o = bpy.context.object
    o.data.materials.append(mat)
    o.name = "floor"
    return o


def halo(colors=(CORAL, CYAN), y=9.0, z=0.9, radii=(3.0, 4.0), strengths=(4, 3)):
    """Thin emissive rings far behind the subject: out of focus they read as a bokeh halo."""
    return [P.torus(f"halo{i}", r, 0.035 - 0.01 * i, M.emissive(f"halo{i}", c, st), (0.5 * i, y + 2 * i, z + 0.2 * i),
                    (math.pi / 2, 0, 0)) for i, (c, r, st) in enumerate(zip(colors, radii, strengths))]


def field(make, count=70, seed=11, box=((-5.5, 5.5), (-3.0, 7.0), (-1.2, 3.8)), keep_out=((-1.6, 1.6), (-1.2, 1.5)),
          lane=1.0):
    """Scatter `make(i, rnd, loc)` objects in depth, off the subject and out of the camera lane.

    Returns [(obj, base_z, amp, phase)] for a loop-safe drift (see loop.drift)."""
    rnd = random.Random(seed)
    out = []
    while len(out) < count:
        x, y, z = (rnd.uniform(*r) for r in box)
        if keep_out[0][0] < x < keep_out[0][1] and keep_out[1][0] < y < keep_out[1][1]:
            continue
        if y < -1.5 and abs(x) < lane:
            continue
        o = make(len(out), rnd, (x, y, z))
        out.append((o, z, rnd.uniform(0.08, 0.3), rnd.uniform(0, math.tau)))
    return out


TOKENS = ["{ }", "</>", "=>", "( )", "[ ]", ";", "λ", "#", "&&", "fn", "if", "0", "1", "//", "::", "*", "%", "~/"]


def code_glyphs(colors=(CORAL, CYAN, (0.85, 0.9, 1.0)), strengths=(3.5, 3.0, 1.6), weights=(5, 4, 2), **kw):
    """The T1415 field: emissive code tokens."""
    mats = [M.emissive(f"glyph{i}", c, s) for i, (c, s) in enumerate(zip(colors, strengths))]
    return field(lambda i, rnd, loc: P.text(f"glyph{i}", rnd.choice(TOKENS), rnd.uniform(0.1, 0.24),
                                            rnd.choices(mats, weights)[0], loc,
                                            rot=(math.pi / 2, 0, rnd.uniform(-0.25, 0.25))), **kw)
