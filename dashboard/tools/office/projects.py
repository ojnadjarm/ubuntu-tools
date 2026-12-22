# The thing that stands for each Discord project, in the room's own frame: x right, y inward, z up. A room is about .36 x .32 x .30.
from parts import *
def turn(k, p, prof, m, n=40):
    bm = bmesh.new(); v = [[bm.verts.new((r * math.cos(2 * math.pi * a / n), r * math.sin(2 * math.pi * a / n), z)) for r, z in prof] for a in range(n)]
    for a in range(n):
        for j in range(len(prof) - 1): bm.faces.new((v[a][j], v[(a + 1) % n][j], v[(a + 1) % n][j + 1], v[a][j + 1]))
    return k._(bm, m, Matrix.Translation(p))
def book(k):
    k.box(.085, .20, 0, .10, .07, .075, steel); [k.box(.085 + s * .044, .185, .084, .090, .118, .012, steel, r=(.25, -s * .30, 0)) for s in (-1, 1)]; [k.box(.085 + s * .042, .183, .092, .082, .106, .010, sheet, r=(.25, -s * .30, 0)) for s in (-1, 1)]
    for x, h, r in ((.055, .060, .011), (.085, .095, .015), (.115, .050, .011)): k.rod((x, .20, .095), (x, .20, .10 + h), r, pale); k.rod((x, .20, .10 + h), (x, .20, .10 + h + r * 2.6), r * 1.45, steel, .0005)
def web(k):
    c = Vector((.085, .27, .155)); S = [2 * math.pi * i / 10 + .2 for i in range(10)]; at = lambda t, r: c + Vector((math.cos(t) * r * .82, 0, math.sin(t) * r))
    for t in S: k.rod(c, at(t, .135), .0016, pale, n=6)
    for r in (.03, .055, .082, .11, .132): [k.rod(at(t, r), at(t + .2 * math.pi, r), .0014, pale, n=6) for t in S]
    for t, r in ((S[1], .10), (S[4], .085), (S[8], .10)): q = at(t, r); k.box(q.x, q.y - .008, q.z - .014, .040, .006, .028, steel)
def tiles(k):
    for i in range(10):
        for j in range(8):
            if (i, j) not in ((6, 4), (7, 2), (8, 5)): k.box(-.135 + i * .031, .30, .012 + j * .031, .028, .010, .028, pale if (i - 6.5) ** 2 + (j - 3.5) ** 2 < 6 + 3 * math.sin(i * 1.7 + j) else steel if (i + j) % 3 else wall, bev=.002)
    k.box(.066, .295, .148, .026, .010, .026, sheet); k.box(.115, .10, 0, .07, .05, .035, steel); k.box(.115, .10, .036, .028, .028, .008, pale)
def mic(k):
    k.rod((.085, .17, 0), (.085, .17, .010), .042, steel, n=40); k.rod((.085, .17, 0), (.085, .17, .135), .006, steel)
    turn(k, (.085, .17, .130), [(.001, 0), (.018, .002), (.024, .012), (.026, .040), (.032, .044), (.032, .050), (.034, .056), (.036, .072), (.031, .090), (.018, .103), (.001, .107)], pale); [k.ring((.085, .17, .186 + i * .011), .0355 - i * .001, .0022, steel, rot=(0, 0, 0)) for i in range(3)]
    for i, r in enumerate((.062, .088, .114)): k.ring((.085, .285, .175), r, .0020, glow)
def car(k):
    k.box(.085, .15, .020, .172, .086, .036, pale, bev=.011); k.box(.078, .15, .053, .098, .072, .034, steel, bev=.011); k.box(.085, .15, 0, .20, .13, .008, steel)
    for x in (.032, .138):
        for y in (.104, .196): k.rod((x, y - .008, .029), (x, y + .008, .029), .021, dark, n=28); k.rod((x, y - .0095, .029), (x, y - .007, .029), .010, pale, n=20)
def checks(k):
    k.box(.085, .27, .050, .175, .010, .205, steel); [k.rod((x, .27, 0), (x, .27, .06), .005, steel) for x in (.02, .15)]
    for j in range(5): z = .215 - j * .038; k.box(.022, .262, z, .020, .006, .020, pale if j < 3 else dark); k.box(.103, .262, z + .006, .105 - j % 3 * .022, .004, .007, pale if j < 3 else wall)
def tree(k):
    k.rod((.09, .20, 0), (.09, .20, .05), .012, steel)
    for z, r in ((.035, .078), (.090, .060), (.140, .042)): k.rod((.09, .20, z), (.09, .20, z + .085), r, steel, .004, n=40)
    for i in range(16): t = i * 2.4; h = i / 16; r = .070 * (1 - h) + .010; turn(k, (.09 + r * math.cos(t), .20 + r * math.sin(t), .045 + h * .155), [(.0005, -.008), (.006, -.005), (.008, 0), (.006, .005), (.0005, .008)], pale, 14)
    k.box(.09, .20, .222, .020, .006, .020, pale, r=(0, math.pi / 4, 0)); k.box(-.02, .27, 0, .05, .05, .04, pale); k.box(.155, .13, 0, .035, .035, .03, steel)
def cup(k):
    k.rod((.075, .19, 0), (.075, .19, .035), .085, steel, n=56); turn(k, (.075, .19, .035), [(.001, .004), (.045, .004), (.072, .016), (.074, .018), (.044, .001), (.001, .001)], pale)
    turn(k, (.075, .19, .046), [(.001, 0), (.026, 0), (.040, .014), (.049, .044), (.051, .078), (.048, .078), (.045, .046), (.036, .020), (.001, .010)], pale); k.ring((.132, .19, .088), .022, .0055, pale); k.rod((.075, .19, .110), (.075, .19, .112), .047, dark, n=48)
def crane(k):
    for z in range(9): k.box(.135, .23, z * .028, .020, .020, .024, steel, bev=.002)
    k.box(.075, .23, .250, .200, .014, .012, pale); k.box(.155, .23, .232, .030, .028, .020, steel); k.rod((.010, .23, .250), (.010, .23, .165), .0014, pale, n=6); k.box(.010, .23, .135, .042, .042, .030, pale)
    for x, y, z, m in ((-.005, .23, 0, steel), (.045, .23, 0, pale), (.095, .23, 0, steel), (.045, .23, .046, steel), (-.005, .23, .046, pale)): k.box(x, y, z, .046, .046, .043, m)
def drums(k):
    k.rod((0, .055, .056), (0, .125, .056), .055, steel, n=48); k.rod((0, .052, .056), (0, .056, .056), .047, sheet, n=48); k.ring((0, .056, .056), .053, .004, pale)
    for x, y, z, r, h in ((-.038, .10, .112, .027, .030), (.038, .10, .112, .027, .030), (.098, .11, .030, .034, .052), (-.092, .11, .058, .029, .022)): k.rod((x, y, z), (x, y, z + h), r, steel, n=36); k.rod((x, y, z + h), (x, y, z + h + .003), r * .95, pale, n=36); k.rod((x, y, 0), (x, y, z), .003, steel, n=8)
    for x, y, z, r in ((-.115, .15, .172, .040), (.118, .15, .190, .044)): k.rod((x, y, 0), (x, y, z), .0028, steel, n=8); turn(k, (x, y, z), [(.001, .006), (.010, .005), (r, -.004), (r, -.005), (.001, .003)], pale)
def citadel(k):
    X, Y = .085, .20; k.box(X, Y, 0, .175, .150, .030, steel)
    for x in (-1, 1):
        for y in (-1, 1): p = (X + x * .066, Y + y * .052); k.rod((*p, .03), (*p, .125), .015, pale); k.rod((*p, .125), (*p, .138), .019, pale); k.rod((*p, .138), (*p, .165), .018, steel, .0005)
    for y in (-1, 1): k.box(X, Y + y * .052, .03, .118, .010, .062, steel); [k.box(X - .045 + i * .018, Y + y * .052, .092, .009, .010, .009, steel, bev=0) for i in range(6)]
    k.box(X, Y, .03, .058, .050, .125, pale); [k.box(X - .024 + i * .016, Y - .020, .155, .008, .008, .010, pale, bev=0) for i in range(4)]; k.rod((X, Y, .155), (X, Y, .215), .010, pale); k.rod((X, Y, .215), (X, Y, .245), .014, steel, .0005); k.box(X, Y - .058, .03, .022, .004, .034, dark)
    for x, z in ((-.014, .10), (.014, .10), (0, .125)): k.box(X + x, Y - .0262, z, .007, .003, .013, glow, bev=0)
def stacks(k):
    k.rod((.085, .19, 0), (.085, .19, .050), .070, steel, n=48); k.rod((.085, .19, .050), (.085, .19, .060), .085, pale, n=56)
    for i, h in enumerate((3, 5, 2, 6, 4, 9, 3, 5, 2)): t = 2.9 - i * .36 * 1.25; [k.box(.085 + .062 * math.cos(t), .19 + .062 * math.sin(t), .061 + j * .0135, .020, .018, .0115, steel if h < 9 else pale, r=(0, 0, t), bev=.002) for j in range(h)]
PROJECT = {'tiny-epic-narrator': book, 'spidey-pr-dashboard': web, 'mosaico': tiles, 'narrador-interactivo-ia': mic, 'aplicacion-coche': car, 'qa-dashboard': checks, 'sinsmas-party': tree, 'cafe-valle-de-tapias': cup, 'ai-building': crane, 'drum-tab-karaoke': drums, 'la-ciudadela': citadel, 'finanzas-personales': stacks}
def small(f): return lambda k: f(Kit(k.M @ Matrix.Translation((0, -.055, 0)) @ Matrix.Scale(.78, 4)))
def drawers(k): [k.box(-.12 + i * .06, .28, j * .055, .056, .05, .051, pale if (i * 3 + j) % 5 == 0 else steel) for i in range(5) for j in range(4 if i % 2 else 5)]
def dials(k): k.box(0, .30, .02, .27, .012, .20, steel); [(k.ring((x, .29, z), .030, .004, pale), k.rod((x, .288, z), (x + .016, .288, z + .018), .002, pale, n=8)) for x in (-.09, 0, .09) for z in (.07, .16)]
def boardroom(k): k.rod((.10, .20, 0), (.10, .20, .07), .010, steel); k.rod((.10, .20, .07), (.10, .20, .080), .062, pale, n=48); k.box(-.01, .30, .03, .27, .012, .19, wall); [k.box(-.115 + i * .042, .29, .16 - j * .05, .032, .005, .034, sheet if (i * 2 + j) % 5 == 0 else steel) for i in range(6) for j in range(3)]
OTHERS = {'discord': boardroom, 'discord-bot': small(switchboard), 'mooblox': blocks, 'health': figure, 'fourd': tesseract, 'carlos': drafting, 'code-review': small(lensarm), 'ci-fix': small(bench), 'toolsmith': small(reels), 'memory-keeper': small(shelves), 'sentinel': small(telescope), 'fleet-backup': drawers, 'improve-meter': dials, 'finance-web': stacks, 'ailearning-ci': checks}
SEAT = {'drum-tab-karaoke': (0, .215), 'mooblox': (-.05, .20), 'fourd': (-.09, .20), 'health': (-.08, .20), 'carlos': (.05, .20)}      # where he stands: x, y
