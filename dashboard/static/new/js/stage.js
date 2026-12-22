// The sphere: a still picture, one glass canvas for the disc that slides out, one for the marks. Units are pixels of the 1920 x 1080 picture.
const ART = "/static/new/art/", N = 9, R = 390, CX = 1060, CY = 540, SLIDE = 140;
const FRAME = { whole: [-400, -150, 2960, 1500], "whole-phone": [280, -360, 840, 1710] };
const BACK = [140, 120, 1360, 1130], BALL = [480, 120, 1020, 840];
const TOP = .985, BOTTOM = -.955, TILT = 11 * Math.PI / 180, FAR = 13;
const TURN = [-34, 12, 27, -14, -22, 30, 40, -30, 14];
const $ = (id) => document.getElementById(id), rad = (d) => d * Math.PI / 180;
const calm = matchMedia("(prefers-reduced-motion:reduce)");

const height = (i) => TOP + (BOTTOM - TOP) * (i + .5) / N;
function point(x, y, z) {
  const dy = y + FAR * Math.cos(TILT), dz = z - .02 - FAR * Math.sin(TILT), d = dy * Math.cos(TILT) - dz * Math.sin(TILT);
  return [CX + R * FAR * x / d, CY - R * FAR * (dy * Math.sin(TILT) + dz * Math.cos(TILT)) / d];
}
export const sliceY = (i) => point(1, 0, height(i))[1];
export const edgeX = (y) => { const e = Math.max(0, Math.abs(y - CY) - 24); return CX + Math.sqrt(Math.max(0, R * R - e * e)); };

const view = { s: 1, x: 0, y: 0, name: "" };
export const at = (x, y) => [view.x + (x - CX) * view.s, view.y + (y - CY) * view.s];
let crew = [], shown = -1, wanted = -1, t = 0, moving = 0, layers = {}, off = document.createElement("canvas");

export function place(s, x, y, phone) {
  Object.assign(view, { s, x, y });
  const name = phone ? "whole-phone" : "whole", img = $("whole"), f = FRAME[name], [l, top] = at(f[0], f[1]);
  if (view.name !== name) { view.name = name; img.onload = () => img.classList.add("on"); img.src = ART + name + ".webp"; img.className = name; }
  Object.assign(img.style, { width: f[2] * s + "px", height: f[3] * s + "px", transform: `translate(${l}px,${top}px)` });
  for (const [id, b] of [["glass", BACK], ["marks", BALL]]) {
    const c = $(id), [cl, ct] = at(b[0], b[1]), k = s * Math.min(devicePixelRatio, 2.5);
    c.width = Math.round(b[2] * k); c.height = Math.round(b[3] * k);
    Object.assign(c.style, { width: b[2] * s + "px", height: b[3] * s + "px", transform: `translate(${cl}px,${ct}px)` });
  }
  off.width = $("marks").width; off.height = $("marks").height;
  drawGlass(); drawMarks();
}

function load(i) {
  return layers[i] ||= Promise.all(["back", "disc", "above"].map((n) => {
    const im = new Image(); im.src = ART + n + i + ".webp"; return im.decode().then(() => im);
  })).then((ims) => (layers[i].ready = ims));
}

const ease = (v) => { v = Math.min(1, Math.max(0, v)); return v * v * v * (v * (v * 6 - 15) + 10); };
const lit = () => ease(t / .3), out = () => ease((t - .16) / .84);

function drawGlass() {
  const c = $("glass"), g = c.getContext("2d"), ims = layers[shown]?.ready;
  g.clearRect(0, 0, c.width, c.height);
  if (!ims || !t) return;
  const [back, disc, above] = ims, o = off.getContext("2d"), k = c.width / BACK[2];
  o.globalCompositeOperation = "source-over"; o.clearRect(0, 0, off.width, off.height);
  o.drawImage(disc, (1 - out()) * SLIDE * k, 0, off.width, off.height);
  o.globalCompositeOperation = "destination-out"; o.drawImage(above, 0, 0, off.width, off.height);
  g.globalAlpha = lit();
  g.drawImage(back, 0, 0, c.width, c.height);
  g.drawImage(off, (BALL[0] - BACK[0]) * k, (BALL[1] - BACK[1]) * k);
}

function arc(g, i, turn, dy) {
  const z = height(i), r = Math.sqrt(1 - z * z), half = .13 / r, k = $("marks").width / BALL[2];
  g.beginPath();
  for (let n = 0; n <= 12; n++) {
    const a = turn + half * (n / 6 - 1), [x, y] = point(r * Math.sin(a), -r * Math.cos(a), z);
    g.lineTo((x - BALL[0]) * k, (y - BALL[1] + dy) * k);
  }
  g.stroke();
}

function drawMarks() {
  const c = $("marks"), g = c.getContext("2d"), k = c.width / BALL[2], now = performance.now() / 1000;
  g.clearRect(0, 0, c.width, c.height); g.lineCap = "round";
  crew.forEach((p, i) => {
    g.globalAlpha = i === shown ? 1 - lit() : 1;
    const goal = p.on ? TURN[i] + (calm.matches ? 0 : 6 * Math.sin(now / 7 + i * 1.7)) : 0;
    p.turn = p.turn === undefined ? goal : p.turn + (goal - p.turn) * .1;
    const turn = rad(p.turn);
    for (const [w, dy, col] of p.on ? [[10.6, 1.6, "rgb(8 11 14/.85)"], [10, -.4, "#bcc0c4"], [7.6, -.8, "#ced1d3"]] : [[12.4, 1, "rgb(120 136 150/.22)"], [12.4, 0, "rgb(7 9 11/.97)"], [2.4, -3, "rgb(92 104 116/.3)"]]) {
      g.lineWidth = w * k; g.strokeStyle = col; arc(g, i, turn, dy);
    }
  });
}

// the slide: 1.5 s out, the same way home; the next one waits until the last is in
let last = 0;
function step(now) {
  const dt = Math.min(50, now - last); last = now;
  const goal = shown === wanted && shown >= 0 ? 1 : 0;
  t = calm.matches ? goal : goal ? Math.min(1, t + dt / 1500) : Math.max(0, t - dt / 1300);
  drawGlass(); drawMarks();
  if (t !== goal) return requestAnimationFrame(step);
  moving = 0;
  if (!goal && wanted !== shown) { shown = -1; go(); }
}
async function go() {
  if (moving) return;
  if (shown < 0 || !t) shown = wanted;
  if (shown < 0) return;
  moving = 1;
  try { await load(shown); } catch { layers[shown] = null; moving = 0; return; }
  last = performance.now(); requestAnimationFrame(step);
}

export function show(people, asking) {
  crew = people.map((p, i) => ({ on: p.on, turn: crew[i]?.turn }));
  if (asking !== wanted) { wanted = asking; go(); }
  drawMarks();
}

// the marks of those at work drift slowly, and stop when he looks away
let timer = 0;
function drift() {
  clearInterval(timer); timer = 0;
  if (!document.hidden && document.hasFocus() && !calm.matches) timer = setInterval(() => moving || drawMarks(), 80);
}
for (const e of ["focus", "blur"]) addEventListener(e, drift);
document.addEventListener("visibilitychange", drift);
drift();
