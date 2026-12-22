// A message as safe HTML: paragraphs, lists, code, short links. No DOM, so node can test it.
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const FENCE = /(?:^|\n)```([\w+#.-]*)[ \t]*\n(?:([\s\S]*?)\n)?```[ \t]*(?=\n|$)/g;
const LINK = /\bhttps?:\/\/[^\s<>"'`]+/gi;
const ITEM = /^\s*(?:([-•*])|(\d{1,3})[.)])\s+(.*)$/;
const DROP = "8470", DASH = "8498";

const mine = (u, here) => u.hostname === here.hostname || u.hostname.endsWith(".ts.net");
/** Where a link goes in the new dashboard, or null when it leaves it: [href, label]. */
function own(u, here) {
  if (!mine(u, here) || ![here.port, DASH].includes(u.port)) return null;
  const q = new URLSearchParams(u.hash.split("?")[1]);
  if (u.hash.startsWith("#chat")) return ["/new/chat" + (q.get("ch") ? (q.get("ch").startsWith("dm-") ? "/" : "/room/") + q.get("ch") : ""), "Chat"];
  if (u.hash.startsWith("#files")) return ["/new/drop" + (q.get("p") ? "?p=" + encodeURIComponent(q.get("p")) : ""), "Drop, " + (q.get("p") || "all")];
  if (u.pathname === "/") return ["/new" + (/^#(sites|memory|terminal|style)$/.test(u.hash) ? "/" + u.hash.slice(1) : ""), "Dashboard"];
  return u.pathname.startsWith("/new") ? [u.pathname + u.search + u.hash, "Dashboard" + u.pathname.slice(4)] : null;
}
function link(raw, here) {
  let u;
  try { u = new URL(raw); } catch { return esc(raw); }
  const page = own(u, here);
  if (page) return `<a href="${esc(page[0])}">${esc(page[1])}</a>`;
  const path = (u.pathname + u.search + u.hash).replace(/\/(index\.html)?$/, "");
  let label = !mine(u, here) ? u.host.replace(/^www\./, "") + path : u.port === DROP && path ? path.slice(1) : path.length > 1 ? path.slice(1) : ":" + u.port;
  if (label.length > 56) label = label.slice(0, 34) + "…" + label.slice(-20);
  return `<a href="${esc(raw)}" target="_blank" rel="noopener" title="${esc(raw)}">${esc(label)}</a>`;
}
function links(t, here) {
  let out = "", at = 0;
  for (const m of t.matchAll(LINK)) {
    const raw = m[0].replace(/[.,;:!?)\]]+$/, "");
    out += esc(t.slice(at, m.index)) + link(raw, here);
    at = m.index + raw.length;
  }
  return out + esc(t.slice(at));
}
const inline = (t, here) => t.split(/`([^`\n]+)`/).map((s, i) => (i % 2 ? `<code>${esc(s)}</code>` : links(s, here).replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>"))).join("");

/** Prose to paragraphs and lists; a line indented under an item stays in it. */
function prose(t, here) {
  let out = "", para = [], list = null;
  const flush = () => {
    if (para.length) out += `<p>${para.map((l) => inline(l, here)).join("<br>")}</p>`;
    if (list) out += `<${list.tag}>${list.items.map(([n, l]) => `<li${n ? ` value="${n}"` : ""}>${l.map((x) => inline(x, here)).join("<br>")}</li>`).join("")}</${list.tag}>`;
    para = []; list = null;
  };
  let gap = false;
  for (const line of t.split("\n")) {
    if (!line.trim()) { gap = true; continue; }
    const m = ITEM.exec(line), tag = m && (m[1] ? "ul" : "ol");
    if (m && list?.tag === tag) list.items.push([m[2], [m[3]]]);
    else if (m) { flush(); list = { tag, items: [[m[2], [m[3]]]] }; }
    else if (list && !gap && /^\s{2,}/.test(line)) list.items.at(-1)[1].push(line.trim());
    else { if (gap || list) flush(); para.push(line.trimEnd()); }
    gap = false;
  }
  flush();
  return out;
}

/** Message text as HTML; here = the page's location. */
export function rich(text, here = location) {
  const t = String(text ?? "");
  let out = "", at = 0;
  for (const m of t.matchAll(FENCE)) {
    out += prose(t.slice(at, m.index), here) + `<div class="code"><button type="button" data-copy>Copy</button><pre>${esc(m[2])}</pre></div>`;
    at = m.index + m[0].length;
  }
  return out + prose(t.slice(at), here);
}

/** HTML with every word of `ws` marked, in text only. */
export function mark(html, ws) {
  const re = new RegExp("(" + ws.map((w) => esc(w).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).sort((a, b) => b.length - a.length).join("|") + ")", "gi");
  return html.split(/(<[^>]*>|&\w+;)/).map((s, i) => (i % 2 ? s : s.replace(re, "<mark>$1</mark>"))).join("");
}
