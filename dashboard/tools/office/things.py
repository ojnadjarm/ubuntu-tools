"""things.py -- cast=<cast.mjs output> out=<static/new/office3d> state=<state/office>: the thing of every room as one mesh file for the live Office, and which room has which.

Run by hand after a change to parts.py or projects.py: node cast.mjs <spec> <cast>, then this in the Blender of bake.py. things.bin: 16 bytes a corner (place f32 x3, normal i8 x3, material u8),
then u16 corners of the triangles; things.json: {things: {name: [first corner, corners, first index, indices]}, sized, spare: names}; rooms.json, untracked: {room: {id: [name, small]}, own: ids with a thing of their own size, seat: {id: [x, y]}, aside: ids that sit at the side}."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from projects import *
MATS = {'steel': 3, 'pale': 4, 'wall': 2, 'dark': 5, 'glow': 8, 'sheet': 9}
SPARE = [plain, drawers, dials, boardroom, telescope, shelves, reels, lensarm, bench, checks, crane, tree]
SMALL = small(plain).__code__; plain_of = lambda f: (f.__closure__[0].cell_contents, True) if f.__code__ is SMALL else (f, False)
real = Kit._
def light(s, bm, m, T, bev=0):                                        # one chamfer instead of a round edge
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=1, affect='EDGES')
    return real(s, bm, m, T)
Kit._ = light; rod, ring = Kit.rod, Kit.ring
Kit.rod = lambda s, a, b, r, m, r2=None, n=24: rod(s, a, b, r, m, r2, max(6, min(n, 10 if max(r, r2 or 0) < .012 else 18 if max(r, r2 or 0) < .03 else 30)))
Kit.ring = lambda s, p, R, r, m, rot=(math.pi / 2, 0, 0), n=48: ring(s, p, R, r, m, rot, 28)
fs = {f.__name__: f for f in [*SPARE, *(plain_of(f)[0] for f in (*PROJECT.values(), *OTHERS.values()))]}; V, I, T = [], [], {}; nv = ni = 0
for name, f in sorted(fs.items()):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); HERE_IN.append(c); f(Kit(Matrix())); HERE_IN.pop(); bpy.context.view_layer.update(); v0, i0 = nv, ni
    for o in c.objects:
        m = o.data.materials[0].name
        if m not in MATS: continue
        me = o.data; me.calc_loop_triangles(); no = me.corner_normals; seen = {}; W = o.matrix_world; N3 = W.to_3x3().inverted().transposed()
        for t in me.loop_triangles:
            for li, vi in zip(t.loops, t.vertices):
                n = (N3 @ no[li].vector).normalized(); k = (vi, *(round(x * 20) for x in n))
                if k not in seen: p = W @ me.vertices[vi].co; seen[k] = nv - v0; V.append((*p, n, MATS[m])); nv += 1
                I.append(seen[k]); ni += 1
    T[name] = [v0, nv - v0, i0, ni - i0]; print(name, T[name])
a_ = np.zeros(nv, dtype=[('p', '<f4', 3), ('n', 'i1', 3), ('m', 'u1')]); a_['p'] = [v[:3] for v in V]; a_['n'] = [[round(x * 127) for x in v[3]] for v in V]; a_['m'] = [v[4] for v in V]
assert max(t[1] for t in T.values()) < 65536
open(os.path.join(a['out'], 'things.bin'), 'wb').write(a_.tobytes() + np.array(I, '<u2').tobytes())
room_of = lambda f: (lambda g, s: [g.__name__, s])(*plain_of(f))
json.dump(dict(corners=nv, things=T, sized=sorted({f.__name__ for f in PROJECT.values()}), spare=[f.__name__ for f in SPARE]), open(os.path.join(a['out'], 'things.json'), 'w'))
rooms = os.path.join(a['state'], 'rooms.json'); aside = json.load(open(rooms)).get('aside', []) if os.path.exists(rooms) else []
json.dump(dict(room={i: room_of(f) for i, f in {**OTHERS, **PROJECT}.items()}, own=list(PROJECT), seat=SEAT, aside=aside), open(rooms, 'w'))   # who has which is ours alone: never in git
