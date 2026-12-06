"""Material library of the T1415 look: coated ceramic, toy clay, glass with a dot matrix, emitters, glossy floor, water, holo code."""
import bpy


def lin(hex_or_rgb):
    """'#E0844F' (sRGB) or an (r, g, b) tuple already linear -> linear (r, g, b)."""
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
    return tuple(hex_or_rgb)


class Graph:
    """Small node-tree builder: node(kind, **inputs), math(op, a, b), link(out, inp)."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.n, self.ln = self.nt.nodes, self.nt.links

    def node(self, kind, **inputs):
        x = self.n.new(kind)
        for k, v in inputs.items():
            x.inputs[k].default_value = v
        return x

    def link(self, out, inp):
        self.ln.new(out, inp)

    def math(self, op, a, b=None, clamp=False):
        x = self.n.new("ShaderNodeMath")
        x.operation, x.use_clamp = op, clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                self.ln.new(v, x.inputs[i])
        return x.outputs[0]

    def mix_rgb(self, fac, a, b):
        """Mix node: inputs 6/7 are A/B colour, output 2 is the colour result (Blender 5 indices)."""
        m = self.n.new("ShaderNodeMix")
        m.data_type = "RGBA"
        for sock, v in ((m.inputs["Factor"], fac), (m.inputs[6], a), (m.inputs[7], b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, tuple):
                sock.default_value = (*v, 1)
            else:
                self.ln.new(v, sock)
        return m.outputs[2]


def new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def principled(name, color, rough=0.4, metal=0.0, coat=0.0, sss=0.0, emit=None, strength=0.0, alpha=1.0, trans=0.0):
    m = new(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.03
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.25, 0.18, 0.12)
        b.inputs["Subsurface Scale"].default_value = 0.05
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = strength
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


def emissive(name, color, strength):
    """Pure emission; 14-40 strength sits far above the glare threshold so bloom makes the glow."""
    m = new(name)
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*lin(color), 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def strength_socket(mat):
    """The Emission strength input of an emissive() or principled(emit=...) material, for keying."""
    n = mat.node_tree.nodes
    return n["Emission"].inputs["Strength"] if "Emission" in n else n["Principled BSDF"].inputs["Emission Strength"]


def ceramic(name="ceramic", color=(0.88, 0.86, 0.82)):
    """The T1415 shell: coat 0.8 for crisp highlights over a soft base, SSS 0.12 to warm the edges."""
    return principled(name, color, rough=0.32, coat=0.8, sss=0.12)


def matte(name="matte", color=(0.11, 0.115, 0.13)):
    return principled(name, color, rough=0.55)


def metal(name="metal", color=(0.55, 0.56, 0.6), rough=0.22):
    return principled(name, color, rough=rough, metal=1.0)


def clay(name, lit, shade, rough=0.5, coat=0.25, scale=7.0, bump=0.12, sss=0.0):
    """Toy clay: noise mottles between the lit and shade colour (hand-painted feel) and a soft bump breaks the CG flatness."""
    m = principled(name, lit, rough=rough, coat=coat, sss=sss)
    g = Graph(m)
    b = g.n["Principled BSDF"]
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    noise = g.node("ShaderNodeTexNoise", Scale=scale, Detail=3.0, Roughness=0.55)
    g.link(co, noise.inputs["Vector"])
    ramp = g.node("ShaderNodeMapRange", **{"From Min": 0.35, "From Max": 0.7})
    g.link(noise.outputs["Fac"], ramp.inputs["Value"])
    g.link(g.mix_rgb(g.math("MULTIPLY", ramp.outputs[0], 0.55), lin(lit), lin(shade)), b.inputs["Base Color"])
    fine = g.node("ShaderNodeTexNoise", Scale=scale * 9, Detail=2.0)
    g.link(co, fine.inputs["Vector"])
    bp = g.node("ShaderNodeBump", Strength=bump, Distance=0.02)
    g.link(fine.outputs["Fac"], bp.inputs["Height"])
    g.link(bp.outputs[0], b.inputs["Normal"])
    g.link(g.math("ADD", g.math("MULTIPLY", fine.outputs["Fac"], 0.2), rough - 0.1), b.inputs["Roughness"])
    return m


def glass_matrix(name="visor", tint=(0.004, 0.005, 0.009), dots=(1.0, 0.36, 0.17), freq=180.0, glow=0.12):
    """Black coated glass with a faint emissive dot matrix (sin x * sin z > 0.6) in object space."""
    m = principled(name, tint, rough=0.04, coat=1.0)
    g = Graph(m)
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(g.node("ShaderNodeTexCoord").outputs["Object"], sep.inputs[0])
    sx = g.math("SINE", g.math("MULTIPLY", sep.outputs[0], freq))
    sz = g.math("SINE", g.math("MULTIPLY", sep.outputs[2], freq))
    b = g.n["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*lin(dots), 1)
    g.link(g.math("MULTIPLY", g.math("GREATER_THAN", g.math("MULTIPLY", sx, sz), 0.6), glow), b.inputs["Emission Strength"])
    return m


def glossy_floor(name="floor", color=(0.012, 0.014, 0.02), rough=0.16):
    """Near-black coated floor: it mirrors every emitter and doubles the light in frame."""
    return principled(name, color, rough=rough, coat=0.4)


def water(name="water", deep="#0E3A4A", shallow="#1F7A78", rough=0.06, scale=1.6, bump=0.35):
    """Glossy dark water: large noise picks deep/shallow, a stretched wave noise bumps the normal for broken reflections."""
    m = principled(name, deep, rough=rough, coat=0.6)
    g = Graph(m)
    b = g.n["Principled BSDF"]
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    mp = g.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 3.0, 1.0)
    g.link(co, mp.inputs["Vector"])
    wave = g.node("ShaderNodeTexNoise", Scale=scale * 4, Detail=4.0, Roughness=0.6)
    g.link(mp.outputs[0], wave.inputs["Vector"])
    col = g.node("ShaderNodeTexNoise", Scale=scale * 0.3, Detail=1.0)
    g.link(co, col.inputs["Vector"])
    g.link(g.mix_rgb(col.outputs["Fac"], lin(deep), lin(shallow)), b.inputs["Base Color"])
    bp = g.node("ShaderNodeBump", Strength=bump, Distance=0.05)
    g.link(wave.outputs["Fac"], bp.inputs["Height"])
    g.link(bp.outputs[0], b.inputs["Normal"])
    m["wave"] = wave.name
    return m


def holo_code(name="holo", keyword=(1.0, 0.36, 0.17), code=(0.2, 0.72, 1.0), rows=16, period=24):
    """Procedural code listing (keyword + code bars, frame, scanlines, fades); key Value nodes 'scroll' (rows) and 'alpha'."""
    m = new(name)
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    g = Graph(m)
    g.n.remove(g.n["Principled BSDF"])
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(g.node("ShaderNodeTexCoord").outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    scroll = g.n.new("ShaderNodeValue")
    scroll.name = "scroll"
    alpha = g.n.new("ShaderNodeValue")
    alpha.name = "alpha"
    alpha.outputs[0].default_value = 1.0
    y = g.math("ADD", g.math("MULTIPLY", v, float(rows)), scroll.outputs[0])
    row = g.math("FLOORED_MODULO", g.math("FLOOR", y), float(period))
    fy = g.math("FRACT", y)

    def rnd(seed):
        w = g.n.new("ShaderNodeTexWhiteNoise")
        w.noise_dimensions = "1D"
        g.link(g.math("ADD", row, seed), w.inputs["W"])
        return w.outputs["Value"]

    length = g.math("ADD", g.math("MULTIPLY", rnd(1.3), 0.6), 0.12)
    indent = g.math("ADD", g.math("MULTIPLY", g.math("FLOOR", g.math("MULTIPLY", rnd(7.1), 3.0)), 0.07), 0.07)
    split = g.math("ADD", indent, g.math("MULTIPLY", length, g.math("ADD", g.math("MULTIPLY", rnd(3.7), 0.3), 0.12)))
    present = g.math("GREATER_THAN", rnd(5.9), 0.18)
    band = g.math("MULTIPLY", g.math("GREATER_THAN", fy, 0.32), g.math("LESS_THAN", fy, 0.68))
    inline = g.math("MULTIPLY", g.math("GREATER_THAN", u, indent), g.math("LESS_THAN", u, g.math("ADD", indent, length)))
    bar = g.math("MULTIPLY", g.math("MULTIPLY", band, inline), present)
    kw = g.math("LESS_THAN", u, split)
    edge = g.math("MAXIMUM", g.math("MAXIMUM", g.math("LESS_THAN", u, 0.012), g.math("GREATER_THAN", u, 0.988)),
                  g.math("MAXIMUM", g.math("LESS_THAN", v, 0.018), g.math("GREATER_THAN", v, 0.982)))
    scan = g.math("ADD", g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", v, 420.0)), 0.25), 0.75)
    fade = g.math("MINIMUM", g.math("MULTIPLY", v, 6.0, True), g.math("MULTIPLY", g.math("SUBTRACT", 1.0, v), 6.0, True))
    lit = g.math("MAXIMUM", g.math("MULTIPLY", g.math("MULTIPLY", bar, scan), fade), edge)
    opacity = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", lit, 0.95), 0.05), alpha.outputs[0])
    em = g.node("ShaderNodeEmission")
    g.link(g.mix_rgb(g.math("MULTIPLY", kw, g.math("SUBTRACT", 1.0, edge)), lin(code), lin(keyword)), em.inputs["Color"])
    g.link(g.math("ADD", g.math("MULTIPLY", lit, 9.0), 0.6), em.inputs["Strength"])
    mix = g.n.new("ShaderNodeMixShader")
    g.link(opacity, mix.inputs[0])
    g.link(g.n.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    g.link(em.outputs[0], mix.inputs[2])
    g.link(mix.outputs[0], g.n["Material Output"].inputs["Surface"])
    return m
