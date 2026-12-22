// The Drop. /new/drop: every drop, newest first, by picture. ?p=T2870: the files of one drop or folder; #name opens a file.
import { words } from "./nav.js";
import { count, el, OUT, plural } from "./el.js";
import { hide, show } from "./viewer.js";
import { size, when } from "/static/js/core/fmt.js";
import { getJSON, postJSON } from "/static/js/core/api.js";
import { copyText } from "/static/js/ui/copy.js";

const $ = (id) => document.getElementById(id), PAGE = "/new/drop";
const VISIT_S = 600;   // back within ten minutes is the same visit
let D = null, dir = null, query = "", sort = "newest", picking = false, sure = false, anchor = "", drawn = "";
const picked = new Set();

// where he is
const view = () => { const q = new URLSearchParams(location.search); return { p: q.get("p"), work: q.get("work"), away: q.has("away"), file: decodeURIComponent(location.hash.slice(1)) }; };
const to = (q) => { const s = new URLSearchParams(q).toString(); return PAGE + (s ? "?" + s : ""); };
const join = (d, n) => (d ? d + "/" + n : n);
const enc = (p) => p.split("/").map(encodeURIComponent).join("/");
function go(url, replace) {
  const before = location.pathname + location.search;
  history[replace ? "replaceState" : "pushState"](replace ? history.state : { in: true }, "", url);
  if (before !== location.pathname + location.search) { query = ""; stopPicking(); scrollTo(0, 0); }
  route();
}
const inside = (url, props, ...kids) => el("a", { href: url, ...props, onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey || picking) return; e.preventDefault(); go(url); } }, ...kids);

// what is new: since the end of his last visit on this device
const visit = (() => {
  const now = Date.now() / 1000;
  let v = {};
  try { v = JSON.parse(localStorage.getItem("drop.visit")) || {}; } catch { /* a first visit */ }
  const base = !v.last ? now - 2 * 3600 : now - v.last > VISIT_S ? v.last : v.base;
  const mark = () => { try { localStorage.setItem("drop.visit", JSON.stringify({ base, last: Date.now() / 1000 })); } catch { /* private window */ } };
  mark(); addEventListener("pagehide", mark);
  return { base, mark, first: !v.last };
})();

// messages
function toast(text, label, run, ms = 10000) {
  document.querySelector(".toast")?.remove();
  const t = el("div", { className: "toast", role: "status" }, text, label ? el("button", { textContent: label, onclick: () => { t.remove(); run(); } }) : el("span"));
  document.body.append(t); setTimeout(() => t.remove(), ms);
}
const copy = (text, what) => copyText(text).then(() => toast(what + " copied", "", null, 2000), () => toast("Not copied", "", null, 3000));

// things he does
async function trash(paths) {
  try {
    const r = await postJSON("/api/files/delete-many", { paths });
    const failed = r.failed || [];
    stopPicking(); sure = false;
    const v = view();
    if (v.p && paths.some((p) => v.p === p || v.p.startsWith(p + "/"))) go(PAGE, true); else if (v.file) go(to({ p: v.p }), true);
    D.drops = D.drops.filter((d) => !r.trashed.includes(d.id));
    if (v.p === null) draw(true);
    toast(failed.length ? `${failed.length} could not be moved to the trash` : `${plural(r.trashed.length, v.p === null ? "drop" : "item")} in the trash`, "Undo", () => restore(r.trashed));
  } catch (e) { toast("Nothing was deleted: " + e.message); }
  load();
}
async function restore(paths) {
  try { const r = await postJSON("/api/files/restore", { paths }); toast(r.failed.length ? `${r.failed.length} could not come back` : "Back where it was", "", null, 4000); } catch (e) { toast("It could not come back: " + e.message); }
  load();
}
async function aside(d, on) {
  try { await postJSON("/api/drops/away", { id: d.id, away: on }); if (on) go(PAGE); toast(on ? "Put away" : "Back in the Drop", "Undo", () => aside(d, !on)); } catch (e) { toast("That did not work: " + e.message); }
  load();
}
const zip = (paths) => "/api/files/zip?" + paths.map((p) => "p=" + encodeURIComponent(p)).join("&");
function stopPicking() { picking = false; picked.clear(); anchor = ""; }
function pick(path, range, all) {
  const list = all.map((x) => x.path), on = !picked.has(path), a = list.indexOf(anchor), z = list.indexOf(path);
  for (const p of range && a >= 0 ? list.slice(Math.min(a, z), Math.max(a, z) + 1) : [path]) on ? picked.add(p) : picked.delete(p);
  anchor = path; pickbar(all);
}
const choosable = (path, all) => ({ path, onclick: (e) => { if (picking) { e.preventDefault(); pick(path, e.shiftKey, all); } } });
const selector = () => el("button", { className: "end" + (picking ? " on" : ""), textContent: picking ? "Done" : "Select", onclick: () => { picking ? stopPicking() : (picking = true); draw(true); } });
// marks what is chosen and shows what he can do with it; all: [{path, bytes}] on the page
function pickbar(all) {
  document.querySelector(".pickbar")?.remove();
  for (const li of $("list").querySelectorAll("li")) li.classList.toggle("got", picked.has(li.path));
  if (!picking) return;
  const paths = [...picked], bytes = all.reduce((n, x) => n + (picked.has(x.path) ? x.bytes || 0 : 0), 0);
  document.body.append(el("div", { className: "pickbar" }, el("span", { textContent: paths.length ? `${paths.length} chosen${bytes ? ", " + size(bytes) : ""}` : "Tap what you want" }),
    paths.length < all.length && el("button", { textContent: "All", onclick: () => { all.forEach((x) => picked.add(x.path)); pickbar(all); } }),
    paths.length > 0 && el("a", { href: zip(paths), textContent: "Download" }), paths.length > 0 && el("button", { textContent: "Delete", onclick: () => trash(paths) }), el("button", { textContent: "Done", onclick: () => { stopPicking(); draw(true); } })));
}

// pictures
const thumb = (path, w) => (/\.svg$/i.test(path) ? "/files/" + enc(path) : `/thumb/${enc(path)}?whole=1&w=${w}`);
function pic(f, w = 640) {
  if (f.kind === "video") return el("span", { className: "pic" }, el("video", { src: "/files/" + enc(f.path) + "#t=1", muted: true, preload: "metadata", playsInline: true, tabIndex: -1 }), el("span", { className: "play" }));
  return el("span", { className: "pic" }, el("img", { src: f.src || thumb(f.path, w), alt: "", loading: "lazy", decoding: "async" }));
}
const holds = (d) => [d.site && "a page to open", d.videos && plural(d.videos, "video"), d.images && plural(d.images, "picture")].filter(Boolean).slice(0, 2).join(" and ") || plural(d.count, "file");

// the line under a drop; its bin asks first, with No where the bin was, so a double tap deletes nothing
function foot(d, says) {
  const f = el("div", { className: "foot" }), rest = () => f.replaceChildren(el("span", { className: "low", textContent: says }), el("button", { className: "bin", title: "Delete", ariaLabel: "Delete " + d.name, onclick: ask }));
  const ask = () => { f.replaceChildren(el("span", { textContent: "Delete it?" }), el("button", { textContent: "Yes", onclick: () => trash([d.id]) }), el("button", { textContent: "No", onclick: rest })); f.lastChild.focus(); };
  rest(); return f;
}
function tile(d, lead, all) {
  const shown = [...(d.cover ? [{ src: d.cover, kind: "image" }] : []), ...d.shown];
  const face = shown.length ? pic(shown[0], lead ? 1280 : 640) : el("span", { className: "pic txt" }, d.site ? el("span", { textContent: "A page to open" }) : d.names.map((n) => el("span", { textContent: n })));
  const kids = [face, lead && shown.length > 2 && el("span", { className: "strip n" + Math.min(3, shown.length - 1) }, shown.slice(1, 4).map((f) => pic(f, 320))), el("b", { textContent: d.name }), d.about && el("span", { className: "about", textContent: d.about })];
  const files = d.dir ? to({ p: d.id }) : to({ p: "" }) + "#" + encodeURIComponent(d.id);
  return el("li", { className: (lead ? "lead " : "") + (d.t > visit.base ? "new" : ""), ...choosable(d.id, all) },
    d.site ? el("a", { ...OUT, href: d.site }, ...kids) : inside(files, {}, ...kids),
    foot(d, [d.work, when(d.t), lead && holds(d)].filter(Boolean).join(", ")),
    d.site && inside(files, { className: "files", textContent: "Files and options" }));
}

// every drop
function overview(v) {
  const near = D.drops.filter((d) => !d.away), gone = D.drops.filter((d) => d.away), q = query.trim().toLowerCase();
  const base = v.away ? gone : v.work ? near.filter((d) => d.work === v.work) : near;
  const list = q ? D.drops.filter((d) => [d.name, d.about, d.work, d.id, ...d.names].join(" ").toLowerCase().includes(q)) : base;
  const fresh = near.filter((d) => d.t > visit.base), works = new Map();
  for (const d of near) if (d.work) works.set(d.work, (works.get(d.work) || 0) + 1);
  const head = v.away ? "Put away." : v.work ? v.work : fresh.length ? `${count(fresh.length)} new.` : "Nothing new.";
  const line = v.away ? "What you said no to. Nothing is lost." : v.work ? (base.length ? `${plural(base.length, "drop")}, the last one ${when(base[0].t)}.` : "Nothing left here.") : fresh.length ? (visit.first ? "In the last two hours." : `Since you were here, ${when(visit.base)}.`) : near.length ? `The last one came ${when(near[0].t)}.` : "The Drop is empty.";
  const item = (q, name, n, on, cls = "") => inside(to(q), { className: (on ? "on " : "") + cls }, name, n != null && el("i", { textContent: n }));
  side(el("h1", { textContent: head }), el("p", { textContent: line }), search("Find a drop"),
    el("div", { className: "works" }, item({}, "Everything", near.length, !v.work && !v.away), [...works].map(([w, n]) => item({ work: w }, w, n, v.work === w)),
      gone.length > 0 && item({ away: 1 }, "Put away", gone.length, v.away, "apart"), item({ p: "" }, "All files", null, false, gone.length ? "" : "apart")));
  const all = list.map((d) => ({ path: d.id, bytes: d.bytes }));
  $("list").replaceChildren(...(list.length ? [selector(), el("ol", { className: "tiles" + (picking ? " picking" : "") }, list.map((d, i) => tile(d, i === 0 && !q, all)))] : [el("p", { className: "none", textContent: q ? "No drop has that in its name." : "Nothing here." })]));
  pickbar(all);
}

// one folder
function folder(v) {
  const d = D.drops.find((x) => x.id === v.p.split("/")[0]), top = v.p && !v.p.includes("/"), parts = v.p ? v.p.split("/") : [];
  const items = dir.items || [], q = query.trim().toLowerCase();
  const by = { newest: (a, b) => b.mtime - a.mtime, name: (a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }), size: (a, b) => (b.bytes || 0) - (a.bytes || 0) }[sort];
  const list = items.filter((x) => x.name.toLowerCase().includes(q)).sort((a, b) => b.dir - a.dir || by(a, b)).map((x) => ({ ...x, path: join(v.p, x.name) }));
  const media = list.filter((x) => x.kind === "image" || x.kind === "video"), rest = list.filter((x) => !media.includes(x)), all = [...rest, ...media];
  const name = top && d ? d.name : parts.at(-1) || "All files", site = top ? d?.site : dir.site;
  const del = sure ? el("span", { className: "sure" }, "Move it to the trash?", el("button", { textContent: "Yes", onclick: () => trash([v.p]) }), el("button", { textContent: "No", onclick: () => { sure = false; draw(); } })) : el("button", { textContent: "Delete", onclick: () => { sure = true; draw(); } });
  side(parts.length > 1 ? inside(to({ p: parts.slice(0, -1).join("/") }), { className: "back", textContent: "Back to " + (parts.length === 2 && d ? "the drop" : parts.at(-2)) }) : inside(PAGE, { className: "back", textContent: "All drops" }),
    el("h1", { textContent: name, className: name.length > 32 ? "long" : "" }), top && d?.about && el("p", { textContent: d.about }),
    el("p", { className: "low", textContent: [v.p && d?.work, top && d && d.name !== d.id && d.id, v.p && d && when(d.t), plural(items.length, "item"), size(v.p ? (top && d ? d.bytes : dir.bytes) || 0 : D.drops.reduce((n, x) => n + x.bytes, 0))].filter(Boolean).join(", ") }),
    el("div", { className: "act" }, site && el("a", { ...OUT, className: "yes", href: site, textContent: "Open the page" }),
      v.p && items.length > 0 && el("a", { href: zip([v.p]), textContent: "Download all" }),
      el("button", { textContent: "Copy link", onclick: () => copy(site || location.origin + to({ p: v.p }), "Link") }),
      el("button", { textContent: "Copy path", onclick: () => copy("~/drop" + (v.p ? "/" + v.p : ""), "Path") }),
      !v.p && el("a", { ...OUT, href: D.base, textContent: "Open the plain list" }),
      top && d && el("button", { textContent: d.away ? "Bring it back" : "Put away", onclick: () => aside(d, !d.away) }), v.p && del));
  const open = (x, ...kids) => {
    if (x.dir) return inside(to({ p: x.path }), {}, ...kids);
    if (/\.html?$/i.test(x.name)) return el("a", { ...OUT, href: D.base + enc(x.path) }, ...kids);
    return inside(to({ p: v.p }) + "#" + encodeURIComponent(x.name), {}, ...kids);
  };
  const li = (x, ...kids) => el("li", choosable(x.path, all), ...kids);
  const mode = picking ? " picking" : "", sorter = (k, label) => el("button", { className: sort === k ? "on" : "", textContent: label, onclick: () => { sort = k; draw(true); } });
  const bar = $("list").querySelector(".bar input");
  $("list").replaceChildren(...[
    parts.length > 1 && el("div", { className: "crumbs" }, inside(to({ p: "" }), { textContent: "All files" }), parts.map((n, i) => ["/", i === parts.length - 1 ? el("span", { textContent: n }) : inside(to({ p: parts.slice(0, i + 1).join("/") }), { textContent: n })])),
    items.length > 1 && el("div", { className: "bar" }, bar || search("Filter these"), sorter("newest", "Newest"), sorter("name", "Name"), sorter("size", "Size"), selector()),
    dir.error && el("p", { className: "none", textContent: "This folder could not be read." }),
    !dir.error && !list.length && el("p", { className: "none", textContent: items.length ? "Nothing here has that name." : "Nothing in it yet." }),
    rest.length > 0 && el("ul", { className: "rows" + mode }, rest.map((x) => {
      const t = !v.p && x.dir && D.drops.find((y) => y.id === x.name), says = t && t.name !== x.name ? t.name : x.about;
      return li(x, open(x, x.name + (x.dir ? "/" : ""), says && el("em", { textContent: says })), el("span", { className: "low", textContent: x.dir ? "" : size(x.bytes) }), el("span", { className: "low when", textContent: when(x.mtime) }));
    })),
    media.length > 0 && el("ul", { className: "tiles shots" + (rest.length ? " after" : "") + mode }, media.map((x) => li(x, open(x, pic(x), el("b", { textContent: x.name }), el("span", { className: "low", textContent: [size(x.bytes), when(x.mtime)].join(", ") }))))),
  ].filter(Boolean));
  pickbar(all);
  const files = list.filter((x) => !x.dir), i = files.findIndex((x) => x.name === v.file);
  if (i < 0) return hide();
  const here = to({ p: v.p });
  show(files, i, {
    step: (n) => go(here + "#" + encodeURIComponent(files[n].name), true),
    close: () => (history.state?.in ? history.back() : go(here, true)),
    actions: (f) => [el("button", { textContent: "Copy link", onclick: () => copy(D.base + enc(f.path), "Link") }), el("button", { className: "wide", textContent: "Copy path", onclick: () => copy("~/drop/" + f.path, "Path") }), el("button", { textContent: "Delete", onclick: () => trash([f.path]) })],
  });
}

function search(hint) {
  return el("input", { type: "search", placeholder: hint, ariaLabel: hint, value: query, autocomplete: "off", oninput: (e) => { query = e.target.value; draw(true); } });
}
function side(...kids) {
  const old = document.activeElement?.closest?.("#side input") && $("side").querySelector("input"), at = old && old.selectionStart;
  $("side").replaceChildren(...kids.filter(Boolean));
  const now = old && $("side").querySelector("input");
  if (now) { now.focus({ preventScroll: true }); now.setSelectionRange(at, at); }
}

function draw(force) {
  const v = view(), key = JSON.stringify([location.href, D, dir, sure]);
  if (!force && key === drawn) return;
  drawn = key;
  if (v.p === null) { hide(); overview(v); } else {
    const typing = document.activeElement?.closest?.(".bar input");
    folder(v); typing?.focus({ preventScroll: true });
  }
  document.title = v.p ? D.drops.find((d) => d.id === v.p.split("/")[0])?.name || v.p : "Drop";
}

let asked = 0;
async function load() {
  const v = view(), n = ++asked;
  try {
    const [a, b] = await Promise.all([getJSON("/api/drops"), v.p === null ? null : getJSON("/api/ls?p=" + encodeURIComponent(v.p)).catch((e) => ({ error: e.message }))]);
    if (n !== asked) return;
    D = a; dir = b && { ...b, at: v.p }; draw();
  } catch { /* the next poll tries again */ }
}
function route() {
  const v = view();
  sure = false;
  if (D && (v.p === null || dir?.at === v.p)) draw();
  if (!D || (v.p !== null && dir?.at !== v.p)) load();
}
addEventListener("popstate", () => { query = ""; stopPicking(); route(); });
addEventListener("keydown", (e) => {
  if (e.key === "/" && !e.target.closest("input")) { document.querySelector("input[type=search]")?.focus(); e.preventDefault(); }
  if (e.key === "Escape" && picking) { stopPicking(); draw(true); }
});
document.addEventListener("visibilitychange", () => (document.hidden ? visit.mark() : load()));
setInterval(() => !document.hidden && !picking && !document.querySelector(".view") && load(), 15000);
load();
fetch("/api/home").then((r) => r.json()).then((h) => words(h.parts), () => {});
