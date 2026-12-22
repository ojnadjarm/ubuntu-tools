// The building as a mesh, made in the browser from the team list: any number of floors and rooms. The same measures as tools/office/house.py, which draws the still pictures.
// Inside here z is up and y goes away from him, as in Blender; what leaves is y up. A room's own frame is the creatures': 2.74 high, floor front edge at 0, inside is z < 0.
const { PI, sin, cos, asin, atan2, sqrt, hypot, max, min, abs, round } = Math, D2 = PI / 180, UP = PI / 2;
export const HIGH = 2.74, MAT = { shell: 0, turned: 1, wall: 2, steel: 3, pale: 4, dark: 5, sill: 6, ground: 7, glow: 8, sheet: 9, mark: 10, back: 11, brief: 12, glass: 13 };
const FLOOR = -.955, YUP = (p) => [p[0], p[2], -p[1]], NONE = 255;

class Mesh {
  constructor() { this.P = []; this.N = []; this.S = []; this.M = []; this.I = []; this.n = 0; this.room = NONE; this.parts = []; }
  /** A piece that is drawn on its own: `what` says when. */
  part(what, make) { const from = this.I.length, v = this.n; make(); this.parts.push({ ...what, from, count: this.I.length - from, v0: v, v1: this.n }); }
  /** A net of nu x nv faces over at(u, v) -> [point, normal]; the light is read a little inside the edges, so corners do not go black. */
  net(at, nu, nv, m, edge = .03) {
    const v0 = this.n, W = nu + 1;
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
      const u = i / nu, v = j / nv, [p, n] = at(u, v), [q, k] = edge ? at(u + (.5 - u) * edge, v + (.5 - v) * edge) : [p, n];
      this.P.push(...YUP(p)); this.N.push(...YUP(n)); this.S.push(...YUP(q.map((x, a) => x + k[a] * .005))); this.M.push(m, this.room); this.n++;
    }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = v0 + j * W + i; this.tri(a, a + 1, a + W + 1); this.tri(a, a + W + 1, a + W); }
  }
  tri(a, b, c) {
    const P = this.P, N = this.N, d = (i, j, k) => P[i * 3 + k] - P[j * 3 + k], x = [0, 1, 2].map((k) => d(b, a, k)), y = [0, 1, 2].map((k) => d(c, a, k)), f = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]];
    let s = 0; for (let k = 0; k < 3; k++) s += f[k] * (N[a * 3 + k] + N[b * 3 + k] + N[c * 3 + k]);
    if (s >= 0) this.I.push(a, b, c); else this.I.push(a, c, b);
  }
  /** A piece of a ring round `o`, its four long edges broken. */
  wedge(o, a0, a1, r0, r1, z0, z1, m, { bev = .004, r2 = r1, r3 = r0, step = 3.2, ends = true, across = 1 } = {}) {
    const full = a1 - a0 > 6.28, n = max(1, round((a1 - a0) / (step * D2))), C = [[r0, z0], [r1, z0], [r2, z1], [r3, z1]], L = [];
    for (let j = 0; j < 4; j++) { const a = C[(j + 3) % 4], b = C[j], c = C[(j + 1) % 4], u = unit2(b, a), v = unit2(b, c); L.push([b[0] + u[0] * bev, b[1] + u[1] * bev, -u[1], u[0]], [b[0] + v[0] * bev, b[1] + v[1] * bev, v[1], -v[0]]); }
    const v0 = this.n, W = n + 1;
    for (const [r, z, nr, nz] of L) for (let k = 0; k <= n; k++) { const t = a0 + (a1 - a0) * k / n, c = cos(t), s = sin(t); this.corner([o[0] + r * c, o[1] + r * s, z], [nr * c, nr * s, nz], m); }
    for (let j = 0; j < 8; j++) for (let k = 0; k < n; k++) { const a = v0 + j * W + k, b = v0 + (j + 1) % 8 * W + k; this.tri(a, a + 1, b + 1); this.tri(a, b + 1, b); }
    if (!full && ends) for (const [t, s] of [[a0, -1], [a1, 1]]) { const c = cos(t), q = sin(t), e = this.n; for (const [r, z] of C) this.corner([o[0] + r * c, o[1] + r * q, z], [-q * s, c * s, 0], m); this.tri(e, e + 1, e + 2); this.tri(e, e + 2, e + 3); }
  }
  corner(p, n, m) { this.P.push(...YUP(p)); this.N.push(...YUP(n)); this.S.push(...YUP(p.map((x, a) => x + n[a] * .006))); this.M.push(m, this.room); this.n++; }
}
const unit2 = (a, b) => { const x = b[0] - a[0], y = b[1] - a[1], l = hypot(x, y) || 1; return [x / l, y / l]; };

/** The thing of a room: its own, or one that its name picks, so a new project never stands empty. */
export function thingOf(id, T) {
  const known = T.room[id], name = known ? known[0] : T.spare[[...id].reduce((n, c) => n + c.codePointAt(0), 0) % T.spare.length], own = known ? T.own.includes(id) : T.sized.includes(name);
  return { name, small: known ? known[1] : !own, own };
}

/** view: {kind, rows bottom first, ceo?}, T: things.json with its corners. Gives the mesh, every room's frame, the camera, the lights, and where everything is on the page (as the pictures' index.json says it). */
export function build(view, T) {
  const { rows, kind } = view, WHOLE = kind === "whole", PHONE = kind === "phone", size = (r) => r.teams.reduce((n, t) => n + t.rooms.length, 0), most = max(...rows.map(size));
  const TIER = .035, JAMB = .030, RB = 2.6, WMAX = .46, DEEP = .33, M = new Mesh(), ROOMS = [], cut = {}, marks = {};
  const [OPEN, TF, TC, GAP, PL, BLOCK, K, S] = WHOLE ? [.30, .024, .040, .012, .06, .075, .148, .25] : PHONE ? [.33, .21, .040, .012, .10, 0, .158, .24] : [most < 8 ? .30 : .275, most < 8 ? .128 : .15, .040, .012, .16, 0, most < 8 ? .148 : .135, .25];
  const PITCH = OPEN + TF + TC + GAP, TALL = rows.reduce((n, r, i) => n + PITCH + (i && r.block !== rows[i - 1].block ? BLOCK : 0), 0);
  const YB = WHOLE ? -.42 : most < 5 ? -.30 : -.42, O = [0, YB - RB], ZM = FLOOR + PL + .36 * TALL, HM = .84 * TALL, width = (n, W) => { const f = n * W / 2 / RB + JAMB; return hypot(RB * sin(f), O[1] + RB * cos(f)); };
  const RM = WHOLE ? max(1.56, width(most, .36)) : width(max(most, 2), most < 8 ? .40 : .385); let R_ = (z) => (WHOLE ? RM * sqrt(max(.05, 1 - ((z - ZM) / HM) ** 2)) : RM);
  const horn = (R, rb) => { const y = (rb * rb - R * R - O[1] ** 2) / (-2 * O[1]); return [sqrt(max(1e-4, R * R - y * y)), y]; };
  const at = (B, rb, z, y = 0, x = 0) => [O[0] + cos(B) * (rb + y) + sin(B) * x, O[1] + sin(B) * (rb + y) - cos(B) * x, z];
  const face = (b0, b1, r, z0, z1, m, nu, nv, dn = -1) => M.net((u, v) => { const t = b0 + (b1 - b0) * u; return [[O[0] + r * cos(t), O[1] + r * sin(t), z0 + (z1 - z0) * v], [dn * cos(t), dn * sin(t), 0]]; }, nu, nv, m);
  const flat = (b0, b1, r0, r1, z, up, m, nu, nv) => M.net((u, v) => { const t = b0 + (b1 - b0) * u, r = r0 + (r1 - r0) * v; return [[O[0] + r * cos(t), O[1] + r * sin(t), z], [0, 0, up]]; }, nu, nv, m);
  /** One floor plate: the concave front, the round back, and the top where it shows. */
  const plate = (z0, z1, rb, m, { bev = .007, inset = 0, top = true } = {}) => {
    rb += inset; const n = 72;
    const edge = (z, front, off) => { const R = R_(z) - inset, h = horn(R, rb), f = asin(h[0] / rb), g = atan2(h[1], h[0]); return (u) => { if (front) { const t = UP + f - 2 * f * u; return [[O[0] + (rb + off) * cos(t), O[1] + (rb + off) * sin(t), z], [-cos(t), -sin(t), 0]]; } const t = PI - g - (PI - 2 * g) * u; return [[(R - off) * cos(t), (R - off) * sin(t), z], [cos(t), sin(t), 0]]; }; };
    for (const front of [true, false]) { const L = [[z0, bev, -1], [z0 + bev, 0, 0], [z1 - bev, 0, 0], [z1, bev, 1]].map(([z, o, e]) => [edge(z, front, o), e, z]); M.net((u, v) => { const [f, e] = L[round(v * 3)], [p, k] = f(u); return [p, e ? [0, 0, e] : k]; }, n, 3, m, 0); }
    if (top) { const a = edge(z1, true, bev), b = edge(z1, false, bev); M.net((u, v) => { const p = a(u)[0], q = b(u)[0]; return [[p[0] + (q[0] - p[0]) * v, p[1] + (q[1] - p[1]) * v, z1], [0, 0, 1]]; }, n, WHOLE ? 8 : 4, m, .004); }
  };
  const things = (id, k) => {                                          // the room's thing, set down in the room at k(x, y, z)
    const t = thingOf(id, T), [v0, nv, i0, ni] = T.things[t.name], s = t.small ? .78 : 1, dy = t.small ? -.055 : 0, base = M.n;
    for (let i = v0; i < v0 + nv; i++) { const [p, n] = k(T.P[i * 4] * s, T.P[i * 4 + 1] * s + dy, T.P[i * 4 + 2] * s, T.B[i * 16 + 12], T.B[i * 16 + 13], T.B[i * 16 + 14]); M.P.push(...YUP(p)); M.N.push(...YUP(n)); M.S.push(...YUP(p.map((x, a) => x + n[a] * .006))); M.M.push(T.B[i * 16 + 15], M.room); M.n++; }
    for (let i = i0; i < i0 + ni; i++) M.I.push(base + T.I[i]);
    return t;
  };
  let z = FLOOR + PL;
  M.part({ ground: true }, () => M.net((u, v) => [[-9 + 18 * u, -8 + 15 * v, FLOOR], [0, 0, 1]], 150, 124, MAT.ground, 0));
  if (WHOLE) M.part({ row: 0 }, () => plate(FLOOR, z + .01, RB, MAT.dark, { bev: 0, inset: .10, top: false }));
  rows.forEach((f, i) => {
    const step = i && f.block !== rows[i - 1].block, rb = RB + i * TIER; let z0 = z; if (step) z += BLOCK;
    const zf = z + TF, zc = zf + OPEN, ze = zc + TC, h = [z, ze].map((q) => horn(R_(q), rb)).sort((a, b) => a[0] - b[0])[0], full = asin(h[0] / rb) - JAMB, zm = (zc + ze) / 2, n = size(f), pil = .045 / rb, gaps = pil * (f.teams.length - 1), half = min(full, (n * WMAX / rb + gaps) / 2), w = (2 * half - gaps) / n, W_ = w * rb;
    let B = UP + half;
    M.part({ row: i }, () => {
      if (i) plate(z0 - .02, z + .01, rb, MAT.dark, { bev: 0, inset: step ? .035 : .02, top: false });
      plate(z, zf, rb, WHOLE ? MAT.turned : MAT.sill, { top: false }); plate(zc, ze, rb, WHOLE ? MAT.turned : MAT.wall);
      if (full - half > .01) for (const s of [-1, 1]) { const [a, b] = [UP + s * half, UP + s * (full + .01)].sort((x, y) => x - y); face(a, b, rb + .004, zf - .002, zc + .002, MAT.shell, max(2, round((b - a) * rb / .05)), 6); }
      const g = atan2(h[1], h[0]);
      for (const s of [0, 1]) {
        const A = (a, b) => (s ? [PI - b, PI - a] : [a, b]);
        for (let j = 0; j < 7; j++) { const a = zf + j * OPEN / 7 + .004, b = zf + (j + 1) * OPEN / 7 - .004; M.wedge([0, 0], ...A(g, g + 80 * D2), R_(b) - .075, R_(a) - .005, a, b, MAT.shell, { r2: R_(b) - .005 }); }
        M.wedge([0, 0], ...A(g - .010, g + .034), R_(zc) - .13, R_(zf) - .002, zf - .002, zc + .002, MAT.shell, { r2: R_(zc) - .002, bev: .006 });
      }
      M.wedge([0, 0], g, PI - g, R_(zc) - .10, R_(zc) - .08, zf, zc, MAT.dark, { bev: 0, step: 6 });
    });
    const front = (b, th, r, m) => face(b - th / 2 / rb, b + th / 2 / rb, rb + r, zf, zc, m, 2, 6);
    M.part({ row: i }, () => { front(B, .016, .008, MAT.wall); front(B - 2 * half, .016, .008, MAT.wall); });
    f.teams.forEach((t, q) => {
      t.rooms.forEach((r, j) => {
        const A = B - w / 2, b0 = A - w / 2 + .008 / rb, b1 = A + w / 2 - .008 / rb, id = r.id, no = M.room = ROOMS.length; B -= w;
        const side = (UP - A) / (WHOLE ? .60 : .57), e = min(1, abs(side)) ** 1.5, c = cos(A), s = sin(A), room = { id, no, row: i, team: t.id, wide: (W_ - .016) * HIGH / OPEN, edge: full - half > .01 ? 0 : B > UP + half - w * 1.5 ? -1 : B < UP - half + w / 2 ? 1 : 0 };
        M.part({ row: i, room: no }, () => {
          const m = MAT.wall, bk = rb + DEEP;
          flat(b0, b1, rb + .006, bk, zf, 1, WHOLE ? MAT.turned : MAT.sill, 26, 12); flat(b0, b1, rb + .006, bk, zc, -1, m, 8, 8); face(b0, b1, bk, zf, zc, MAT.back, 14, 11);
          for (const [b, d] of [[b0, 1], [b1, -1]]) M.net((u, v) => { const R = rb + .008 + (DEEP - .008) * u; return [[O[0] + R * cos(b), O[1] + R * sin(b), zf + (zc - zf) * v], [-sin(b) * d, cos(b) * d, 0]]; }, 10, 10, m);
          const o = thingOf(id, T), x = -.055 * e; room.own = o.own; const dx = side > 0 ? x : (o.own ? .018 : .055) * e;
          things(id, (X, Y, Z, nx, ny, nz) => [at(A, rb, zf + Z * .84, DEEP + (Y - DEEP) * .84, (o.own ? .17 + (X - .17) * .84 : X * .9) + dx), [(c * ny + s * nx) / 127, (s * ny - c * nx) / 127, nz / 127]]);
          M.wedge(O, A - .055 / rb, A + .055 / rb, rb - .003, rb + .02, zm - .006, zm + .006, MAT.mark, { bev: .002 });
        });
        M.part({ room: no, only: "ask", push: [c * S, 0, -s * S] }, () => {
          M.wedge(O, b0, b1, rb - S, rb + .10, zf - .034, zf + .001, MAT.glass, { bev: .009 }); if (!WHOLE) M.wedge(O, b0, b1, rb - S, rb + .02, z - .018, zf - .038, MAT.sill, { bev: .006 });
        });
        M.part({ room: no, only: "away", top: zc }, () => { for (let k = 0; k < 7; k++) M.wedge(O, b0, b1, rb + .012, rb + .05, zf + k * OPEN / 7 + .004, zf + (k + 1) * OPEN / 7 - .004, MAT.shell, { ends: false }); });
        // the room's frame, where its creature stands, and its place on the page
        let [sx, sy] = T.seat[id] || [room.own || T.aside.includes(id) ? -.070 : 0, .175]; sx += side < 0 ? .085 * e : -.022 * e; sy -= .070 * e;
        const k = OPEN / HIGH, p = YUP(at(A, rb, zf)); room.k = k; room.R = [s * k, 0, c * k, 0, 0, k, 0, 0, -c * k, 0, s * k, 0, ...p, 1]; room.seat = [sx / k, -sy / k]; room.out = [(room.own ? -.035 : 0) / k, (S - .115) / k]; ROOMS.push(room);
        const X = W_ / 2 + .004, lip = z - .004, P = (x, y, q_) => at(A, rb, q_, y, x), both = (f_) => [f_(-X), f_(X)].flat();
        cut[id] = { room: both((x) => [P(x, 0, WHOLE ? lip : zf - .05), P(x, 0, ze + .002)]), need: [...both((x) => [P(x, 0, zf), P(x, 0, ze + .002), ...[-S, 0].flatMap((y) => [P(x, y, WHOLE ? zf - .045 : z - .025), P(x, y, zf + .01)])]), P(-.09, -S, zf + .27), P(.09, -S, zf + .27)],
          label: [P(0, 0, z + TF / 2), P(.1, 0, z + TF / 2)], out: [P(0, -S, z + TF / 2 - .022), P(.1, -S, z + TF / 2 - .022)], wide: [P(-W_ / 2, 0, z), P(W_ / 2, 0, z)], hands: [P(W_ / 2 - .045, 0, zm)] };
        M.room = NONE; if (j < t.rooms.length - 1) M.part({ row: i }, () => front(B, .016, .008, MAT.wall));
      });
      if (q < f.teams.length - 1) { M.part({ row: i }, () => face(B - pil - .008 / rb, B + .008 / rb, rb + .002, zf, zc, MAT.shell, 4, 8)); B -= pil; }
    });
    marks["low" + i] = [0, O[1] + rb, z]; marks["high" + i] = [0, O[1] + rb, ze]; z = ze + GAP;
  });
  let top = z, roof = null;
  if (WHOLE) {
    const rb = RB + rows.length * TIER, Rt = R_(z) - .10, keep = R_; top = z + .022;
    M.part({ row: rows.length }, () => { plate(z - .02, z + .005, rb, MAT.dark, { bev: 0, inset: .02, top: false }); R_ = () => Rt; plate(z, top, rb, MAT.turned); R_ = keep; });
    const cy = YB + .28, k = .1095 * 1.7; M.room = ROOMS.length;
    M.part({ room: M.room, only: "ask", roof: true }, () => { M.wedge([0, cy - .02], 0, 2 * PI, .002, .27, top - .004, top + .026, MAT.glass, { bev: .006, step: 6 }); });
    M.room = NONE;
    roof = { id: view.ceo, no: ROOMS.length, row: rows.length, roof: true, k, R: [k, 0, 0, 0, 0, k, 0, 0, 0, 0, k, 0, ...YUP([0, cy, top]), 1], seat: [0, 0], out: [0, .15], wide: 2 * (Rt - .15) / k }; ROOMS.push(roof);
    cut[view.ceo] = { room: [[-.36, YB + .02, top - .01], [.36, YB + .02, top - .01], [-.36, cy, top + .40], [.36, cy, top + .40]], need: [], hands: [[0, O[1] + rb, top - .012]] }; marks.ceo = [Rt, 0, top + .22]; z = top + .56;
  }
  // the camera and the frame, in page pixels of the 1920 x 1080 picture (phone: of a 400 px wide page)
  const mid = FLOOR + ((WHOLE ? top : z) - FLOOR) / 2, high = z - FLOOR, far = max(1, high / 2.2), px = WHOLE ? min(300, 820 / high, 465 / RM) : PHONE ? 188 / (RM + .01) : min(880 / RM, 900, 640 / high);
  const w = WHOLE ? 2400 : PHONE ? 440 : 2300, h = WHOLE ? round(high * px + 420) : PHONE ? round(high * px * 1.02 + 130) : round(high * px + 430), cy = (WHOLE ? 105 : PHONE ? 60 : 130) + (z - mid) * px, el = (WHOLE ? 11 : 6.5) * D2, D = PHONE ? 11 * far : 11;
  const cam = { eye: YUP([0, YB - D * cos(el), mid + D * sin(el)]), aim: YUP([0, YB, mid]), f: px * D, cx: w / 2, cy, near: D * .35, far: D * 2.4 }, page = pager(cam), ROUND = (x) => round(x * 10) / 10;
  const put = (p) => page(YUP(p)).map(ROUND), rooms = Object.fromEntries(Object.entries(cut).map(([id, c]) => [id, Object.fromEntries(Object.entries(c).map(([n, l]) => [n, l.map(put)]))]));
  const all = Object.values(rooms).flatMap((c) => [...c.room, ...c.need]), xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
  const light = (p, aim, size, sy, watt, spread) => ({ p: YUP(p), aim: YUP(aim), size: [size, sy || size], watt, half: spread / 2 * D2 });
  const lights = [light([-5 * far, -3.4 * far, mid + 2.7 * far], [0, 0, mid], .9, 0, (WHOLE ? 215 : 170) * far ** 2, 64), light([3.9, 3.7, mid + 1.4], [.3, 0, mid], .9, 2.6 * far, 170, 50), light([0, -7, 2.5], [0, 0, mid], 5, 0, 32, 180)];
  const shape = { base: "", w, h, px, box: [max(0, min(...xs) - 12), max(0, min(...ys) - 12), min(w, max(...xs) + 12), min(h, max(...ys) + 14)], rooms, marks: Object.fromEntries(Object.entries(marks).map(([k, p]) => [k, put(p)])), rows: rows.map((f) => f.teams.flatMap((t) => t.rooms.map((r) => r.id))) };
  return { mesh: M, rooms: ROOMS, cam, lights, shape, page, open: OPEN, radius: hypot(RM, high / 2) * 1.08, mid: [0, mid, 0] };
}
/** A point in the building -> its place on the page. */
export function pager({ eye, aim, f, cx, cy }) {
  const s = (a, b) => a.map((x, i) => x - b[i]), z = norm(s(eye, aim)), x = norm([z[2], 0, -z[0]]), y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  return (p) => { const q = s(p, eye), d = -dot(q, z); return [cx + f * dot(q, x) / d, cy - f * dot(q, y) / d]; };
}
const norm = (v) => { const l = hypot(...v); return v.map((x) => x / l); };
/** things.json with its corners: 16 bytes each, place then normal and material. */
export async function things() {
  const get = (n) => fetch(new URL(n, import.meta.url)), [T, b, who] = await Promise.all([get("things.json").then((r) => r.json()), get("things.bin").then((r) => r.arrayBuffer()), fetch("/api/building/rooms").then((r) => (r.ok ? r.json() : {}))]), n = T.corners;
  return Object.assign(T, { room: {}, own: [], seat: {}, aside: [] }, who, { P: new Float32Array(b, 0, n * 4), B: new Int8Array(b, 0, n * 16), I: new Uint16Array(b, n * 16) });
}
