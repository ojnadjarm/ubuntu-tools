// The live Office: the building, everyone in it, and only as much drawing as something moves. js/office.js gives it the place, the people and the words.
import { Stage, M4 } from "./stage.js";
import { build, things, HIGH } from "./house.js";
import { Being, load, bodyOf } from "./cast/cast.js";

const { min, max, exp, abs, ceil, floor, sin, cos, PI, hypot } = Math, slim = matchMedia("(max-width:899px)"), KEY = [-.755, .41, .51], RIM = [.67, .26, -.69];
const slow = (a, to, k) => (abs(to - a) < .004 ? to : a + (to - a) * k), mix = (a, b, k) => a + (b - a) * k, times = (v, n) => v.map((x) => x * n);
const turn = (R, k, v) => [0, 1, 2].map((i) => (R[i * 4] * v[0] + R[i * 4 + 1] * v[1] + R[i * 4 + 2] * v[2]) / k);       // a direction in the world, as a room sees it
const LAMP = [-.62, .46, .64], unit = (v) => times(v, 1 / hypot(...v));                                         // the lamp of a lit room, to the left in front of its creature
const LIT = { work: [1, 0, 0], rest: [0, 0, 0], away: [0, 0, 1], need: [0, 1, 0] };

/** Is there a card in this screen that can do it, and does he want movement? */
export const able = () => !matchMedia("(prefers-reduced-motion:reduce)").matches && !!document.createElement("canvas").getContext("webgl2");

export class Live {
  static async open(failed) { const l = new Live(); l.failed = (e) => { console.warn(e); l.house = null; failed(); }; l.canvas = document.createElement("canvas"); l.canvas.className = "live"; l.canvas.live = l; l.st = new Stage(l.canvas); l.canvas.addEventListener("webglcontextlost", () => l.failed("the card let go")); new IntersectionObserver(([e]) => { l.out = !e.isIntersecting; l.wake(); }).observe(l.canvas); l.T = await things(); return l; }
  constructor() {
    this.house = null; this.rooms = []; this.people = null; this.dirty = new Set(); this.last = 0; this.on = false; this.shapes = {}; this.seen = { frames: 0, ms: 0, px: 0 };
    this.out = false; document.addEventListener("visibilitychange", () => this.wake());
  }
  /** Where everything stands on the page in this view. */
  shape(name, view) { const key = name + JSON.stringify(view); if (this.shapes[name]?.key !== key) { const b = build(view, this.T); this.shapes[name] = { key, b, shape: { ...b.shape, base: key } }; } return this.shapes[name].shape; }
  /** Shows a view; fades in once its light is worked out. */
  enter(name) {
    const { b } = this.shapes[name]; if (this.house?.name === name && this.house.mid === b.mid) return;
    this.st.gone(this.house); this.house = this.st.building(b); this.house.name = name; this.canvas.classList.remove("on");
    const old = Object.fromEntries(this.rooms.map((r) => [r.id, r]));
    for (const r of this.rooms) r.being?.free(); this.rooms = b.rooms.map((r) => ({ ...r, inv: M4.inv(r.R), lit: null, moving: true, was: old[r.id]?.lit }));
    for (const p of b.mesh.parts) if (p.room != null) (this.rooms[p.room].parts ||= []).push(p);
    for (const p of b.mesh.parts) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (let i = p.v0; i < p.v1; i += 1) { const [x, y] = b.page([b.mesh.P[i * 3], b.mesh.P[i * 3 + 1], b.mesh.P[i * 3 + 2]]); if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } p.box = p.ground ? [-1e9, -1e9, 1e9, 1e9] : [x0, y0, x1, y1]; }
    for (const r of this.rooms) {
      const d = r.wide / 2, X = r.roof ? d : d + .2, all = [-X, X].flatMap((x) => [-.35, r.roof ? 2.9 : HIGH + .2].flatMap((y) => [r.roof ? -1.4 : 0, r.roof ? 1.4 : 2.5].map((z) => [x, y, z]))), px = all.map((q) => b.page([0, 1, 2].map((i) => r.R[12 + i] + r.R[i] * q[0] + r.R[4 + i] * q[1] + r.R[8 + i] * q[2]))), box = (l) => [min(...l.map((q) => q[0])) - 4, min(...l.map((q) => q[1])) - 4, max(...l.map((q) => q[0])) + 4, max(...l.map((q) => q[1])) + 4];
      r.far = box(px); r.near = box([...b.shape.rooms[r.id].room, ...(r.roof ? px : [])]);
    }
    this.fill(); this.dirty.add("all"); this.wake();
  }
  /** Who is there now, by id. */
  set(people) { this.people = people; this.fill(); this.wake(); }
  fill() { return this.fill_().catch((e) => this.failed(e)); }
  async fill_() {
    if (!this.people) return;
    const lod = this.house?.name === "whole" ? "lo" : "hi", want = new Set();
    for (const r of this.rooms) {
      const p = this.people[r.id], state = p ? p.state : "away", hands = p ? p.workers.length : 0, call = !!p?.call;
      if (!r.lit) r.lit = r.was ? [...r.was] : [...LIT[state]];
      if (r.state !== state || r.hands !== hands || r.call !== call) { Object.assign(r, { state, hands, call, moving: true }); this.dirty.add(r); }
      r.person = p; if (p) want.add(r);
    }
    const names = [...new Set([...want].map((r) => bodyOf(r.person)))]; await load(this.st, names, lod);
    for (const r of want) { if (!this.rooms.includes(r) || !r.person) continue; if (!r.being) { r.being = new Being(this.st, r.person, { lod, roof: !!r.roof }); r.being.wide = r.wide - (r.edge && r.edge === (r.seat[0] <= 0 ? 1 : -1) ? 1.5 : 0); r.being.seat = this.home(r); } r.being.set({ state: r.person.state, call: !!r.person.call, workers: r.person.workers }); r.moving = true; }
    this.wake();
  }
  /** The part [x0, y0, x1, y1] of the picture that is on the screen, at s page pixels a unit. */
  place([x0, y0, x1, y1], s) {
    const b = this.house, d = min(devicePixelRatio, 2), w = max(8, ceil((x1 - x0) * s * d)), h = max(8, ceil((y1 - y0) * s * d)), key = [x0, y0, x1, y1, s].map((v) => v.toFixed(2)) + b.name; if (this.placed === key) return; this.placed = key;
    Object.assign(this.canvas.style, { left: x0 * s + "px", top: y0 * s + "px", width: (x1 - x0) * s + "px", height: (y1 - y0) * s + "px" }); if (this.st.size(w, h)) this.canvas.classList.remove("on");
    const c = b.cam, W = w / s / d, H = h / s / d, P = new Float32Array(16); P[0] = 2 * c.f / W; P[5] = 2 * c.f / H; P[8] = 1 - 2 * (c.cx - x0) / W; P[9] = 2 * (c.cy - y0) / H - 1; P[10] = (c.far + c.near) / (c.near - c.far); P[11] = -1; P[14] = 2 * c.far * c.near / (c.near - c.far);
    this.view = { VP: M4.mul(P, M4.look(c.eye, c.aim)), eye: c.eye, k: s * d, x0, y0, page: [x0 / b.shape.w, y0 / b.shape.w, 1 / (s * d * b.shape.w), b.shape.w / b.shape.h], mask: b.name.startsWith("phone") || slim.matches ? [.001, .09, .16] : [.14, .08, .12] };
    for (const r of this.rooms) { r.VP = M4.mul(this.view.VP, new Float32Array(r.R)); r.eye = [0, 1, 2].map((i) => r.inv[i] * c.eye[0] + r.inv[4 + i] * c.eye[1] + r.inv[8 + i] * c.eye[2] + r.inv[12 + i]); r.sun = turn(r.R, r.k, KEY); r.back = turn(r.R, r.k, RIM); r.shine = 2.2 * r.k * b.shape.px / W; }
    this.dirty.add("all"); this.wake();
  }

  /** The whole building, small, for the way back to it. */
  small() { const { box } = this.house.shape, { k, x0, y0 } = this.view, c = document.createElement("canvas"), at = [box[0] - 80 - x0, box[1] - 20 - y0, box[2] - box[0] + 160, box[3] - box[1] + 40].map((v) => v * k); c.width = 360; c.height = 360 * at[3] / at[2]; this.st.show(); c.getContext("2d").drawImage(this.canvas, ...at, 0, 0, c.width, c.height); return c.toDataURL("image/webp", .85); }
  /** The picture as it is now, to fade away while the next one opens. */
  still() { const c = document.createElement("canvas"), q = this.canvas; c.width = q.width; c.height = q.height; c.className = "live on"; c.style.cssText = q.style.cssText; if (this.st.keep) { this.st.show(); c.getContext("2d").drawImage(q, 0, 0); } return c; }

  // the clock: runs only while something moves and he looks

  wake() { if (!this.on && !document.hidden && !this.out && this.house && this.view) { this.on = true; this.last = 0; requestAnimationFrame((t) => this.tick(t)); } }
  tick(t) {
    if (document.hidden || this.out || !this.canvas.isConnected) { this.on = false; return; }
    const next = () => requestAnimationFrame((q) => this.tick(q)), cap = slim.matches ? 24 : 30;
    if (this.last && t - this.last < 1000 / cap - 5) return next();
    const dt = this.last ? min(.1, (t - this.last) / 1000) : 1 / cap; this.last = t; const t0 = performance.now(), more = this.frame(dt); this.seen.frames++; this.seen.ms += performance.now() - t0;
    if (more) next(); else this.on = false;
  }
  /** One step of time; true while there is more to come. */
  frame(dt) {
    const h = this.house, st = this.st; let more = false; if (!h) return false;
    if (h.steps.length) { st.light_(h, 12); if (h.steps.length) return true; this.dirty.add("all"); }
    const k = 1 - exp(-dt * 3.4);
    for (const r of this.rooms) {
      const to = LIT[r.state] || LIT.away, was = r.lit; let go = false; r.lit = was.map((v, i) => slow(v, to[i], k)); if (r.lit.some((v, i) => v !== was[i])) go = true;
      if (r.being && (r.moving || go)) { r.moving = r.being.step(dt); if (r.moving) go = true; else this.dirty.add(r); }
      if (go) { this.dirty.add(r); more = true; }
    }
    if (this.dirty.size) this.paint();
    if (!this.canvas.classList.contains("on") && this.rooms.every((r) => !r.person || r.being)) this.canvas.classList.add("on");
    return more;
  }
  paint() {
    const st = this.st, { k, x0, y0 } = this.view, { w, h } = st.keep, all = this.dirty.has("all"), cut = (b) => { const x = max(0, floor((b[0] - x0) * k)), y = max(0, floor((b[1] - y0) * k)); return [x, y, min(w, ceil((b[2] - x0) * k)) - x, min(h, ceil((b[3] - y0) * k)) - y]; };
    this.view.asks = this.rooms.filter((r) => r.lit[1] > .01 && !r.roof).slice(0, 6).flatMap((r) => { const z = 1.1, y = -.9; return [0, 1, 2].map((i) => r.R[12 + i] + r.R[4 + i] * y + r.R[8 + i] * z).concat(r.lit[1]); });
    const boxes = all ? [[0, 0, w, h]] : [...this.dirty].map((r) => cut(r.lit[1] > 0 || r.asked ? r.far : r.near)).filter((b) => b[2] > 0 && b[3] > 0); for (const r of this.dirty) if (r !== "all") r.asked = r.lit[1] > 0; this.dirty.clear();
    for (const r of this.rooms) { r.now = null; r.being?.write(); } st.upload(); for (const b of boxes) { this.seen.px += b[2] * b[3]; st.paint(b, (r) => this.draw(r)); } st.show();
  }
  draw([X, Y, W, H]) {
    const { st, house, view } = this, { k, x0, y0 } = view, hit = (b) => (b[0] - x0) * k < X + W && (b[2] - x0) * k > X && (b[1] - y0) * k < Y + H && (b[3] - y0) * k > Y, here = this.rooms.filter((r) => hit(r.lit[1] > 0 ? r.far : r.near));
    for (const p of house.parts) if (p.room == null && hit(p.box)) { const roof = p.row === house.shape.rows.length && this.rooms.at(-1); st.piece(house, p, view, roof ? this.inside(roof) : {}); }
    for (const r of here) for (const p of r.parts || []) {
      const [w, ask, away] = r.lit; if (p.only === "ask" ? ask < .01 : p.only === "away" ? away < .01 : false) continue;
      st.piece(house, p, view, { ...this.inside(r), push: p.push && times(p.push, 1 - ask), lid: p.top ? [(1 - away) * house.open, p.top] : null });
    }
    for (const r of here) if (r.being && r.lit[2] < .99) {
      const [w, ask] = r.lit, g = times, L = { key: g([1.75, 1.98, 2.25], 1.1 + 2.7 * w + 2.6 * ask), rim: g([2.6, 3, 3.5], 2.5 + .35 * w - .75 * ask), top: g([1.25, 1.42, 1.6], 1.1 * w + .03), fill: g([.2, .26, .33], 1.1 + .5 * w), ask: [0, .62 * ask, .74 * ask], own: max(w, ask), askAt: [0, .5, r.roof ? .3 : -.3], lamp: g([mix(1.75, .1, ask), mix(1.95, 1.5, ask), mix(2.2, 1.75, ask)], 1), edge: g([.42, .52, .66], (house.name === "whole" ? .85 : .42) * (1 - max(w, ask))) };
      if (r.roof) Object.assign(L, { key: g([1.75, 1.98, 2.25], 3.4), rim: g([2.6, 3, 3.5], 3.6), top: g([1.25, 1.42, 1.6], .3 + .5 * w), fill: g([.2, .26, .33], .8), edge: [0, 0, 0] });
      st.stand({ VP: r.VP, eye: r.eye, sun: r.roof ? r.sun : unit(r.sun.map((v, i) => mix(v, LAMP[i], max(w, ask)))), rim: r.back, box: r.roof ? [0, 0, 0] : [r.wide, HIGH, 3], light: L }); r.being.draw(IDENT, this.seat(r)); r.being.glow(IDENT, [mix(.55, 0, ask), mix(.70, .75, ask), .9], r.shine);
    }
  }
  home(r) { const e = r.edge && r.edge === (r.seat[0] <= 0 ? -1 : 1) ? -.28 * r.edge : 0; return [r.seat[0] <= 0 ? min(0, r.seat[0] + e) : max(.01, r.seat[0] + e), r.seat[1], r.roof ? 0 : r.seat[0] < -.2 ? .30 : .12]; }
  seat(r) { const h = this.home(r), a = r.lit[1], k = a * a * (3 - 2 * a); return [mix(h[0], r.out[0] - (r.hands && !r.roof ? (h[0] <= 0 ? .5 : -.5) : 0), k), mix(h[1], r.out[1], k), mix(h[2], 0, k)]; }
  /** What the building must know of a room to light it. */
  inside(r) { return r.now ||= { inv: r.inv, room: [r.wide, r.roof ? 0 : HIGH, r.roof ? 0 : .33 / r.k, r.k], state: [r.lit[0], r.lit[1], 0, r.row != null && this.house.name === "whole" ? .10 : .26], sun: r.sun, balls: r.being && r.lit[2] < .9 ? r.being.balls(IDENT, this.seat(r)) : [] }; }
}
const IDENT = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
