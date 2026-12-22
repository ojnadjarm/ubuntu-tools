// The team's bodies for the Office: load() their models, then one Being for each agent.
import { Actor, qy } from "./rig.js"; import { Crew, heads, sift } from "./crew.js"; import { KIND } from "./moves.js"; import { stock, dress } from "./stock.js";
/** Who has which body: {seat: {body, crown, eyes}}, kept with the rooms outside the repository. */
const TEAM = await fetch("/api/building/rooms").then((r) => r.json()).then((r) => r.body || {}, () => ({}));
const HERE = new URL(".", import.meta.url), shelves = new WeakMap(), lists = {}, shelf = (st) => { if (!shelves.has(st)) shelves.set(st, {}); return shelves.get(st); };

/** The body of an agent: {body, crown, eyes, tint}. Someone nobody has drawn gets one made from the id, always the same. */
export const lookOf = (a) => TEAM[a.id] || stock(a);
export const bodyOf = (a) => lookOf(a).body;

/** Fetch models once; the helper comes with them. */
export async function load(st, names, lod = "lo") {
  const list = await (lists[lod] ||= fetch(new URL(lod + ".json", HERE)).then((r) => r.json())), S = shelf(st);
  await Promise.all([...new Set([...names, "mini"])].map((n) => (S[n + lod] ||= (async () => { const buf = await (await fetch(new URL(`${n}-${lod}.bin`, HERE))).arrayBuffer(); return (S[n + "/" + lod] = n === "mini" || dress[n] ? { buf, info: list[n], lod } : Object.assign(st.mesh(buf, list[n]), { rig: list[n].rig })); })())));
}
const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; }, seed = (s) => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h; };

export class Being {
  constructor(st, agent, { lod = "lo", roof = false } = {}) { const L = (this.look = lookOf(agent)), S = shelf(st); this.st = st; this.mesh = dress[L.body] ? this.dress(st, S, L, lod) : S[L.body + "/" + lod]; this.a = new Actor(this.mesh, L.body, seed(agent.id)); this.a.look = L; this.fit(L); this.row = st.row(); this.crew = new Crew(roof); this.mini = heads(st, S["mini/" + lod], L.crown, L.eyes); this.wide = 3.2; this.seat = [-.6, -1.6, 0]; this.dirty = true; this.first = true; }
  /** A stock body with only its own crown, eyes and thing. */
  dress(st, S, L, lod) { const src = S[L.body + "/" + lod], key = [L.body, L.crown, L.eyes, L.thing, lod].join(); if (!S[key]) { S[key] = Object.assign(sift(st, src, (p) => !p.tag || [L.crown, "eye" + L.eyes, L.thing, "dish"].includes(p.tag)), { rig: src.info.rig }); for (const p of S[key].parts) if (/^eye/.test(p.tag)) p.tag = "eye"; } return S[key]; }
  /** As large as its room allows; a floating one hovers just over the floor, a hanging one starts at the ceiling. */
  fit(L) { const k = KIND[L.body] || {}, [x0, x1, y0, y1] = this.mesh.rig?.box || [-1, 1, 0, 2.4], s = k.size || Math.min(2.48 / (y1 - (k.float || k.flip ? y0 : 0)), 2.62 / (x1 - x0)); this.size = s * (L.size || 1); this.lift = k.flip ? -y1 : k.float ? -y0 : 0; this.base = k.flip ? 2.73 : k.float ? .10 : 0; this.half = (x1 - x0) / 2; this.mid = L.body === "darksaddler" ? 0 : -(x0 + x1) / 2; }
  free() { this.st.free(this.row); if (this.row2 != null) this.st.free(this.row2); }
  set({ state = "rest", call = false, workers = [] } = {}) { this.a.set(state === "work" && call ? "call" : state, this.first); this.crew.place(this.seat, this.wide); this.crew.set(workers, this.first); this.a.out = this.crew.out; this.first = false; this.dirty = true; }
  step(dt) { const a = this.a.step(dt), c = this.crew.step(dt, this.a), d = this.dirty; this.a.out = this.crew.out; if (a || c || d) this.fresh = true; this.dirty = false; return a || c || d; }
  at(R, s) { if (!this.crew.roof) { const m = Math.max(0, this.wide / 2 - .05 - this.half * this.size); s = [Math.min(m, Math.max(-m, s[0])), s[1], s[2]]; } const c = Math.cos(s[2] || 0) * this.size, n = Math.sin(s[2] || 0) * this.size; return mul(R, [c, 0, -n, 0, 0, this.size, 0, 0, n, 0, c, 0, s[0] + this.mid * c, this.base + this.lift * this.size, s[1] - this.mid * n, 1]); }
  balls(R, seat = this.seat) { const b = this.crew.balls(), o = this.a.balls(this.at(R, seat)), k = Math.hypot(R[0], R[1], R[2]); for (let i = 0; i < b.length; i += 4) o.push(R[0] * b[i] + R[4] * b[i + 1] + R[8] * b[i + 2] + R[12], R[1] * b[i] + R[5] * b[i + 1] + R[9] * b[i + 2] + R[13], R[2] * b[i] + R[6] * b[i + 1] + R[10] * b[i + 2] + R[14], b[i + 3] * k); return o; }
  /** Put this frame's plates in the texture; call it before stage.begin(). */
  write() { if (!this.fresh) return; this.fresh = false; this.a.write(this.st, this.row); if (this.crew.h.length) { this.row2 ??= this.st.row(); this.crew.place(this.seat, this.wide); this.crew.write(this.st, this.row2, this.mini); } }
  draw(R, seat = this.seat, o = {}) { this.st.draw(this.mesh, (this.M = this.at(R, seat)), { row: this.row, tint: this.stone(), wide: 1.1, ...o }); if (this.crew.h.length && this.row2 != null) this.st.draw(this.mini, R, { row: this.row2, tint: this.look.tint || this.mesh.tint, wide: 1.1, count: this.mini.per * Math.max(...this.crew.h.map((_, i) => i + 1)), ...o }); }
  /** Its colour; paler while it rests, so that it stands out in the dark. */
  stone() { const k = 1 + .9 * (1 - this.a.p.eye); return (this.look.tint || this.mesh.tint).map((v) => v * k); }
  /** The shine round lamps; after everything solid. col = the lamp's colour, k = size on screen. */
  glow(R, col = [.55, .70, .9], k = 1) { const at = (M, p) => [M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12], M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13], M[2] * p[0] + M[6] * p[1] + M[10] * p[2] + M[14]], p = this.a.p, e = p.eye * (1 - p.brow * .9); if (e > .05) this.st.halo(at(this.M, this.a.lamp), .10 * k, col, .40 * e); if (this.crew.h.length) for (const q of this.crew.eyes || []) this.st.halo(at(R, q), .075 * k, [.55, .70, .9], .42); }
}
