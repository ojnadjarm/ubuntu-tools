// The map: one dot for each thing remembered, gathered by project, bigger when his word is newer; a line is a word two of them share.
const GA = Math.PI * (3 - Math.sqrt(5)), FILL = .2;
let net = null, L = null, hot = null, open = () => {}, tip = () => {};
const canvas = document.getElementById("net");
export const title = (d) => (d === "core" ? "You" : d);

function layout(w, h) {
  const D = new Map();
  for (const p of net.places) { const d = D.get(p.domain) || { name: p.domain, n: 0, places: new Set(), shut: 0 }; if (p.private) d.shut++; else { d.places.add(p.place); d.n += p.n; } D.set(p.domain, d); }
  const doms = [...D.values()].sort((a, b) => (b.name === "core") - (a.name === "core") || b.n - a.n), pad = 8, label = 24;
  const s = Math.sqrt(FILL * w * h / (Math.PI * (net.memories.length + doms.length * 3)));
  doms.forEach((d, i) => {
    d.r = s * Math.sqrt(d.n + 3);
    const k = Math.sqrt(i / doms.length), a = i * GA + .6;
    d.x = w / 2 + k * Math.cos(a) * (w / 2 - pad - d.r); d.y = h / 2 + k * Math.sin(a) * (h / 2 - pad - d.r - label);
  });
  for (let it = 0, moved = true; it < 400 && moved; it++) {
    moved = false;
    for (let i = 0; i < doms.length; i++) for (let j = i + 1; j < doms.length; j++) {
      const a = doms[i], b = doms[j], dx = b.x - a.x || .01, dy = b.y - a.y, far = Math.hypot(dx, dy), need = a.r + b.r + label;
      if (far >= need) continue;
      const k = (need - far) / far / 2; a.x -= dx * k; a.y -= dy * k; b.x += dx * k; b.y += dy * k; moved = true;
    }
    for (const d of doms) { d.x = Math.min(Math.max(d.x, pad + d.r), w - pad - d.r); d.y = Math.min(Math.max(d.y, pad + d.r + label), h - pad - d.r); }
  }
  const stars = new Map(), ws = net.memories.map((m) => m[2]), lo = Math.min(...ws), hi = Math.max(...ws, lo + 1e-6);
  for (const d of doms) {
    const own = net.memories.filter((m) => d.places.has(m[1])).sort((a, b) => b[2] - a[2]);
    own.forEach((m, j) => { const r = d.r * Math.sqrt((j + .4) / (own.length + .6)), t = j * GA; stars.set(m[0], { id: m[0], place: m[1], x: d.x + r * Math.cos(t), y: d.y + r * Math.sin(t), v: (m[2] - lo) / (hi - lo), dom: d }); });
  }
  const words = new Map();
  for (const [a, b] of net.links) { const m = stars.get(b.slice(2)); if (m) (words.get(a) || words.set(a, []).get(a)).push(m); }
  return { doms, stars, words };
}

function draw() {
  const w = canvas.clientWidth, h = canvas.clientHeight, dpr = devicePixelRatio || 1;
  if (!net || !w || !h) return;
  if (!L || L.w !== w || L.h !== h) L = Object.assign(layout(w, h), { w, h });
  canvas.width = w * dpr; canvas.height = h * dpr;
  const g = canvas.getContext("2d"), u = Math.max(1, Math.min(1.6, w / 900));
  g.scale(dpr, dpr);
  const line = (a, b) => { g.beginPath(); g.moveTo(a.x, a.y); g.quadraticCurveTo((a.x + b.x) / 2 + (L.w / 2 - (a.x + b.x) / 2) * .25, (a.y + b.y) / 2 + (L.h / 2 - (a.y + b.y) / 2) * .25, b.x, b.y); g.stroke(); };
  g.strokeStyle = "#8fb4d8"; g.lineWidth = .6; g.globalAlpha = hot ? .03 : .07;
  for (const ms of L.words.values()) for (let i = 1; i < ms.length; i++) if (ms[i].dom !== ms[i - 1].dom) line(ms[i - 1], ms[i]);
  const lit = new Set();
  if (hot) {
    g.strokeStyle = "#dfe9f5"; g.globalAlpha = .4; g.lineWidth = 1;
    for (const ms of L.words.values()) if (ms.includes(hot)) for (const m of ms) if (m !== hot) { lit.add(m); line(hot, m); }
  }
  g.globalAlpha = 1;
  for (const s of L.stars.values()) {
    const on = s === hot || lit.has(s), c = 70 + 95 * s.v;
    g.fillStyle = on ? "#eef3f8" : `rgb(${c},${c + 12},${c + 24})`;
    g.beginPath(); g.arc(s.x, s.y, (1.7 + 2.6 * s.v) * (w < 600 ? .75 : u) + (s === hot ? 2 : 0), 0, 7); g.fill();
  }
  g.font = `${Math.max(12, 15 * Math.min(1.1, w / 1200))}px Num, Hubot, sans-serif`; g.textAlign = "center";
  const taken = [], bright = [...L.stars.values()].filter((s) => s.v > .4);
  for (const d of [...L.doms].sort((a, b) => (hot && b === hot.dom) - (hot && a === hot.dom))) {
    if (!d.places.size) { g.strokeStyle = "#59646f"; g.lineWidth = 1; g.beginPath(); g.arc(d.x, d.y, d.r, 0, 7); g.stroke(); }
    const name = title(d.name) + (d.places.size ? "" : ", private"), half = g.measureText(name).width / 2 + 2;
    const x = Math.min(Math.max(d.x, half), w - half);
    // above its dots, else below them where no other group starts, else no name: never on another name or on bright dots
    const low = d.y + d.r + 20, free = !L.doms.some((o) => o !== d && Math.abs(o.x - x) < half + o.r && Math.abs(o.y - o.r - low) < 34);
    const y = [d.y - d.r - 9, ...(free ? [low] : [])].find((y) => !taken.some((t) => Math.abs(t.x - x) < t.half + half + 6 && Math.abs(t.y - y) < 17)
      && !bright.some((s) => Math.abs(s.x - x) < half + 5 && s.y > y - 17 && s.y < y + 8));
    if (!y) continue;
    taken.push({ x, y, half });
    g.fillStyle = hot && hot.dom === d ? "#eef3f8" : "#98a5b2";
    g.fillText(name, x, y);
  }
}

function near(e) {
  const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  let best = null, dist = 22 * 22;
  for (const s of L ? L.stars.values() : []) { const d = (s.x - x) ** 2 + (s.y - y) ** 2; if (d < dist) { dist = d; best = s; } }
  return best;
}
canvas.onpointermove = (e) => { const s = near(e); if (s !== hot) { hot = s; tell(); draw(); } };
canvas.onpointerleave = () => { hot = null; tell(); draw(); };
canvas.onclick = (e) => { const s = near(e); if (s) open(s.place); };
new ResizeObserver(draw).observe(canvas);
document.fonts.ready.then(draw);

function tell() {
  if (!hot) return tip("");
  const words = [...L.words].filter(([, ms]) => ms.includes(hot)).map(([w]) => w.slice(2)).slice(0, 5);
  tip(`${title(hot.dom.name)}${words.length ? ", shares " + words.join(", ") : ""}`);
}

export function map(data, onOpen, onTip) {
  net = data; L = null; open = onOpen; tip = onTip;
  canvas.setAttribute("aria-label", `${data.memories.length} things remembered, by project`);
  tell(); draw();
}
