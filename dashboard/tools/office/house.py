# house.py -- spec=<json> cast=<path> out=<prefix>: one view of the building, every room in every state.
# spec.kind: whole (the dome, one row per floor) | desk (one block, names on the sill) | phone (the same block, three rooms a row).
# Layers: rest is the full picture; work, help, need and away are the same view with every room in that state, for bake.py to cut.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from projects import *
SPEC = json.load(open(a['spec'])); rows, KIND = SPEC['rows'], SPEC['kind']; WHOLE, PHONE = KIND == 'whole', KIND == 'phone'; out = a['out']; TEST = F('s', 0)
most = max(sum(len(t['rooms']) for t in r['teams']) for r in rows); UP = math.pi / 2; TIER, JAMB = .035, .030; RB = 2.6; WMAX = .46; cut = {}; groups = {}
OPEN, TF, TC, GAP, PL, BLOCK, K, SLIDE = (.30, .024, .040, .012, .06, .075, .148, .25) if WHOLE else (.33, .21, .040, .012, .10, 0, .158, .24) if PHONE else (.30 if most < 8 else .275, .128 if most < 8 else .15, .040, .012, .16, 0, .148 if most < 8 else .135, .25)
PITCH = OPEN + TF + TC + GAP; TALL = sum(PITCH + (BLOCK if i and r['block'] != rows[i - 1]['block'] else 0) for i, r in enumerate(rows))
YB = -.42 if WHOLE else -.30 if most < 5 else -.42; O = Vector((0, YB - RB, 0)); ZM, HM = FLOOR + PL + .36 * TALL, .84 * TALL
def width(n, W):                                                     # the radius that gives n rooms of width W a place
    f = n * W / 2 / RB + JAMB; return math.hypot(RB * math.sin(f), O.y + RB * math.cos(f))
RM = max(1.56, width(most, .36)) if WHOLE else width(max(most, 2), .40 if most < 8 else .385)
R_ = lambda z: RM * math.sqrt(max(.05, 1 - ((z - ZM) / HM) ** 2)) if WHOLE else RM
LAYERS = {n: bpy.data.collections.new(n) for n in ('work', 'help', 'away', 'things', *(f'{s}{g}' for s in ('rest', 'need') for g in range(4)))}; [sc.collection.children.link(c) for c in LAYERS.values()]
from contextlib import contextmanager
@contextmanager
def only_in(n): HERE_IN.append(LAYERS[n]); yield; HERE_IN.pop()
outer, solid_parts, marks = [], [], {}
def horn(R, rb):                                                      # where the cut meets the dome, on the right
    y = (rb ** 2 - R ** 2 - O.y ** 2) / (-2 * O.y); return Vector((math.sqrt(max(1e-4, R * R - y * y)), y, 0))
def shift(o): o.data.transform(Matrix.Translation(O)); return o
def room(B, rb, z, y=0, x=0):
    u, t = Vector((math.cos(B), math.sin(B), 0)), Vector((math.sin(B), -math.cos(B), 0)); return Matrix.Translation(O + u * (rb + y) + t * x + Vector((0, 0, z))) @ Matrix((t, u, Vector((0, 0, 1)))).transposed().to_4x4()
def plate(z0, z1, rb, m, bev=.007, inset=0, n=72, q=150):
    bm = bmesh.new(); L = []; rb += inset
    for z in (z0, z1):
        R = R_(z) - inset; h = horn(R, rb); f = math.asin(h.x / rb); g = math.atan2(h.y, h.x); pts = [O + Vector((rb * math.sin(-f + 2 * f * i / n), rb * math.cos(-f + 2 * f * i / n), 0)) for i in range(n + 1)] + [Vector((R * math.cos(t), R * math.sin(t), 0)) for t in [g + (math.pi - 2 * g) * i / q for i in range(1, q)]]
        L.append([bm.verts.new((p.x, p.y, z)) for p in pts])
    N = len(L[0]); bm.faces.new(L[0][::-1]); bm.faces.new(L[1])
    for i in range(N): bm.faces.new((L[0][i], L[0][(i + 1) % N], L[1][(i + 1) % N], L[1][i]))
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.0 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5], offset=bev, segments=3, affect='EDGES', profile=.5); o = new('plate', bm, m); outer.append(o); return o
def lit(z0, z1):                                                      # cyan that rises from the floor of that room
    m = core2.copy(); mr = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeMapRange'); mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = z0 - .04, z1; mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = (1.7, .26) if WHOLE else (.95, .16); return m
sill = stone('sill', (.014, .017, .022), (.021, .025, .031), .5, .68, 4, 90, .05, edge=.004); z = FLOOR + PL
SPARE = [plain, drawers, dials, boardroom, telescope, shelves, reels, lensarm, bench, checks, crane, tree]      # a project without a thing of its own gets one by its name
def thing(rid):
    if rid in PROJECT: return PROJECT[rid], True
    if rid in OTHERS: return OTHERS[rid], False
    f = SPARE[sum(map(ord, rid)) % len(SPARE)]; own = f in PROJECT.values(); return (f if own else small(f)), own
if WHOLE: plate(FLOOR, z + .01, RB, dark, 0, .10)
for i, f in enumerate(rows):
    if i and f['block'] != rows[i - 1]['block']: plate(z - .02, z + BLOCK + .01, RB + i * TIER, dark, 0, .035); z += BLOCK
    elif i: plate(z - .02, z + .01, RB + i * TIER, dark, 0, .02)
    zf, zc = z + TF, z + TF + OPEN; ze = zc + TC; rb = RB + i * TIER; h = min((horn(R_(q), rb) for q in (z, ze)), key=lambda v: v.x); full = math.asin(h.x / rb) - JAMB; deep = .33; zm = (zc + ze) / 2
    n = sum(len(t['rooms']) for t in f['teams']); pil = .045 / rb; gaps = pil * (len(f['teams']) - 1); half = min(full, (n * WMAX / rb + gaps) / 2)
    plate(z, zf, rb, turned if WHOLE else sill); plate(zc, ze, rb, turned if WHOLE else wall); w = (2 * half - gaps) / n; B = UP + half; W_ = w * rb
    shift(wedge('back', UP - full - .02, UP + full + .02, rb + deep, rb + deep + .03, zf - .002, zc + .002, wall, 0))
    if full - half > .01: [outer.append(shift(wedge('panel', *sorted((UP + s * half, UP + s * (full + .01))), rb + .004, rb + .05, zf - .002, zc + .002, shell, .004, 2))) for s in (-1, 1)]
    fin = lambda b, th, m=wall: shift(wedge('fin', b - th / 2 / rb, b + th / 2 / rb, rb + .008, rb + deep + .01, zf - .002, zc + .002, m, .003, 2))
    fin(B, .016)
    for t in f['teams']:
        for r in t['rooms']:
            A = B - w / 2; B -= w; name = r['id']; mark = lambda m: shift(wedge('mark', A - .055 / rb, A + .055 / rb, rb - .003, rb + .02, zm - .006, zm + .006, m, .002, 2))
            side = (UP - A) / (.60 if WHOLE else .57); e = min(1, abs(side)) ** 1.5; put, own = thing(name); k = Kit(room(A, rb, zf, 0, -.055 * e if side > 0 else (.018 if own else .055) * e))
            with only_in('things'): put(k)
            sx, sy = SEAT.get(name, (-.070 if own or name in ('discord', 'finance-web', 'ailearning-ci') else 0, .175)); sx += .045 * e if side < 0 else -.022 * e; sy -= .045 * e; k.M = room(A, rb, zf); b0, b1 = A - w / 2 + .016 / rb, A + w / 2 - .016 / rb
            j = sum(q['id'] in groups for x in f['teams'] for q in x['rooms']); g = groups[name] = (i + j) % 2 if PHONE else i % 2 * 2 * (not WHOLE) + j % 2      # who asks is drawn beside sleepers
            with only_in(f'rest{g}'):
                mark(dark); being(name + ':rest', room(A, rb, zf, sy, sx), K); area('night', room(A, rb, zc - .015, .05).translation, room(A, rb, zf + .08, .25).translation, .16, .10 if WHOLE else .26, (.6, .78, 1), spread=140, hide=True)
            with only_in('work'):
                mark(lamp); being(name + ':work', room(A, rb, zf, sy, sx), K)
                if CAST[name + ':work'].get('desk'): k.box(sx, sy - .105, 0, .16, .075, .044, steel)
                c = area('cove', room(A, rb, zc - .008, .20).translation, (0, 0, 0), W_ * .8, 1.7 * W_ / .36, (.80, .90, 1), sy=.03, spread=165, hide=True); c.rotation_euler = (room(A, rb, 0).to_3x3() @ Euler((-.35, 0, 0)).to_matrix()).to_euler()
                area('room', room(A, rb, zc - .010, .06).translation, room(A, rb, zf + .05, .20).translation, .12, .62, (.86, .93, 1), spread=150, hide=True)
            spots_ = [(W_ / 2 - .068, .075), (-W_ / 2 + .068, .075)]
            with only_in('help'): [being(f'help{(i * 3 + j) % 8}', room(A, rb, zf, y, x), K * .58) for j, (x, y) in enumerate(spots_)]
            with only_in(f'need{g}'):
                S = SLIDE; mark(core); g = shift(wedge('drawer', b0, b1, rb - S, rb + .10, zf - .035, zf + .001, glass, .010, 5)); g.visible_shadow = False
                shift(wedge('core', b0 + .035 / rb, b1 - .035 / rb, rb - S + .03, rb + .06, zf - .026, zf - .021, core, 0)).visible_shadow = False
                if not WHOLE: solid_parts.append(shift(wedge('sill', b0, b1, rb - S, rb + .02, z - .018, zf - .038, sill, .007, 3)))
                shift(wedge('inside', A - w / 2 + .008 / rb, A + w / 2 - .008 / rb, rb + deep - .012, rb + deep + .005, zf, zc, lit(zf, zc), 0)); being(name + ':need', room(A, rb, zf, -S + .115, -.035 if own else 0), K)
                p = room(A, rb, zc - .02, .10).translation; area('in', p, room(A, rb, zf, .22).translation, .2, 1.6 if WHOLE else 1.1, (.05, .85, 1), spread=170, hide=True); q = room(A, rb, z - .02, -S / 2).translation; area('spill', q, q - Vector((0, 0, 1)), .2, .5, (.05, .85, 1), spread=170, hide=True)
            with only_in('away'):
                mark(dark); solid_parts.extend(shift(wedge('slat', b0, b1, rb + .012, rb + .05, zf + j * OPEN / 7 + .004, zf + (j + 1) * OPEN / 7 - .004, shell, .005, 2)) for j in range(7))
            at = lambda x, y, q: tuple(room(A, rb, q, y, x).translation); X, lip = W_ / 2 + .004, z - .004
            front = [at(x, 0, q) for x in (-X, X) for q in (lip if WHOLE else zf - .05, ze + .002)]
            cut[name] = dict(room=front, need=[at(x, 0, q) for x in (-X, X) for q in (zf, ze + .002)] + [at(x, y, q) for x in (-X, X) for y in (-S, 0) for q in ((zf - .045) if WHOLE else z - .025, zf + .01)] + [at(x, -S, zf + .27) for x in (-.09, .09)],
                             help=[[at(x + s * .066, y - .03, q) for s in (-1, 1) for q in (zf - .012, zf + .185)] for x, y in spots_], label=[at(x, 0, z + TF / 2) for x in (0, .1)], out=[at(x, -S, z + TF / 2 - .022) for x in (0, .1)], wide=[at(x, 0, z) for x in (-W_ / 2, W_ / 2)])
            fin(B, .016) if r is not t['rooms'][-1] else 0
        if t is not f['teams'][-1]: outer.append(shift(wedge('pillar', B - pil - .008 / rb, B + .008 / rb, rb + .002, rb + deep + .01, zf - .002, zc + .002, shell, .006, 3))); B -= pil
    fin(B, .016)
    # the shell: slats round the outside, a cheek where the cut ends
    g = math.atan2(h.y, h.x)
    for lo, hi in ((g, g + D2(100)), (math.pi - g - D2(100), math.pi - g)):
        for j in range(7): z0, z1 = zf + j * OPEN / 7 + .004, zf + (j + 1) * OPEN / 7 - .004; outer.append(wedge('slat', lo, hi, R_(z1) - .075, R_(z0) - .005, z0, z1, shell, .005, 2, r2=R_(z1) - .005))
    outer.append(wedge('wall', g, math.pi - g, R_(zc) - .10, R_(zc) - .08, zf, zc, dark, 0))
    for c in (g + .012, math.pi - g - .012): outer.append(wedge('cheek', c - .022, c + .022, R_(zc) - .13, R_(zf) - .002, zf - .002, zc + .002, shell, .006, 3, r2=R_(zc) - .002))
    marks[f'row{i}'] = (R_(zf + OPEN / 2), 0, zf + OPEN / 2); marks[f'low{i}'], marks[f'high{i}'] = [tuple(O + Vector((0, rb, q))) for q in (z, ze)]; z = ze + GAP
crown = []
if WHOLE:                                                             # the roof: DarkSaddler under the ring, his helpers at their desks
    rb = RB + len(rows) * TIER; plate(z - .02, z + .005, rb, dark, 0, .02); top = z + .022; Rt = R_(z) - .10; keep = R_; R_ = lambda q: Rt; plate(z, top, rb, turned); R_ = keep; NAME = SPEC['ceo']
    cy = YB + .28; hz, HR, HT = top + .52, .46, .046; ring = wedge('oculus', 0, 2 * math.pi, HR - .10, HR, hz, hz + HT, turned, .007, 4, r2=HR - .010); ring.data.transform(Matrix.Translation((0, cy, 0))); outer.append(ring)
    def crowned(layer, m, e, col):
        state = layer.rstrip('0')
        with only_in(layer):
            for d in (-60, -30, 0, 30, 60): t = FRONT + D2(d); o = wedge('brief', t - .11, t + .11, HR - .03, HR - .002, hz + HT / 2 - .006, hz + HT / 2 + .006, m, .003, 2); o.data.transform(Matrix.Translation((0, cy, 0)))
            area('oculus', (0, cy, hz - .004), (0, cy, top), .7, e, col, spread=70, hide=True); crown.append(being(NAME + ':' + state, Matrix.Translation((0, cy - .02, top + (.026 if state == 'need' else 0))), .19))
    crowned('rest0', dark, .35, (.7, .84, 1)); crowned('work', lamp, 1.4, (.86, .94, 1)); crowned('need0', core, 1.5, (.62, .92, 1))
    with only_in('need0'):
        for args, m in (((0, .27, top - .004, top + .026), glass), ((0, .22, top + .002, top + .006), core)): o = wedge('dais', 0, 2 * math.pi, .001, args[1], args[2], args[3], m, .006 if m is glass else 0, 3); o.data.transform(Matrix.Translation((0, cy - .02, 0))); o.visible_shadow = False
        area('spill', (0, cy - .30, top + .05), (0, cy - .6, top), .2, .35, (.05, .85, 1), spread=170, hide=True)
    helpers = []
    with only_in('help'):
        for j, x in enumerate(x for x in (-.48, .48, .64, -.64, .32, -.32, .80, -.80) if abs(x) < Rt - .06):
            M = Matrix.Translation((x, O.y + math.sqrt((rb + .17) ** 2 - x * x), top)); being(f'help{j}', M, K * .72); Kit(M).box(0, -.075, 0, .13, .06, .032, steel); area('desk', M.translation + Vector((0, -.05, .30)), M.translation, .1, .43, (.86, .93, 1), spread=100, hide=True)
            helpers.append([tuple(M @ Vector((s * .078, -.12, q))) for s in (-1, 1) for q in (-.01, .245)])
    lap = [(R * math.cos(t), cy + R * math.sin(t), q) for R, q in ((HR + .02, hz - .01), (HR + .02, hz + HT + .01)) for t in [math.pi * j / 8 for j in range(16)]]
    cut[NAME] = dict(room=lap + [(s * .40, YB + .02, top - .01) for s in (-1, 1)], need=lap + [(s * .44, YB + .02, top - .01) for s in (-1, 1)], help=helpers); marks['ceo'] = (Rt, 0, top + .22); z = top + .56
mid = FLOOR + (z - FLOOR) / 2 if not WHOLE else FLOOR + (top - FLOOR) / 2; big = 1 if WHOLE else max(.55, RM / 1.56)
slabs(6, 3.75, 1.9, TY=9)
solid = outer + solid_parts; far = max(1, (z - FLOOR) / 2.2)
area('key', (-5.0 * far, -3.4 * far, mid + 2.7 * far), (0, 0, mid), .9, (215 if WHOLE else 170) * far ** 2, (.86, .93, 1), spread=64); area('rim', (3.9, 3.7, mid + 1.4), (.3, 0, mid), .9, 170, sy=2.6 * far, spread=50, only=solid + crown)
area('fill', (0, -7, 2.5), (0, 0, mid), 5, 32, (.7, .84, 1), only=solid)
# the frame, in page pixels of the 1920 x 1080 picture (phone: of a 400 px wide page)
high = z - FLOOR
if WHOLE: px = min(300, 820 / high, 465 / RM); PW, PH = 2400, round(high * px + 420); cy_ = 105 + (z - mid) * px
elif PHONE: px = 188 / (RM + .01); PW, PH = 440, round(high * px * 1.02 + 130); cy_ = 60 + (z - mid) * px
else: px = min(880 / RM, 900, 640 / high); PW, PH = 2300, round(high * px + 430); cy_ = 130 + (z - mid) * px
page = camera((0, YB, mid), 11 if WHOLE else 6.5, 11 if not PHONE else 11 * far, px, PW / 2, cy_, PW, PH); deep_ = lambda v: [deep_(x) for x in v] if isinstance(v, list) else {k: deep_(x) for k, x in v.items()} if isinstance(v, dict) else page(v)
cut = deep_(cut); marks = deep_(marks); xs, ys = zip(*[p for c in cut.values() for v in c.values() for q in v for p in (q if isinstance(q[0], list) else [q])]); box = [max(0, min(xs) - 12), max(0, min(ys) - 12), min(PW, max(xs) + 12), min(PH, max(ys) + 14)]
json.dump(dict(w=PW, h=PH, px=px, box=box, rooms=cut, marks=marks, groups=groups, rows=[[r['id'] for t in f['teams'] for r in t['rooms']] for f in rows]), open(out + '.json', 'w'))
for n in (a['layers'].split(',') if 'layers' in a else ('rest', 'work', 'help', *(f'need{g}' for g in sorted(set(groups.values()))), 'away')):
    show = {'work': ('work', 'things'), 'help': ('work', 'help', 'things'), 'away': ('away',)}.get(n) or ['things'] + [(n if n == f'need{g}' else f'rest{g}') for g in range(4)]
    for m, c in LAYERS.items(): c.hide_render = m not in show
    render(f'{out}-{n}.png', int(TEST or (24 if n == 'rest' else 16)), F('k', SPEC['k']), None if n == 'rest' else box, PW, PH)
