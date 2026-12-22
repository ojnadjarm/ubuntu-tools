# The family: matte graphite, dark slabs, one cold window light, cyan glass only for what needs him.
import bpy, math, json, sys
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view as w2c
a = dict(x.split('=') for x in sys.argv[sys.argv.index('--') + 1:])
F = lambda k, d: float(a.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; HERE_IN = [sc.collection]      # new things go into the last collection
FLOOR = -.955

def mat(name, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    for s, v in k.items(): b.inputs[s.replace('_', ' ')].default_value = v
    return m, m.node_tree, b
def noise(nt, scale, detail, vec, rough=.6):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; nt.links.new(vec, n.inputs['Vector']); return n
def ramp(nt, src, p0, c0, p1, c1):
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = p0, p1; e[0].color, e[1].color = (*c0, 1), (*c1, 1); nt.links.new(src, r.inputs[0]); return r.outputs[0]
def stone(name, c0, c1, r0, r1, scale, grain, strength, edge=0, turned=0):
    m, nt, b = mat(name, IOR=1.5); tc = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']; n = noise(nt, scale, 8, tc).outputs[0]
    nt.links.new(ramp(nt, n, .25, c0, .8, c1), b.inputs['Base Color']); nt.links.new(ramp(nt, n, .3, (r0,) * 3, .72, (r1,) * 3), b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = .004; nt.links.new(noise(nt, grain, 3, tc).outputs[0], bp.inputs['Height'])
    if edge: bv = nt.nodes.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = edge; nt.links.new(bv.outputs[0], bp.inputs['Normal'])
    o = bp.outputs[0]
    if turned:
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'Z'; wv.inputs['Scale'].default_value = turned; nt.links.new(tc, wv.inputs['Vector'])
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['True Normal'], sx.inputs[0]); ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'GREATER_THAN'; ml.inputs[1].default_value = .999; nt.links.new(sx.outputs[2], ml.inputs[0])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = F('ts', .15); nt.links.new(ml.outputs[0], k.inputs[0]); b2 = nt.nodes.new('ShaderNodeBump'); b2.inputs['Distance'].default_value = .006
        nt.links.new(k.outputs[0], b2.inputs['Strength']); nt.links.new(wv.outputs[0], b2.inputs['Height']); nt.links.new(o, b2.inputs['Normal']); o = b2.outputs[0]
    nt.links.new(o, b.inputs['Normal']); return m
shell = stone('shell', (.030, .035, .042), (.044, .051, .060), .42, .58, 3.2, 140, .04, edge=F('edge', .010))
room = stone('room', (.018, .022, .028), (.030, .036, .044), .55, .72, .9, 60, .12)
glass, nt, b = mat('glass', Base_Color=(.04, .62, .72, 1), Roughness=F('gr', .42), IOR=1.38, Transmission_Weight=1.0, Emission_Color=(0, .50, .60, 1), Emission_Strength=F('gem', .07))
gnt, gb = nt, b
va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (.02, .72, .78, 1); va.inputs['Density'].default_value = F('abs', 2.6); nt.links.new(va.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
core = mat('core', Base_Color=(0, 0, 0, 1), Emission_Color=(0, .56, .68, 1), Emission_Strength=F('core', 2.8))[0]
lamp = mat('lamp', Base_Color=(0, 0, 0, 1), Emission_Color=(.78, .88, 1, 1), Emission_Strength=1.1)[0]
dark = mat('dark', Base_Color=(.008, .01, .013, 1), Roughness=.6)[0]

def mesh(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.validate(); o = bpy.data.objects.new(name, me); HERE_IN[-1].objects.link(o); me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); return o
def slabs(T=3.4, sx=0, sy=.12, g=.008, TY=None):
    TY = TY or T
    import bmesh
    for i in range(-6, 7):
        for j in range(-2, 12):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
            for v in bm.verts: v.co = Vector((i * T + sx + v.co.x * (T - g), j * TY + sy + v.co.y * (TY - g), FLOOR - .1 + v.co.z * .2))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.006, segments=2, affect='EDGES'); me = bpy.data.meshes.new('slab'); bm.to_mesh(me); bm.free(); me.materials.append(room); sc.collection.objects.link(bpy.data.objects.new('slab', me))
def area(name, loc, at, size, e, col=(.75, .87, 1), sy=None, spread=180, only=None, hide=False):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = e; l.color = col; l.size = size; l.spread = math.radians(spread)
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); HERE_IN[-1].objects.link(o)
    if only:
        c = bpy.data.collections.new(name); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    if hide: o.visible_camera = o.visible_transmission = o.visible_glossy = False
    return o
def camera(aim, el, D, px, cx, cy, PW, PH):
    """px page pixels for one scene unit, with `aim` at page point (cx, cy) of a PW x PH page; returns scene point -> page point."""
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; bg.inputs[0].default_value = (.010, .014, .020, 1)
    m = t.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = -.35; m.inputs[2].default_value = .35; t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], m.inputs[0]); t.links.new(m.outputs[0], bg.inputs[1])
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; el = math.radians(el); aim = Vector(aim)
    co.location = aim + Vector((0, -D * math.cos(el), D * math.sin(el))); co.rotation_euler = (aim - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36 * D * px / PW; cam.shift_x = .5 - cx / PW; cam.shift_y = (cy - PH / 2) / PW
    sc.render.resolution_x, sc.render.resolution_y = round(PW), round(PH); bpy.context.view_layer.update()
    return lambda p: (lambda v: [round(v.x * PW, 1), round((1 - v.y) * PH, 1)])(w2c(sc, co, Vector(p)))
def render(out, samples, k, box=None, PW=0, PH=0):
    """One still at k picture pixels per page pixel, only the page rectangle `box` when given."""
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = samples; c.use_denoising = True; c.denoising_input_passes = 'RGB_ALBEDO'; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.transmission_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    r = sc.render; r.resolution_x, r.resolution_y = round(PW * k), round(PH * k); r.filepath = out; r.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    r.use_border = r.use_crop_to_border = bool(box)
    if box: x0, y0, x1, y1 = box; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / PW, x1 / PW, 1 - y1 / PH, 1 - y0 / PH
    bpy.ops.render.render(write_still=True)
