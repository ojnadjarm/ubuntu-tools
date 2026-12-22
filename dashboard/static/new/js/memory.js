// Memory: what the agents know of him, read only. The index and one page come from /api/memory, the map from /api/memory/net.
import { $, el, get, when } from "./kit.js";
import { map, title } from "./memory-net.js";
import { size } from "/static/js/core/fmt.js";

const IDLE = "Every dot is one thing they remember, bigger when your word is newer. A line is a word two of them share.";
const folder = (p) => p.slice(0, p.lastIndexOf("/")).replace(/^domains\//, "");
const short = (p) => { const f = p.slice(p.lastIndexOf("/") + 1, -3); return /^(CORE|DOMAIN)$/.test(f) ? "card" : f; };
const url = (p) => (p ? "?p=" + encodeURIComponent(p) : location.pathname);
let IDX = null;

const known = (p) => IDX.pages.find((r) => r.page === p && !r.private);
const to = (p, text, cls = "") => el("a", { href: url(p), className: cls, onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); go(p); } }, text);

function go(p) { history.pushState(null, "", url(p)); show(); scrollTo(0, 0); }

function index() {
  const now = new URLSearchParams(location.search).get("p"), groups = new Map(), box = $("index");
  for (const r of IDX.pages) (groups.get(folder(r.page)) || groups.set(folder(r.page), []).get(folder(r.page))).push(r);
  box.replaceChildren(...[...groups].map(([name, rows]) => {
    const card = rows.find((r) => short(r.page) === "card") || rows[0], rest = rows.filter((r) => r !== card);
    if (card.private) return el("div", {}, el("b", { textContent: title(name) }), el("span", { textContent: "private" }));
    return el("div", {}, to(card.page, el("b", { textContent: title(name) }), card.page === now ? "at" : ""),
      ...rest.map((r) => (r.private ? el("span", { textContent: short(r.page) }) : to(r.page, short(r.page), r.page === now ? "at" : ""))));
  }));
}

// `code`, his dates, and a last "→ topic" when that page exists
function words(text, dir) {
  const link = /→\s*([\w./-]+)\s*$/.exec(text), page = link && `${dir}/${link[1]}.md`, on = page && known(page);
  if (on) text = text.slice(0, link.index);
  const out = text.split(/(`[^`]+`|\(\d\d-\d\d-\d\d(?:, ?\d\d-\d\d-\d\d)*\))/).map((t, i) => {
    if (i % 2 === 0) return t;
    if (t[0] === "`") return el("code", { textContent: t.slice(1, -1) });
    return el("time", { textContent: t.slice(1, -1).split(/, ?/).map((d) => { const day = new Date("20" + d); return day.toLocaleDateString("en-GB", { day: "numeric", month: "short", ...(day.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) }); }).join(", ") });
  });
  return on ? [...out, to(page, short(page))] : out;
}

function read(d) {
  const dir = d.page.slice(0, d.page.lastIndexOf("/")), out = [];
  for (const l of d.lines) {
    const head = /^(#{1,6})\s+(.*)$/.exec(l), item = /^\s*[-*]\s+(.*)$/.exec(l);
    if (head) out.push(el(head[1].length === 1 ? "h2" : "h3", {}, ...words(head[2], dir)));
    else if (item) { if (out.at(-1)?.tagName !== "UL") out.push(el("ul")); out.at(-1).append(el("li", {}, ...words(item[1], dir))); }
    else if (l.trim()) { const last = out.at(-1), li = last?.tagName === "UL" && /^\s/.test(l) && last.lastChild; if (li) li.append(" ", ...words(l.trim(), dir)); else out.push(el("p", {}, ...words(l, dir))); }
  }
  return out;
}

async function show() {
  const p = new URLSearchParams(location.search).get("p"), page = $("page");
  document.body.classList.toggle("reading", !!p);
  $("sky").hidden = !!p; page.hidden = !p; index();
  if (!p) return (document.title = "Memory");
  const back = el("button", { textContent: "Back to the map", onclick: () => go("") });
  document.title = `${title(folder(p))}, ${short(p)}`;
  try {
    const d = await get("/api/memory/page?p=" + encodeURIComponent(p));
    page.replaceChildren(el("header", {}, back, el("span", { textContent: `${title(folder(p))}, ${short(p)}` }), el("span", { textContent: `changed ${when(d.mtime)}, ${size(d.bytes)}` })), ...read(d));
  } catch (e) { page.replaceChildren(el("header", {}, back), el("p", { textContent: e.message })); }
}

try {
  IDX = await get("/api/memory");
  const open = IDX.count - IDX.private;
  $("head").textContent = "What the agents know about you.";
  $("about").textContent = `${open} pages on you and your projects. An agent reads the ones it needs before it starts.`;
  $("how").textContent = `To change a line, edit it in Obsidian on the PC or tell an agent. ${IDX.private} more are private and show only their name.`;
  addEventListener("popstate", show);
  await show();
  map(await get("/api/memory/net"), go, (t) => ($("tip").textContent = t || IDLE));
} catch (e) { $("about").textContent = e.message; }
