// A body for someone nobody has drawn yet: form, crown, eyes and colour from the id, the thing it holds from its job.
export const dress = { keeper: 1, pot: 1, strider: 1, scorp: 1, jelly: 1, sitter: 1 };
const FORM = Object.keys(dress), CROWN = ["ant", "horns", "ears", "sprout", "none"], EYES = [1, 2, 2, 2, 3], HUE = [152, 172, 192, 118, 44, 238, 268, 318, 206, 88];
const JOB = [
  ["coin", /financ|money|bank|budget|invoice|tax|shop|store|price|crypto|trading|dinero|banco|gasto|factura|tienda|precio/], ["disc", /music|song|audio|sound|voice|radio|podcast|video|film|movie|música|canci|sonido|cine/],
  ["die", /game|play|rpg|dice|quest|party|godot|juego|partida|dado|ajedrez|chess|tarot|liga|p[aá]del/], ["chart", /chart|graph|metric|stat|analy|dashboard|report|kpi|dato|gráfic|informe/],
  ["glass", /cron|schedul|timer|calendar|remind|daily|nightly|clock|agenda|horario|recordat/], ["plant", /food|recipe|cook|garden|plant|health|gym|sport|weather|home|receta|cocina|jard|huerto|salud|casa|tiempo/],
  ["book", /learn|lesson|course|school|book|read|docs|wiki|story|write|curso|aula|bibliotec|libro|escuela|cuento|leer/], ["lens", /search|research|find|scrap|monitor|watch|test|\bqa\b|review|audit|buscar|investig|prueba/],
  ["globe", /\bweb|site|portal|browser|travel|trip|\bmap|city|tour|viaje|ruta|ciudad|página/], ["chat", /chat|discord|bot|mail|messag|telegram|whatsapp|forum|correo|mensaje|foro/], ["code", /code|\bapp|\bapi\b|plugin|repo|script|deploy|server|código|servidor/]];
const mix = (s) => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); h ^= h >>> 15; h = Math.imul(h, 2246822507); return (h ^ (h >>> 13)) >>> 0; };
/** Stone with a little of this hue in it. */
function tint(h, l) { const f = (n) => { const k = (n + h / 30) % 12; return .5 - .5 * Math.max(-1, Math.min(k - 3, 9 - k, 1)); }, c = [f(0), f(8), f(4)], y = c[0] * .3 + c[1] * .55 + c[2] * .15, s = h > 250 ? .27 : .34; return c.map((v) => l * (1 + s * (v - y))); }
export function stock(a) {
  const of = (list, k) => list[mix(a.id + k) % list.length], job = (t) => JOB.find(([, re]) => re.test(t.toLowerCase()))?.[0];
  return { body: of(FORM, "form"), crown: of(CROWN, "crown"), eyes: of(EYES, "eyes"), tint: tint(of(HUE, "hue"), .054), thing: job(a.id.replace(/[-_]/g, " ")) || job(a.title || "") || job(a.about || "") || of(["gear", "code", "lens", "globe"], "thing") };
}
