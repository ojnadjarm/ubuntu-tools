# Shared by the team pictures: materials, solids, the creatures and what stands in their rooms.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *; import bmesh, random, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CAST = json.load(open(a['cast'] + '.json')); BIN = a['cast'] + '.bin'; rnd = random.Random(7); D2 = math.radians; FRONT = -math.pi / 2
turned = stone('turned', (.020, .024, .029), (.030, .035, .042), .46, .62, 3.2, 140, .04, edge=.005, turned=F('turned', 14))
wall = stone('wall', (.022, .026, .032), (.034, .040, .047), .5, .68, 4, 90, .05, edge=.004)
pale = stone('pale', (.10, .115, .13), (.15, .17, .19), .45, .6, 5, 120, .03, edge=.003)
steel = stone('steel', (.045, .052, .060), (.070, .080, .090), .34, .48, 5, 120, .03, edge=.003)
glow = mat('glow', Base_Color=(0, 0, 0, 1), Emission_Color=(.78, .88, 1, 1), Emission_Strength=F('glow', 1.6))[0]
sheet = mat('sheet', Base_Color=(.5, .55, .6, 1), Emission_Color=(.78, .88, 1, 1), Emission_Strength=.55)[0]
core2 = mat('core2', Base_Color=(0, 0, 0, 1), Emission_Color=(0, .56, .68, 1), Emission_Strength=F('core2', 1.3))[0]
nt = core2.node_tree; g_ = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], g_.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; nt.links.new(g_.outputs[2], mr.inputs['Value'])
nt.links.new(mr.outputs[0], nt.nodes['Principled BSDF'].inputs['Emission Strength'])
lens = mat('lens', Base_Color=(.8, .9, 1, 1), Roughness=.05, IOR=1.3, Transmission_Weight=1.0)[0]

def new(name, bm, m, sharp=32):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=D2(sharp))
    o = bpy.data.objects.new(name, me); HERE_IN[-1].objects.link(o); return o
def wedge(name, a0, a1, r0, r1, z0, z1, m, bev=.006, seg=3, r2=None, r3=None):
    """A piece of a ring between two angles; a full turn closes on itself."""
    full = a1 - a0 > 6.28; n = max(3, int((a1 - a0) / D2(1.6))); bm = bmesh.new(); q = n if full else n + 1; at = lambda r, k, z: bm.verts.new((r * math.cos(a0 + (a1 - a0) * k / n), r * math.sin(a0 + (a1 - a0) * k / n), z))
    c = [[at(r, k, z) for k in range(q)] for r, z in ((r0, z0), (r1, z0), (r1 if r2 is None else r2, z1), (r0 if r3 is None else r3, z1))]
    for j in range(4):
        for k in range(n): bm.faces.new((c[j][k], c[j][(k + 1) % q], c[(j + 1) % 4][(k + 1) % q], c[(j + 1) % 4][k]))
    if not full: bm.faces.new([c[j][0] for j in range(4)]); bm.faces.new([c[j][n] for j in range(4)][::-1])
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .9], offset=bev, segments=seg, affect='EDGES', profile=.5)
    return new(name, bm, m)
class Kit:
    """Room things made of a few solids in the room's own frame."""
    def __init__(s, M): s.M = M
    def _(s, bm, m, T, bev=0):
        if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, affect='EDGES')
        bmesh.ops.transform(bm, matrix=s.M @ T, verts=bm.verts); return new('p', bm, m)
    def box(s, x, y, z, w, d, h, m, r=(0, 0, 0), bev=.003):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts); return s._(bm, m, Matrix.Translation((x, y, z + h / 2)) @ Euler(r).to_matrix().to_4x4(), min(bev, .3 * min(w, d, h)))
    def rod(s, a, b, r, m, r2=None, n=24):
        a, b = Vector(a), Vector(b); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=(b - a).length); return s._(bm, m, Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    def ring(s, p, R, r, m, rot=(math.pi / 2, 0, 0), n=48):
        bm = bmesh.new(); v = [[bm.verts.new(((R + r * math.cos(b * math.pi / 5)) * math.cos(a * 2 * math.pi / n), (R + r * math.cos(b * math.pi / 5)) * math.sin(a * 2 * math.pi / n), r * math.sin(b * math.pi / 5))) for b in range(10)] for a in range(n)]
        for a in range(n):
            for b in range(10): bm.faces.new((v[a][b], v[(a + 1) % n][b], v[(a + 1) % n][(b + 1) % 10], v[a][(b + 1) % 10]))
        return s._(bm, m, Matrix.Translation(p) @ Euler(rot).to_matrix().to_4x4())
skin, nt, b = mat('skin', Roughness=.5, IOR=1.45, Coat_Weight=.12, Coat_Roughness=.35)
at_ = nt.nodes.new('ShaderNodeAttribute'); at_.attribute_name = 'col'; hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = F('sat', .86); hs.inputs['Value'].default_value = F('val', .70); nt.links.new(at_.outputs['Color'], hs.inputs['Color']); nt.links.new(hs.outputs[0], b.inputs['Base Color'])
ae = nt.nodes.new('ShaderNodeAttribute'); ae.attribute_name = 'lit'; nt.links.new(at_.outputs['Color'], b.inputs['Emission Color']); ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = F('eyes', .9); nt.links.new(ae.outputs['Fac'], ml.inputs[0]); nt.links.new(ml.outputs[0], b.inputs['Emission Strength'])
FLOATS, INTS = np.fromfile(BIN, np.float32), np.fromfile(BIN, np.uint32)
def being(name, M, k):
    c = CAST[name]; n, m = c['n'], c['m']; X = np.array(M @ Matrix.Scale(k, 4)); v = FLOATS[c['v']:c['v'] + n * 3].reshape(-1, 3); f = INTS[c['f']:c['f'] + m * 3]
    me = bpy.data.meshes.new(name); me.vertices.add(n); me.loops.add(m * 3); me.polygons.add(m); w = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) @ X[:3, :3].T + X[:3, 3]
    me.vertices.foreach_set('co', w.astype(np.float32).ravel()); me.loops.foreach_set('vertex_index', f.astype(np.int32)); me.polygons.foreach_set('loop_start', np.arange(0, m * 3, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(m, bool))
    me.update(calc_edges=True); me.validate(); me.materials.append(skin); o = bpy.data.objects.new(name, me); HERE_IN[-1].objects.link(o)
    col = np.ones((n, 4), np.float32); col[:, :3] = np.clip(FLOATS[c['c']:c['c'] + n * 3].reshape(-1, 3), 0, None) ** 2.2
    at = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', col.ravel()); at = me.attributes.new('lit', 'FLOAT', 'POINT'); at.data.foreach_set('value', FLOATS[c['e']:c['e'] + n]); return o

# ---- what stands in each room -------------------------------------------------
def shelves(k, w=.33, d=.47, rows=4, full=.8, m=wall):
    for i in range(rows + 1): k.box(0, d, i * .26 / rows, w, .07, .008, steel)
    for i in range(rows):
        x = -w / 2 + .012
        while x < w / 2 - .03:
            t = rnd.uniform(.010, .026); h = rnd.uniform(.60, .86) * .26 / rows
            if rnd.random() < full: k.box(x + t / 2, d - .005, i * .26 / rows + .008, t, .05, h, rnd.choice([steel, pale, wall, wall]))
            x += t + .003
def switchboard(k):
    k.box(0, .47, 0, .37, .03, .33, wall)
    for i in range(10):
        for j in range(8): on = rnd.random() < .34; k.rod((-.144 + i * .032, .457, .045 + j * .029), (-.144 + i * .032, .448, .045 + j * .029), .0075, glow if on else dark, n=12)
def blocks(k):
    for x, z, m in [(-.19, 0, steel), (-.12, 0, pale), (-.05, 0, steel), (.10, 0, steel), (.17, 0, pale), (-.19, 1, pale), (-.12, 1, steel), (.17, 1, steel), (-.19, 2, steel), (.17, 2, pale), (-.12, 3, pale), (-.19, 3, steel), (-.05, 3, steel), (.02, 3, pale), (.10, 3, steel), (.17, 3, steel)]:
        k.box(x, .38, z * .068, .066, .066, .064, m, bev=.006); [k.rod((x + a, .38 + b_, z * .068 + .064), (x + a, .38 + b_, z * .068 + .070), .010, m, n=14) for a in (-.016, .016) for b_ in (-.016, .016)]
def tesseract(k):
    c = Vector((.075, .26, .20)); R = Euler((.35, .2, .6)).to_matrix(); V = [Vector(((i & 1) - .5, (i >> 1 & 1) - .5, (i >> 2 & 1) - .5)) for i in range(8)]; P = [c + R @ (v * .148) for v in V]; Q = [c + R @ (v * .070) for v in V]
    for i in range(8):
        k.rod(P[i], Q[i], .0018, glow, n=8)
        for b_ in (1, 2, 4):
            if not i & b_: k.rod(P[i], P[i | b_], .0032, glow, n=8); k.rod(Q[i], Q[i | b_], .0028, glow, n=8)
def figure(k):
    prof = [(.050, .032), (.052, .034), (.050, .033), (.046, .030), (.046, .030), (.052, .032), (.060, .035), (.066, .036), (.068, .034), (.058, .028), (.022, .020), (.022, .022), (.032, .032), (.036, .036), (.034, .035), (.024, .024)]
    k.rod((.15, .30, 0), (.15, .30, .05), .075, steel, n=48)
    for i, (a, b_) in enumerate(prof): o = k.rod((0, 0, 0), (0, 0, .0135), 1, pale, n=40); o.data.transform(k.M.inverted()); o.data.transform(k.M @ Matrix.Translation((.15, .30, .056 + i * .0172)) @ Matrix.Diagonal((a, b_, 1, 1)))
def drafting(k):
    k.box(-.17, .30, .10, .17, .008, .13, sheet, r=(-.45, 0, 0)); k.rod((-.17, .33, 0), (-.17, .33, .15), .007, steel); k.box(.09, .45, 0, .24, .06, .30, wall)
    for i in range(5):
        for j in range(5): k.rod((-.002 + i * .046, .41, .035 + j * .056), (-.002 + i * .046, .45, .035 + j * .056), .019, rnd.choice([pale, steel, dark]), n=20)
def bench(k):
    k.box(0, .46, 0, .33, .08, .10, steel)
    for i, (x, h) in enumerate([(-.145, .10), (-.105, .07), (-.065, .12), (.07, .08), (.11, .11), (.15, .07)]): k.box(x, .488, .27 - h, .012, .008, h, pale); k.box(x, .488, .27 - h - .01, .034 if i % 2 else .022, .010, .022, pale)
    k.rod((.14, .45, .10), (.14, .45, .14), .03, pale); k.box(-.12, .45, .10, .09, .05, .04, pale)
def lensarm(k):
    k.rod((-.17, .26, 0), (-.17, .26, .012), .055, steel, n=40); k.rod((-.17, .26, 0), (-.17, .26, .20), .007, steel); k.rod((-.17, .26, .20), (-.10, .20, .26), .006, steel)
    k.ring((-.145, .155, .215), .072, .009, pale, rot=(math.pi / 2 - .15, 0, .1)); o = k.rod((-.145, .152, .215), (-.145, .158, .216), .068, lens, n=48); o.visible_shadow = False; shelves(k, w=.32, d=.48, full=.55)
def reels(k):
    for x, z, R in ((-.088, .150, .084), (.092, .150, .084)):
        k.ring((x, .42, z), R, .010, pale); k.ring((x, .42, z), .035, .009, pale); k.rod((x, .43, z), (x, .44, z), R * .93, dark, n=60)
        for a in range(5): t = a * 2 * math.pi / 5 + x; k.rod((x + .035 * math.cos(t), .42, z + .035 * math.sin(t)), (x + R * math.cos(t), .42, z + R * math.sin(t)), .007, pale, n=12)
def telescope(k):
    for a in (0, 2.1, 4.2): k.rod((-.13, .20, .17), (-.13 + .07 * math.cos(a), .20 + .07 * math.sin(a), 0), .006, steel)
    k.rod((-.13, .31, .135), (-.13, .10, .225), .022, pale, .030, n=32); k.rod((-.13, .10, .225), (-.13, .07, .238), .036, steel, n=32); k.box(0, .47, 0, .30, .03, .32, wall)
def plain(k): k.box(.07, .46, 0, .18, .07, .17, steel); k.box(-.10, .46, 0, .12, .07, .27, wall); k.rod((.15, .32, 0), (.15, .32, .24), .005, steel); k.rod((.15, .32, .22), (.15, .32, .26), .034, steel, .018)

