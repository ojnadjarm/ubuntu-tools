// How a body moves. Nothing bends: plates slide, turn and part, and every movement climbs the body one plate after the other.
import { KIND } from "./moves.js";
const { sin, cos, max, min, abs, PI, exp } = Math;
export const ease = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }, mix = (a, b, k) => a + (b - a) * k;
export const qx = (a) => [sin(a / 2), 0, 0, cos(a / 2)], qy = (a) => [0, sin(a / 2), 0, cos(a / 2)], qz = (a) => [0, 0, sin(a / 2), cos(a / 2)], ID = [0, 0, 0, 1];
export const qm = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export const qr = (q, v) => { const [x, y, z, w] = q, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]); return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx]; };
/** Turn a plate (place, turn) by q round c, then move it by m. */
export const hit = (o, q, c, m = [0, 0, 0]) => { const v = qr(q, [o.at[0] - c[0], o.at[1] - c[1], o.at[2] - c[2]]); o.at = [v[0] + c[0] + m[0], v[1] + c[1] + m[1], v[2] + c[2] + m[2]]; o.q = qm(q, o.q); return o; };

const HEAD = /^(head|brow|beak|horn|ear|ant|neck|face)/, LIMB = /^(arm2|hand2|arm|hand|wing)([RL])$/, LEG = /^leg(\d+)$/, SPINE = /^(body|cloak|cape|spine)$/;
export const REST = { live: 0, sag: 1, lx: 0, lz: 0, ly: 0, twist: 0, lock: 0, hy: 0, hs: 0, hx: 0, hp: 0, hd: 1, brow: .70, eye: .34, ask: 0, rs: 0, ro: 0, ls: 0, lo: 0, r2: 0, l2: 0, ant: 1, wing: 0, step: 0, a: 0, b: 0, c: 0, mx: 0, my: 0, mz: 0 };
export const WAKE = { ...REST, live: 1, sag: 0, hd: 0, brow: 0, eye: 1, ant: 0 };
const POSE = { rest: REST, away: REST, work: WAKE, call: { ...WAKE, live: 0, sag: .12, brow: .30, eye: .75, ant: .12 }, need: { ...WAKE, sag: -.2, hd: -.12, brow: -.1, ask: 1, ant: -.12 } };

export class Actor {
  constructor(mesh, name, seed = 0) {
    const k = (this.k = { hip: .2, top: 1.2, neck: [0, 1.2, 0], arm: null, ask: 2, brow: .05, sag: .06, droop: [0, -.07, .05], ant: null, level: .3, float: 0, ...mesh.rig, ...KIND[name] }); this.m = mesh; this.name = name; this.p = { ...REST }; this.to = { ...REST }; this.t = seed % 97; this.w = 0; this.state = "rest"; this.rate = 4; this.v = {}; this.kick = 0; this.lamp = [0, 1, .3];
    const y = (i) => mesh.parts[i].p[1] * (k.flip ? -1 : 1), all = mesh.parts.map((_, i) => i); this.spine = all.filter((i) => SPINE.test(mesh.parts[i].c)).sort((a, b) => y(a) - y(b)); this.ix = new Map(this.spine.map((i, n) => [i, n])); this.lag = this.spine.map(() => [1, 0, 0, 0]); this.hl = [1, 0, 0, 0];
    this.askPart = k.ask < 0 ? -1 : all.filter((i) => mesh.parts[i].c === "body" && !mesh.parts[i].tag && mesh.parts[i].i <= k.ask).sort((a, b) => mesh.parts[b].i - mesh.parts[a].i || mesh.parts[b].r - mesh.parts[a].r)[0] ?? -1; this.still = false;
  }
  set(state, now = false) { if (state !== this.state) { this.state = state; this.w = 0; this.still = false; } if (now) { this.pose(0); Object.assign(this.p, this.to); this.lag.forEach((l) => { l[0] = this.p.sag; }); this.hl[0] = this.p.sag; } }
  thud(k = 1) { this.kick = max(this.kick, k); this.still = false; }
  pose(dt) {
    const s = this.state, k = this.k, t = this.w; this.rate = s === "rest" || s === "away" ? 2.4 : s === "need" ? 5 : 6; let o = POSE[s];
    if (s === "rest" || s === "away") o = { ...o, ...k.rest }; else if (s === "need") o = { ...o, live: t < 14 ? 1 : 0, ...k.asks }; else if (s === "call") o = { ...o, ...k.call }; else if (t > .7 && k.work) { const w = k.work(t - .7, this, dt); if (w.rate) this.rate = w.rate; o = { ...o, ...w }; }
    for (const n in this.p) this.to[n] = o[n] ?? 0;
  }
  /** One step in time; false when it has come fully to rest. */
  step(dt) {
    if (this.still) return false; dt = min(dt, .05); this.t += dt; this.w += dt; this.pose(dt); const p = this.p, k = 1 - exp(-dt * this.rate); let far = 0; for (const n in p) { const d = this.to[n] - p[n]; p[n] += d * k; far = max(far, abs(d)); } this.kick *= exp(-dt * 7);
    const r = 1 - exp(-dt * 26); let up = [p.sag + this.kick * .8, p.lx, p.lz, p.twist]; for (const l of this.lag) { for (let j = 0; j < 4; j++) l[j] += (up[j] - l[j]) * r; up = l; } for (let j = 0; j < 4; j++) { far = max(far, abs(up[j] - this.hl[j])); this.hl[j] += (up[j] - this.hl[j]) * r; }
    if (this.state !== "work" && (this.state !== "need" || this.w > 14) && far < .004 && this.kick < .004) { Object.assign(p, this.to); this.still = true; } return true;
  }
  /** What the trunk has done at height y: a slide, and a turn round its own axis. */
  trunk(y, l = this.hl) { const { k: b, p, t } = this, L = p.live, u = max(0, (y - b.hip) / (b.top - b.hip)), br = (sin(t * 1.6) * .5 + .5) * .010 * L, f = b.float * L, d = b.flip ? -1 : 1; return [l[1] * u ** 1.4 + .02 * sin(t * 1.3 - u * 2.2) * f, d * (br * u * 1.6 - b.sag * l[0] * u) + .05 * sin(t * 1.05) * f - .10 * b.float * p.sag + p.ly, l[2] * u ** 1.4 + .03 * cos(t * .9 - u * 2.4) * (1 - u) * f, l[3] * u]; }
  onTrunk(o, y, l) { const w = this.trunk(y, l); return hit(o, qy(w[3]), [0, 0, 0], w); }
  onHead(o, nk = 1) { const { k: b, p, t } = this, n = b.neck, u = b.flip ? max(0, n[1] - o.at[1]) : max(0, o.at[1] - n[1]), y = (p.hy + .03 * sin(t * .8) * p.live) * nk; hit(o, qy(y), n, [b.droop[0] * p.hd * nk + p.hs * u + p.hx * nk, b.droop[1] * p.hd * nk, b.droop[2] * p.hd * nk + p.hp * nk]); return this.onTrunk(o, n[1]); }
  /** A thing carried by an arm: side "R" or "L". */
  onArm(o, side, sw, out, at = this.k.arm) { const s = side === "L" ? 1 : -1; hit(o, qm(qz(s * out), qx(-sw)), [at[0] * s, at[1], at[2]]); return this.onTrunk(o, at[1]); }
  write(st, row) {
    const { m, p, k: b, t } = this, N = m.parts, on = [p.eye, 1, 0, 0], go = p.mx || p.my || p.mz;
    for (let i = 0; i < N.length; i++) {
      const part = N[i], { c, p: P, i: n, tag } = part, o = { at: [P[0], P[1], P[2]], q: ID, x: on, s: 1 }; let L; const own = b.x?.[tag] || b.x?.[c];
      if (own) own(this, o, part, i);
      else if (this.ix.has(i)) { const j = this.ix.get(i), w = this.trunk(P[1], this.lag[j]), turn = c === "body" ? p.lock * sin(t * .55 + j * 2.1) * .30 * (j % 2 ? 1 : -1) : 0; hit(o, qy(w[3]), [0, 0, 0], w); if (turn) o.q = qm(qy(turn), o.q); if (i === this.askPart) { const a = p.ask; o.at[2] += a * ((b.out || .30) + .02 * sin(t * 2)); o.at[1] += a * .012; o.x = [0, 1, a, o.at[0]]; this.askAt = o.at; } }
      else if ((L = c.match(LIMB))) {
        const two = L[1].endsWith("2"), R = L[2] === "R", s = R ? -1 : 1, sw = two ? (R ? p.r2 : p.l2) : R ? p.rs : p.ls, out = two ? 0 : R ? p.ro : p.lo, at = two ? b.arm2 : b.arm, r = qm(qz(s * out), qx(-sw)), h = [at[0] * s, at[1], at[2]], v = qr(r, [P[0] - h[0], P[1] - h[1], P[2] - h[2]]), f = L[1][0] === "h" ? .9 : b.level + (1 - b.level) * ease(.7, 1.6, abs(sw) + abs(out));
        o.at = [v[0] + h[0], v[1] + h[1], v[2] + h[2]]; o.q = qm(qz(s * out * f), qx(-sw * f)); this.onTrunk(o, h[1]); if (b.float) o.at[1] += .03 * sin(t * 1.3 + s) * p.live;
      } else if (HEAD.test(c)) {
        if (c.startsWith("ant") && b.ant) { const s = P[0] > 0 ? 1 : -1; const w = qm(qz(-s * (p.ant * .75 + .05 * sin(t * 2.1 + s) * p.live)), qx(p.ant * .5 + .04 * sin(t * 1.7) * p.live)); hit(o, w, [b.ant[0] * s, b.ant[1], b.ant[2]]); }
        this.onHead(o, c === "neck" ? ease(b.neck[1], b.neck[1] + (b.long || .45), P[1]) : 1); if (/^(brow|horn|ear|ant)/.test(c)) o.at[1] -= b.brow * p.brow; if (tag === "eye") this.lamp = o.at;
      } else if ((L = c.match(LEG))) { const u = sin(t * (b.gait || 5) + L[1] * 2.4); o.at[1] += max(0, u) * .07 * p.step; o.at[2] += u * .02 * p.step; if (P[1] > b.hip) this.onTrunk(o, P[1]); }
      if (go && !b.fix?.test(c)) { o.at[0] += p.mx; o.at[1] += p.my; o.at[2] += p.mz; }
      st.plate(row, i, [o.at[0] - P[0], o.at[1] - P[1], o.at[2] - P[2]], o.q, P, o.x, o.s);
    }
  }
  /** Soft round shadows for the room: trunk, foot, head and both arms, in the space of matrix M. */
  balls(M) {
    if (!this.sets) { const N = this.m.parts; this.sets = [/^(body|cloak|spine)$/, /^(base|legs|robe|leg\d)/, /^(head|brow)$/, /^(arm|wing)R$/, /^(arm|wing)L$/].map((re) => { let x = 0, y = 0, z = 0, r = 0, n = 0; for (const q of N) if (re.test(q.c) && !q.tag) { x += q.p[0] * q.r; y += q.p[1] * q.r; z += q.p[2] * q.r; r = max(r, q.r); n += q.r; } return n ? [x / n, y / n, z / n, r] : null; }).filter(Boolean); }
    const s = Math.hypot(M[0], M[1], M[2]), w = this.hl, out = []; for (const [x, y, z, r] of this.sets) { const X = x + w[1] * .6, Y = y - this.k.sag * w[0] * .5, Z = z + w[2] * .6; out.push(M[0] * X + M[4] * Y + M[8] * Z + M[12], M[1] * X + M[5] * Y + M[9] * Z + M[13], M[2] * X + M[6] * Y + M[10] * Z + M[14], r * s * 1.05); } return out;
  }
}
