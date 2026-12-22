// cast.mjs <cast.json> <out>: the dashboard's own creatures, posed, as <out>.bin (floats) and <out>.json (where each one is), for Blender.
import fs from "node:fs"; import { registerHooks } from "node:module";
// a still picture shows every facet: the same bodies with finer curves, without the glow ring they stand on, eyes and lamps in the building's white
const FINE = {
  "geo.js": [["sphere(20, 12)", "sphere(56, 32)"], ["sphere(10, 6)", "sphere(28, 18)"], ["arc(5, 0, Math.PI / 2, 1, 0), 14", "arc(12, 0, Math.PI / 2, 1, 0), 40"], ["cyl(0, 1, 1, 10)", "cyl(0, 1, 1, 32)"],
    ["arc(3, 0, Math.PI / 2, r, len / 2), ...arc(3, Math.PI / 2, Math.PI, r, -len / 2)], seg)", "arc(8, 0, Math.PI / 2, r, len / 2), ...arc(8, Math.PI / 2, Math.PI, r, -len / 2)], 24)"],
    ["return memo(`cyl", "if (n > 4) n = 48; return memo(`cyl"], ["return memo(`tor", "rs = 14; ts = Math.max(ts, 48); return memo(`tor"]],
  "body.js": [["MINT = [0.3, 1, 0.63]", "MINT = [0.80, 0.90, 1]"], [/add\(root, torus\(0\.62.*\n/, "\n"], ["pose: R.pose, update }", "pose: R.pose, update, parts: { hip, head, arms, eyes, dots, bang, zz } }"]],
  "ceo.js": [["MINT = [0.3, 1, 0.63]", "MINT = [0.80, 0.90, 1]"], [/add\(root, torus\(0\.76.*\n.*\n/, "\n"]],
};
registerHooks({ load(url, ctx, next) {
  const r = next(url, ctx), fine = url.includes("/gl/familiars/") && FINE[url.split("/").pop()];
  if (!fine) return r;
  let s = String(r.source);
  for (const [a, b] of fine) { const t = s.replace(a, () => b); if (t === s) throw new Error(`cast: ${a} is no longer in ${url}`); s = t; }
  return { ...r, source: s };
} });
const { genome } = await import("../../static/next/js/familiars/genome.js"), { build } = await import("../../static/next/js/gl/familiars/body.js");
const { build: ceo } = await import("../../static/next/js/gl/familiars/ceo.js"), { IDENT } = await import("../../static/next/js/gl/familiars/geo.js");
const REST = { working: 0, idle: 0, talking: 0, error: 0, sleep: 0 }, [, , src, out] = process.argv, parts = [], index = {};
let at = 0;
const push = (a) => { parts.push(Buffer.from(a.buffer, a.byteOffset, a.byteLength)); const o = at; at += a.length; return o; };
function dump(name, b, sat, dim, desk) {
  const M = new Float32Array(16 * b.bones); b.pose(M, IDENT);
  const { position: P, aCol, aShade, aP, index: I } = b.mesh, n = P.length / 3, v = new Float32Array(n * 3), c = new Float32Array(n * 3), e = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const o = Math.round(aP[i * 4]) * 16, col = [0, 1, 2].map((k) => aCol[i * 3 + k]), l = col[0] * .3 + col[1] * .59 + col[2] * .11;
    for (let k = 0; k < 3; k++) { v[i * 3 + k] = M[o + k] * P[i * 3] + M[o + 4 + k] * P[i * 3 + 1] + M[o + 8 + k] * P[i * 3 + 2] + M[o + 12 + k]; c[i * 3 + k] = (l + (col[k] - l) * sat) * dim; }
    const same = col.every((x, k) => x === aShade[i * 3 + k]);
    e[i] = aP[i * 4 + 3] === 2 ? 2 : aP[i * 4 + 2] > 0 || (same && aP[i * 4 + 1] === 0 && aP[i * 4 + 3] === 0) ? 1 : 0;
  }
  index[name] = { v: push(v), c: push(c), e: push(e), f: push(new Uint32Array(I)), n, m: I.length / 3, desk };
}
for (const [name, { id, role, pose, t = 1, arms, head, eyes }] of Object.entries(JSON.parse(fs.readFileSync(src)))) {
  if (role === "ceo") {
    const b = ceo({ phase: .4 }), live = { motes: [[1, 88], [2, 318], [3, 44], [4, 206]].map(([i, h]) => ({ id: i, hue: h })), lamp: "ok" };
    for (let k = 0; k < 270; k++) b.update(5.533 - (270 - k) / 30, { ...REST, [pose]: 1 }, live);
    dump(name, b, .95, .78); continue;
  }
  const G = genome(id, role), b = build(G), p = b.parts;
  b.update(t, { ...REST, [pose]: 1 });
  if (arms) p.arms.forEach((a, i) => a.r.splice(0, 3, ...arms[i])); if (head) p.head.r.splice(0, 3, ...head);
  if (eyes) p.eyes.forEach((e) => { e.e.s[1] = 1; e.brow.vis = false; e.pupil.p[0] = eyes[0] * .1; e.pupil.p[1] = eyes[1] * .1; });
  p.bang.vis = p.zz.vis = false; p.dots.forEach((d) => (d.vis = false));
  dump(name, b, [172, 192].includes(G.hue) ? .4 : 1, pose === "sleep" ? .72 : 1, pose === "working");
}
fs.writeFileSync(out + ".bin", Buffer.concat(parts)); fs.writeFileSync(out + ".json", JSON.stringify(index));
