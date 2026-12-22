// An agent's face: the same creature as in the Office, cut from the sphere's graphite. Its eyes are the sphere's lamps:
// white at work, dark at rest, cyan when it thinks or waits for him.
import { genome } from "/static/next/js/familiars/genome.js";

let n = 0;
const f = (x) => x.toFixed(1);

/** SVG string of agent `id`; state rest|work|think|wait. */
export function face(id, state = "rest", role = "worker") {
  const g = genome(id, role), u = "g" + n++, W = g.wide, ry = 34 * g.tall, ceo = role === "ceo", h = Math.round(g.hue);
  const tone = (s, l) => `color-mix(in oklab, hsl(210 14% ${l}%) 58%, hsl(${h} ${s + 14}% ${l}%))`;
  const lamp = state === "work" ? "#e9eff5" : state === "rest" ? "#07090c" : "#19cfe0";
  let s = `<svg class="face ${state}" viewBox="8 2 84 93" aria-hidden="true"><defs>` +
    `<radialGradient id="${u}a" cx="34%" cy="30%" r="82%"><stop offset="0" stop-color="${tone(15, 56)}"/><stop offset=".45" stop-color="${tone(17, 32)}"/><stop offset="1" stop-color="${tone(20, 8)}"/></radialGradient>` +
    `<linearGradient id="${u}b" x1="0" y1=".7" x2="1" y2=".25"><stop offset=".62" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#eef5fc" stop-opacity=".85"/></linearGradient></defs>`;
  const top = `fill="${tone(16, 30)}" stroke="#06080a" stroke-width="1.6" stroke-linejoin="round"`;
  for (const k of [-1, 1]) {
    const x = 50 + k * 22 * W;
    if (ceo) s += `<path d="M${50 + k * 9} 27L${50 + k * 36} 2L${50 + k * 30} 40Z" ${top}/>`;
    else if (g.topper === 0) s += `<path d="M${f(x - 9)} 34L${f(x + k * 6)} 7L${f(x + 10)} 34Z" ${top}/>`;
    else if (g.topper === 1) s += `<circle cx="${f(x + k * 4)}" cy="25" r="10.5" ${top}/>`;
    else if (g.topper === 2) s += `<rect x="${f(x - 6)}" y="3" width="12" height="34" rx="6" ${top}/>`;
    else if (g.topper === 3) s += `<path d="M${f(x - 6)} 32q${k * 2} -18 ${k * 12} -24q1 16 ${-k * 1} 27Z" ${top}/>`;
    else s += `<path d="M${f(x - k * 6)} 30L${f(x + k * 4)} 11" stroke="${tone(12, 34)}" stroke-width="3"/><circle cx="${f(x + k * 4)}" cy="10" r="5" ${top}/>`;
  }
  const body = `cx="50" cy="58" rx="${f(36 * W)}" ry="${f(ry)}"`;
  s += `<ellipse ${body} fill="url(#${u}a)"/>`;
  const cut = (y) => { const x = 36 * W * Math.sqrt(1 - ((y - 58) / ry) ** 2); return `<path d="M${f(50 - x)} ${y}Q50 ${y + 7} ${f(50 + x)} ${y}" fill="none" stroke="#05070a" stroke-width="2"/><path d="M${f(50 - x + 1)} ${y + 1.8}Q50 ${y + 8.8} ${f(50 + x - 1)} ${y + 1.8}" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="1"/>`; };
  s += cut(43) + cut(72) + `<ellipse ${body} fill="none" stroke="url(#${u}b)" stroke-width="2.4"/>`;
  const eyes = ceo ? 2 : g.eyes, w = [0, 30, 17, 11][eyes], xs = eyes === 1 ? [50] : eyes === 2 ? [50 - 14 * W, 50 + 14 * W] : [50 - 18 * W, 50, 50 + 18 * W];
  s += `<g class="lamp">` + xs.map((x) => `<rect x="${f(x - w / 2)}" y="${eyes === 3 && x === 50 ? 58.5 : 57.5}" width="${w}" height="6.4" rx="3.2" fill="${lamp}" stroke="#04060a" stroke-width="1.2"/>`).join("") + "</g>";
  return s + "</svg>";
}
