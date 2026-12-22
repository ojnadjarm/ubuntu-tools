// The helpers: heads cut from their boss. One slides out of it, lifts the stack in the front corner and opens its eye; done, it closes and goes back in.
import { ease, mix, qx, qy, qm } from "./rig.js";
const { sin, max, min, abs, exp, floor, random } = Math, TALL = .60, MOST = 8, made = new WeakMap();

/** Some plates of a cut model, a few times over, as a mesh of its own. */
export function sift(st, { buf, info }, keep, times = 1) {
  const id = []; let n = 0; keep = info.parts.map(keep); keep.forEach((k, i) => (id[i] = k ? n++ : -1));
  const V = new Uint8Array(buf, 0, info.verts * 16), D = new DataView(buf), I = info.wide ? new Uint32Array(buf, info.verts * 16) : new Uint16Array(buf, info.verts * 16), map = new Int32Array(info.verts).fill(-1), vs = []; for (let i = 0; i < info.verts; i++) if (keep[D.getUint16(i * 16 + 6, true)]) { map[i] = vs.length; vs.push(i); }
  const ix = []; for (let i = 0; i < I.length; i += 3) if (map[I[i]] >= 0) ix.push(map[I[i]], map[I[i + 1]], map[I[i + 2]]);
  const nv = vs.length, wide = nv * times > 65535, out = new ArrayBuffer(nv * times * 16 + ix.length * times * (wide ? 4 : 2)), O = new Uint8Array(out), W = new DataView(out), J = wide ? new Uint32Array(out, nv * times * 16) : new Uint16Array(out, nv * times * 16);
  for (let c = 0; c < times; c++) { vs.forEach((v, i) => { const at = (c * nv + i) * 16; O.set(V.subarray(v * 16, v * 16 + 16), at); W.setUint16(at + 6, id[D.getUint16(v * 16 + 6, true)] + c * n, true); }); ix.forEach((v, i) => (J[c * ix.length + i] = v + c * nv)); }
  return { ...st.mesh(out, { ...info, verts: nv * times, idx: ix.length * times, wide, parts: info.parts.filter((_, i) => keep[i]).map((p) => ({ ...p })) }), n, per: ix.length };
}
/** The helper of a boss with this crown and this many eyes, eight times in one mesh. */
export function heads(st, src, crown, eyes) { const key = crown + eyes + src.lod; let all = made.get(st); if (!all) made.set(st, (all = {})); return (all[key] ||= sift(st, src, (p) => !p.tag || ["jaw", "cheek", "brow", "cap", crown, "eye" + eyes].includes(p.tag), MOST)); }

export class Crew {
  constructor(roof) { this.roof = roof; this.h = []; this.cols = [[], []]; this.t = 0; }
  /** The workers of now, as the page gets them: new ones come out, missing ones go home. */
  set(list, at) {
    const keys = list.map((w, i) => (w.name || "") + "|" + (w.since || "") + "|" + (w.job || i)); for (const h of this.h) if (!keys.includes(h.key)) h.go = true;
    for (const key of keys) if (!this.h.some((h) => h.key === key && !h.go)) { const c = this.cols, live = (k) => c[k].filter((h) => !h.go).length; if (live(0) + live(1) >= MOST) break; const k = this.roof ? +(live(1) < live(0)) : live(0) < 3 ? 0 : live(1) < 3 ? 1 : live(0) < 4 ? 0 : 1, h = { key, k, u: at ? 1 : -this.h.filter((x) => x.u < .4 && !x.go).length * .35, y: 0, o: at ? 1 : 0, yaw: 0, to: 0, next: random() * 2, blink: 2 + random() * 3, seed: random() * 9, go: false }; this.h.push(h); if (at) c[k].push(h); else c[k].unshift(h); }
    if (at) for (const c of this.cols) c.forEach((h, i) => (h.y = i)); this.still = false;
  }
  get out() { return this.h.filter((h) => !h.go).length; }
  step(dt, boss) {
    if (!this.h.length) return false; dt = min(dt, .05); this.t += dt;
    for (const h of this.h) {
      const was = h.u; if (h.go) { h.o = max(0, h.o - dt * 3.2); if (h.o < .1) h.u -= dt / 1.25; } else { h.u = min(1, h.u + dt / 1.45); if (h.u >= 1) h.o = min(1, h.o + dt * 2.6); } if ((was <= .02 && h.u > .02) || (h.go && was > .12 && h.u <= .12)) boss.thud(h.go ? .9 : .6);
      h.next -= dt; if (h.next < 0) { h.next = .7 + random() * 2.4; h.to = (random() - .5) * 1.5; } h.yaw += (h.to * h.o - h.yaw) * (1 - exp(-dt * 9)); h.blink -= dt; if (h.blink < -.16) h.blink = 1.5 + random() * 4;
    }
    for (const c of this.cols) { let n = 0; for (const h of c) { h.y += ((h.u > .55 ? n : 0) - h.y) * (1 - exp(-dt * 11)); if (h.u > .55) n++; } }
    if (this.h.some((h) => h.go && h.u <= 0)) { this.h = this.h.filter((h) => !(h.go && h.u <= 0)); this.cols = this.cols.map((c) => c.filter((h) => !(h.go && h.u <= 0))); } return true;
  }
  /** Where the stacks stand: in the free front corner beside the boss, or along the roof. */
  place(seat, wide) { this.seat = seat; const s = seat[0] <= 0 ? 1 : -1; this.sc = this.roof ? 1.30 : .94; this.X = this.roof ? [1, -1] : [s * (wide / 2 - .36), s * (wide / 2 - .96)]; this.z = this.roof ? .12 : -.56; this.lane = this.roof ? .62 : -1.16; }
  spot(h) {
    const c = this.cols[h.k], u = ease(0, .62, h.u), v = ease(.62, 1, h.u), { seat, sc } = this; let x = this.X[h.k], y = h.y * TALL * sc, z = this.z; if (this.roof) { x *= 1.62 + h.y * 1.02; y = 0; }
    if (h.u >= 1) return [x, y, z]; const y0 = .16; return [mix(seat[0], x, u), mix(y0, 0, u) + y * v, mix(mix(seat[1], this.lane, ease(0, .35, h.u)), z, v)];
  }
  write(st, row, mesh) {
    const { sc, t } = this, P = mesh.parts, n = mesh.n; this.eyes = [];
    for (let k = 0; k < MOST; k++) {
      const h = this.h[k]; if (!h || h.u <= 0) { for (let i = 0; i < n; i++) st.plate(row, k * n + i, [0, -9, 0], [0, 0, 0, 1], P[i].p, [0, 0, 0, 0], 0); continue; }
      const c = this.cols[h.k], top = this.roof || c[c.length - 1] === h, at = this.spot(h), g = min(1, h.u * 6), lid = h.blink < 0 ? .06 : 0, nod = .012 * sin(t * 6 + h.seed) * h.o, shut = (1 - h.o) * .115; h.top = (h.top ?? +top) + (top - (h.top ?? +top)) * .12;
      for (let i = 0; i < n; i++) {
        const { p, tag } = P[i], up = tag === "brow" ? -shut - lid + nod : tag === "cap" || p[1] > .55 ? -shut + nod * .5 : 0, a = h.yaw * (tag === "jaw" ? .35 : tag === "cheek" ? .7 : tag === "cap" ? 1.15 : 1), q = qy(a), crown = p[1] > .55 && tag !== "cap", s = (crown ? h.top * h.o : 1) * g * sc, X = p[0] * Math.cos(a) + p[2] * sin(a), Z = -p[0] * sin(a) + p[2] * Math.cos(a), eye = tag?.startsWith("eye");
        const to = [at[0] + X * sc, at[1] + (p[1] + up) * sc, at[2] + Z * sc]; st.plate(row, k * n + i, [to[0] - p[0], to[1] - p[1], to[2] - p[2]], q, p, [eye ? 1.12 * h.o * (lid ? .3 : 1) : 1, 1, 0, 0], eye && h.o < .2 ? 0 : s);
      }
      if (h.o > .5) this.eyes.push([at[0] + .24 * sin(h.yaw) * sc, at[1] + .305 * sc, at[2] + .27 * sc]);
    }
  }
  balls() { return this.roof ? [] : this.cols.map((c, k) => { const n = c.filter((h) => h.u > .7).length; return n ? [this.X[k], .3 * this.sc, this.z, .30 * this.sc] : null; }).filter(Boolean).flat(); }
}
