// The Office: the whole team in one building, a team on its own floor, and what needs him. /api/building says who does what, the pictures come from tools/office/bake.py.
// Addresses: /new/office the whole building, /new/office/<team>. /new/office-3d is the same page with the building live (office3d/live.js); the pictures serve where that cannot run.
import { words } from "./nav.js";
import { el, OUT, plural } from "./el.js";
import { face } from "./face.js";
import { BUTTONS, HEAD, answer } from "./need.js";

const $ = (id) => document.getElementById(id), phone = matchMedia("(max-width:899px)"), ROOT = location.pathname.match(/^\/new\/office(-3d)?/)[0], ART = "/api/building/art/";
const NUM = "no one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(" ");
const num = (n) => NUM[n] || String(n), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const and = (a) => (a.length > 1 ? a.slice(0, -1).join(", ") + " and " + a.at(-1) : a[0] || "");
let D = null, A = {}, art = null, chosen = "", V = null, S = null, drawn = "", over = null, live = null;

const get = (u) => fetch(u, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : Promise.reject(new Error("error " + r.status))));
const teams = () => D.blocks.flatMap((b) => b.teams.map((t) => ({ ...t, block: b.id })));
const people = () => [D.ceo, ...teams().flatMap((t) => t.rooms)].filter(Boolean);
const team = () => teams().find((t) => t.id === V);
const has = (r, s) => r.filter((p) => p.state === s), busy = (r) => r.filter((p) => p.state === "work" && !p.call);
const links = (text) => text.split(/(https?:\/\/[^\s)]+)/).map((p, i) => (i % 2 ? el("a", { ...OUT, href: p, textContent: p.replace(/^https?:\/\/[^/]+\/?/, "") || p }) : p));
const chat = (p) => "/new/chat/" + (p.chat ? p.id : D.ceo.id);

// words

/** A team in one line: who works, who is away, who needs him. */
function say(rooms) {
  const w = busy(rooms), call = rooms.filter((p) => p.call), away = has(rooms, "away"), need = has(rooms, "need");
  const who = (list, what) => (new Set(list.map((p) => p.name)).size === list.length && list.length < 3 ? `${and(list.map((p) => p.name))} ${what}` : `${num(list.length)} ${what}`);
  const out = [w.length ? who(w, "at work") : call.length || need.length ? "" : "all rest", call.length && !need.length ? who(call, "on call") : "", away.length ? who(away, "away") : ""].filter(Boolean);
  return [cap(out.join(", ")) + (out.length && need.length ? ", " : ""), need.length ? el("em", { textContent: `${and(need.map((p) => p.name))} need${need.length === 1 ? "s" : ""} you` }) : null];
}
function made(t) {
  const projects = t.rooms.filter((p) => p.chat).length - (t.rooms[0]?.role === "po" && t.rooms.some((p) => p.role === "manager") ? 1 : 0), crew = t.rooms.length - projects;
  return projects && crew > 1 ? `${cap(num(projects))} projects and a crew of ${num(crew)}` : "";
}

// the picture

/** A baked view with its rooms; coordinates are parts of the picture, so only the box has a size. */
function scene(name) {
  const a = A[name], X = (x) => (x / a.w) * 100 + "%", Y = (y) => (y / a.h) * 100 + "%", box = el("div", { className: "scene " + name.split("-")[0] });
  const put = (e, [x0, y0, x1, y1]) => Object.assign(e.style, { left: X(x0), top: Y(y0), width: X(x1 - x0), height: Y(y1 - y0) }) && e;
  const pic = (t, cls = "") => put(el("img", { src: ART + t.src, alt: "", className: "tile" + (cls === "need" || cls === "help" ? " up" : ""), decoding: "async", draggable: false, onload() { requestAnimationFrame(() => this.classList.add("on")); } }), t.at);
  const base = live ? live.canvas : el("img", { src: ART + a.base, alt: "", className: "base", draggable: false, onload: () => box.classList.add("on") }), on = {}, spots = {};
  box.append(base);
  if (live) { live.enter(name); requestAnimationFrame(() => box.classList.add("on")); }
  for (const [id, r] of Object.entries(a.rooms)) {
    const xs = r.room.map((p) => p[0]), ys = r.room.map((p) => p[1]);
    box.append((spots[id] = put(el("a", { className: "spot", draggable: false }), [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)])));
    spots[id].dataset.id = id;
    if (r.label && name !== "whole") { spots[id].tag = el("button", { className: "name", type: "button" }); spots[id].tag.dataset.card = id; box.append(spots[id].tag); }
  }
  return { name, a, box, on, spots, X, Y, pic };
}
/** Lays the rooms that are not at rest on the picture; a changed room fades over. */
function dress(s) {
  const who = Object.fromEntries(people().map((p) => [p.id, p]));
  live?.set(who);
  for (const [id, r] of Object.entries(s.a.rooms)) {
    const p = who[id], state = p ? p.state : "away", want = {}, spot = s.spots[id];
    if (live) hands(s, id, r, p);
    else if (state !== "rest" && r[state]) want[id + state] = [r[state], state];
    if (!live && p && state !== "need") p.workers.slice(0, r.help.length).forEach((w, j) => { want[id + state] ||= [r.work, "work"]; want[id + "h" + j] = [r.help[j], "help"]; });
    if (!live && p && state === "need" && p.role === "ceo") p.workers.slice(0, r.help.length).forEach((w, j) => (want[id + "h" + j] = [r.help[j], "help"]));
    for (const k in s.on) if (s.on[k].room === id && !want[k]) { const e = s.on[k].e; delete s.on[k]; e.classList.remove("on"); setTimeout(() => e.remove(), 700); }
    for (const k in want) if (!s.on[k]) { const e = s.pic(...want[k]); s.on[k] = { room: id, e }; spot.before(e); }
    spot.hidden = !p;
    if (spot.tag) spot.tag.hidden = !p;
    if (!p) continue;
    const t = teams().find((x) => x.rooms.includes(p)), off = V && t && t.id !== V;
    spot.setAttribute("aria-label", `${p.title === p.name ? p.name : p.title + ", " + p.name}: ${p.line}`);
    spot.href = s.name === "whole" && phone.matches && t ? `${ROOT}/${t.id}` : p.chat ? chat(p) : `${ROOT}/${t?.id || ""}#${id}`;
    if (spot.tag) label(s, spot.tag, r, p, off);
    spot.classList.toggle("off", !!off);
  }
}
/** How many helpers work for someone, over the room. */
function hands(s, id, r, p) {
  const n = p?.workers.length || 0, [x, y] = r.hands[0], b = (s.count ||= {})[id] ||= s.box.appendChild(el("span", { className: "count" }));
  Object.assign(b.style, { left: s.X(x), top: s.Y(y) }); b.hidden = !n; if (n) b.textContent = n;
}
function label(s, b, r, p, off) {
  const [[x, y], [u, v]] = p.state === "need" ? r.out : r.label, wide = Math.abs(r.wide[1][0] - r.wide[0][0]);
  Object.assign(b.style, { left: s.X(x), top: s.Y(y), width: s.X(wide * .97), rotate: Math.atan2(v - y, u - x) + "rad" });
  b.className = `name ${p.state}${off ? " off" : ""}${p.title.length > 20 ? " long" : ""}`;
  const line = p.state === "rest" ? "rests" : p.state === "need" ? p.line.replace("Asked", "asked") : p.call ? "on call" : p.state === "away" ? "away" : p.workers.length ? p.workers[0].job : "at work";
  const key = p.title + line; if (b.dataset.key === key) return; b.dataset.key = key;
  b.replaceChildren(el("b", { textContent: p.title }), el("span", { textContent: p.title === p.name ? (p.workers.length && p.state === "work" ? line : cap(line)) : (p.workers.length && p.state === "work") || (p.state === "need" && phone.matches) ? line : `${p.name} ${line}` }));
}

/** Which picture this address and this screen need. */
function view() {
  const t = V && team();
  return t ? (phone.matches ? "phone-" : "desk-") + t.block : "whole";
}
function show() {
  if (!D || !art) return;
  if (V && !team()) { V = ""; history.replaceState(null, "", ROOT); }
  const name = view(), old = S;
  if (live) A[name] = live.shape(name, D.views[name]);
  const a = A[name];
  document.body.classList.toggle("in", !!V);
  if (!a) { if (old) old.box.remove(); S = null; }
  else if (!old || old.name !== name || old.a.base !== a.base) {
    if (live && old) { old.box.prepend(live.still()); if (old.name === "whole") localStorage.officeSmall = live.small(); }
    S = scene(name); $("house").append(S.box);
    if (old) { if (old.name !== name) zoom(old, S); old.box.classList.remove("on"); old.box.classList.add("gone"); setTimeout(() => old.box.remove(), 600); }
  }
  if (S) dress(S);
  layout();
}
/** He goes into a floor: the building comes nearer while the floor opens, and the other way home. */
function zoom(from, to) {
  const inward = from.name === "whole", w = A.whole, t = teams().find((x) => x.id === (V || last)), r = t && w?.rooms[t.rooms[Math.floor(t.rooms.length / 2)].id];
  if (r) { const y = r.room.reduce((n, p) => n + p[1], 0) / r.room.length; (inward ? from : to).box.style.transformOrigin = `50% ${(y / w.h) * 100}%`; }
  from.box.style.scale = inward ? 1.5 : .8;
  to.box.animate([{ scale: inward ? .82 : 1.4 }, { scale: 1 }], { duration: 600, easing: "cubic-bezier(.2,.7,.2,1)" });
}
let last = "";

// where things stand
function layout() {
  if (!S || !D) return;
  const W = document.documentElement.clientWidth, H = innerHeight, { a, box, name } = S, p = Math.min(W / 1920, H / 1080), house = $("house");
  let s, x, y;
  if (name === "whole" && phone.matches) {
    s = Math.min(W, 480) / (a.box[2] - a.box[0] + 124); x = W / 2 - a.w / 2 * s; y = 8 - a.box[1] * s;
    house.style.height = (a.box[3] - a.box[1]) * s + 50 + "px";
  } else if (name === "whole") {
    s = Math.min(p, H * .84 / (a.box[3] - a.box[1])); x = W * 1000 / 1920 - a.w / 2 * s; y = H * .48 - (a.box[1] + a.box[3]) / 2 * s;
  } else if (phone.matches) {
    s = Math.min(W, 520) / 400; x = W / 2 - a.w / 2 * s;
    const mine = a.rows.map((r, i) => (r.some((id) => team().rooms.find((q) => q.id === id)) ? i : -1)).filter((i) => i >= 0), top = a.marks["high" + mine.at(-1)][1] - (mine.at(-1) < a.rows.length - 1 ? 10 : 26), end = a.marks["low" + mine[0]][1] + (mine[0] ? 26 : 56);
    y = -top * s; house.style.height = (end - top) * s + "px";
    box.style.clipPath = "none"; house.dataset.cut = (mine.at(-1) < a.rows.length - 1 ? "t" : "") + (mine[0] > 0 ? "b" : "");
  } else {
    s = Math.min(W / 1920, H / 1080); const high = (a.box[3] - a.box[1]) * s, from = H * .285;
    if (high > H - from - 24) s *= Math.max(.72, (H - from - 24) / high);
    x = W / 2 - a.w / 2 * s; y = from + Math.max(0, (H - from - 30 - (a.box[3] - a.box[1]) * s) * .45) - a.box[1] * s;
    document.body.style.setProperty("--tall", y + a.box[3] * s + 60 + "px");
  }
  if (!phone.matches) house.style.height = "";
  if (name !== "phone" && !name.startsWith("phone")) house.dataset.cut = "";
  Object.assign(box.style, { width: a.w * s + "px", height: a.h * s + "px", left: x + "px", top: y + "px" });
  box.style.setProperty("--s", s);
  live?.place([Math.max(0, -x / s), Math.max(0, -y / s), Math.min(a.w, (W - x) / s), Math.min(a.h, (house.clientHeight - y) / s)], s);
  if (name === "whole") for (const g of $("teams").children) g.style.top = phone.matches ? "" : y + (+g.dataset.y) * s + "px";
}

// the words beside it
function drawTeams() {
  const T = teams(), row = (t) => el("a", { href: `${ROOT}/${t.id}` }, el("b", {}, t.name, el("i", { textContent: t.rooms.length })), el("span", {}, made(t) && el("u", { textContent: made(t) }), ...say(t.rooms)));
  const list = $("teams");
  if (V) return list.replaceChildren();
  const a = A.whole, mid = (b) => { const ys = a ? b.teams.flatMap((t) => t.rooms).flatMap((p) => a.rooms[p.id]?.room.map((q) => q[1]) || []) : []; return ys.length ? (Math.min(...ys) + Math.max(...ys)) / 2 : 0; };
  const n = D.ceo.workers.length, boss = el("button", { type: "button" }, el("b", { textContent: D.ceo.name }), el("span", {}, D.ceo.state === "need" ? el("em", { textContent: "Needs you" }) : n ? `Leads them, ${num(n)} helper${n === 1 ? "" : "s"} with him` : D.ceo.line));
  boss.dataset.card = D.ceo.id;
  const most = Math.max(...T.map((t) => t.rooms.length));
  list.replaceChildren(el("div", { className: "group boss" }, boss), ...D.blocks.map((b) => el("div", { className: "group" }, ...b.teams.map((t) => { const e = row(t); if (t.rooms.length === most) e.className = "big"; return e; }))));
  list.children[0].dataset.y = a?.marks.ceo[1] || 0;
  D.blocks.forEach((b, i) => (list.children[i + 1].dataset.y = mid(b)));
}
function drawHead() {
  const t = V && team();
  document.title = t ? t.name : "Office";
  if (!t) return $("head").replaceChildren();
  const need = has(t.rooms, "need").length, rest = has(t.rooms, "rest").length, w = busy(t.rooms).length, call = t.rooms.filter((p) => p.call).length, away = has(t.rooms, "away").length;
  const line = [w ? `${num(w)} at work` : "", call ? `${num(call)} on call` : "", rest ? `${num(rest)} rest${rest === 1 ? "s" : ""}` : "", away ? `${num(away)} away` : "", need ? `${num(need)} need${need === 1 ? "s" : ""} you` : ""].filter(Boolean).join(", ");
  const small = live ? localStorage.officeSmall && el("img", { src: localStorage.officeSmall, alt: "" }) : A.whole && el("img", { src: ART + A.whole.small, alt: "" }), late = t.rooms.filter((p) => !S?.a.rooms[p.id]);
  $("head").replaceChildren(el("h1", { textContent: t.name }), el("p", {}, made(t) ? made(t) + ". " : "", cap(line) + "."),
    late.length ? el("p", { className: "late" }, "Room being built: ", ...late.flatMap((p, i) => [i ? ", " : "", el("a", { href: chat(p), textContent: p.title })])) : "",
    el("a", { className: "back", href: ROOT }, el("span", { textContent: phone.matches ? "Building" : "Whole building" }), small));
}
/** Who works and on what, where no question stands. */
function jobs(list) {
  const on = list.filter((p) => p.workers.length || busy([p]).length), of = (p) => (p.workers.length ? p.workers.map((w) => w.job || w.name) : [p.line.replace(` on ${p.title}`, "")]);
  return el("ul", { className: "jobs" }, ...on.slice(0, 5).map((p) => el("li", {}, el("a", { href: chat(p) }, el("b", {}, p.title, p.workers.length > 1 && el("i", { textContent: p.workers.length })), ...of(p).slice(0, 3).map((l) => el("span", { textContent: l }))))),
    on.length > 5 && el("li", { className: "more", textContent: `and ${num(on.length - 5)} more` }));
}
function drawNeed() {
  const box = $("need"), mine = V ? D.needs.filter((n) => team().rooms.some((p) => p.id === n.who)) : D.needs, n = mine.find((x) => x.id === chosen) || mine[0];
  const key = JSON.stringify([V, n?.id, mine.length, D.working, n ? "" : people().map((p) => [p.state, p.line, p.workers.map((w) => w.job)]), over]);
  if (key === drawn || box.contains(document.activeElement) && box.querySelector("textarea")) return;
  drawn = key; box.classList.remove("busy");
  const who = people().find((p) => p.id === over);
  if (V && !n && who) return box.replaceChildren(...about(who, true));
  const waits = new Set(D.needs.map((x) => x.who)), all = D.of, top = V ? [] : [el("h1", {}, `${cap(num(D.working))} of ${all} at work.`, el("br"), waits.size ? `${waits.size === 1 ? D.needs[0].name + " needs" : cap(num(waits.size)) + " need"} you.` : "Nothing needs you.")];
  if (!n) return box.replaceChildren(...top, jobs(V ? team().rooms : people()));
  const picks = n.options.map((o) => [o.label, { act: "pick", key: o.k }]), next = mine.find((x) => x.id !== n.id);
  const act = el("div", { className: "act" }, ...(picks.length ? picks : BUTTONS[n.kind]).map(([text, what], i) => el("button", { type: "button", className: i ? "" : "yes", textContent: text, onclick: () => (what === "write" ? write(n) : send(n, what)) })),
    el("a", { href: "/new/chat/" + (people().find((p) => p.id === n.who)?.chat ? n.who : D.ceo.id), textContent: "Ask " + n.name }), el("button", { type: "button", textContent: "Later", onclick: () => send(n, { act: "later" }) }));
  const what = el("p", { className: "what", onclick: (e) => e.target.closest("a") || what.classList.toggle("all") }, el("b", { textContent: `${n.name} ${HEAD[n.kind]} ` }), ...links(n.text));
  box.replaceChildren(...top, what, n.how ? el("p", { className: "how", textContent: n.how }) : "", act,
    next ? el("button", { type: "button", className: "next", onclick: () => { chosen = next.id; draw(); } }, el("b", { textContent: next.who === n.who ? `One more from ${next.name}` : next.name + " is next" }), el("span", { textContent: next.text })) : "");
}
function write(n) {
  const act = $("need").querySelector(".act"), t = el("textarea", { placeholder: "Your answer to " + n.name }), go = () => t.value.trim() && send(n, { act: "say", text: t.value });
  t.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); go(); } };
  act.replaceChildren(t, el("button", { type: "button", className: "yes", textContent: "Send", onclick: go }), el("button", { type: "button", textContent: "Back", onclick: () => { t.remove(); drawn = ""; draw(); } }));
  t.focus();
}
async function send(n, what) {
  const box = $("need");
  box.classList.add("busy");
  try { await answer(n.id, what); chosen = ""; box.querySelector("textarea")?.remove(); drawn = ""; return await pull(true); } catch (x) {
    box.classList.remove("busy"); box.querySelector(".wrong")?.remove();
    box.append(el("p", { className: "wrong", textContent: x.message }));
  }
}

// one of them, closer
function about(p, short) {
  const row = (t, d) => d && [el("dt", { textContent: t }), el("dd", {}, d)];
  const w = p.workers.map((x) => el("p", {}, el("b", { textContent: x.name }), ` ${x.job}`, el("i", { textContent: x.since ? " since " + x.since : "" }), x.doing && !short ? el("small", { textContent: x.doing }) : ""));
  const state = p.workers.length && p.state === "work" ? plural(p.workers.length, "worker") + " busy" : p.line;
  return [el("h2", {}, p.title, el("i", { textContent: p.title === p.name ? p.rank : `${p.name}, ${p.rank}` })), el("p", { className: "state " + p.state, textContent: state }),
    !short && p.about && el("p", { textContent: p.about }), w.length > 0 && el("div", { className: "hands" }, ...(short ? w.slice(0, 2) : w)),
    el("dl", {}, ...[row("Last run", p.last), row("Next run", p.next), !short && row("Runs", p.schedule), !short && row("Files", p.files), row(short ? "Said" : "Its report", p.report)].flat())].filter(Boolean);
}
function card(id) {
  const p = people().find((x) => x.id === id), box = $("card");
  if (!p) return;
  box.dataset.id = id;
  box.replaceChildren(el("button", { type: "button", className: "x", ariaLabel: "Close", onclick: () => box.close() }), el("div", { className: "mug", innerHTML: face(p.id, { need: "wait", work: "work" }[p.state] || "rest", p.role) }), ...about(p), el("div", { className: "act" }, el("a", { className: "yes", href: chat(p), textContent: p.chat ? "Chat with " + p.name : `Ask ${D.ceo.name} about ${p.name}` })));
  if (!box.open) box.showModal();
}

// his hands
function go(url) {
  if (url === location.pathname) return;
  last = V; history.pushState({ in: true }, "", url); read();
}
function read() {
  const was = V;
  V = decodeURIComponent(location.pathname.slice(ROOT.length + 1)).replace(/\/$/, ""); over = null; $("tip").hidden = true;
  if (was !== null) { last = was; scrollTo(0, 0); }
  draw();
}
document.addEventListener("click", (e) => {
  const at = (q) => e.target.closest(q), spot = at(".spot"), a = at("a[href]"), c = at("[data-card]");
  if (e.target === $("card")) return $("card").close();
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;
  if (c) return card(c.dataset.card);
  if (spot) {
    const p = people().find((x) => x.id === spot.dataset.id), n = D.needs.find((x) => x.who === p.id), shown = $("need").querySelector(".what b")?.textContent.startsWith(p.name);
    if (n && !shown && !(phone.matches && !V)) { e.preventDefault(); chosen = n.id; return draw(); }
    if (!p.chat && !(phone.matches && !V)) { e.preventDefault(); return card(p.id); }
  }
  if (a && !a.target && a.origin === location.origin && (a.pathname + "/").startsWith(ROOT + "/") && !at("nav")) { e.preventDefault(); go(a.pathname); }
});
$("house").addEventListener("pointerover", (e) => {
  const spot = e.pointerType === "mouse" && e.target.closest(".spot, .name"), id = spot ? spot.dataset.id || spot.dataset.card : null, tip = $("tip");
  if (id === over) return;
  over = id;
  const p = id && people().find((x) => x.id === id);
  tip.hidden = !p || !!V;
  if (V) return drawNeed();
  if (!p) return;
  const r = spot.getBoundingClientRect();
  tip.replaceChildren(el("b", { textContent: p.title }), el("span", { textContent: p.title === p.name ? p.rank : p.name }), el("span", { className: p.state, textContent: p.workers.length && p.state === "work" ? p.workers[0].job : p.line }));
  Object.assign(tip.style, { left: r.left + r.width / 2 + "px", top: r.top + "px" });
});
$("house").addEventListener("pointerleave", () => { over = null; $("tip").hidden = true; if (V && D) drawNeed(); });

function draw() {
  if (!D) return;
  show(); drawHead(); drawTeams(); drawNeed(); layout(); words(D.parts);
  const hot = D.needs.length > 0;
  $("icon").href = "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="13" fill="#59646f"/><path d="M${hot ? 0 : 3} 12h26v7H${hot ? 0 : 3}z" fill="${hot ? "#19cfe0" : "#39424b"}"/></svg>`);
}
let asking = false, was = "";
async function pull(force) {
  if ((asking || document.hidden || $("need").classList.contains("busy")) && !force) return;
  asking = true;
  let j;
  try {
    j = await get("/api/building");
    if (!j.ceo) throw new Error(j.error);
    if (ROOT.endsWith("-3d") && live === null) live = await import("/static/new/office3d/live.js").then((m) => (m.able() ? m.Live.open(() => { live = undefined; pull(true); }) : undefined)).catch((e) => console.warn(e));
    if (live) art = "live";
    else if (art !== j.pictures) { A = await get("/api/building/art"); art = j.pictures; was = ""; }
  } catch (e) { j = null; if (!D) $("need").replaceChildren(el("p", { textContent: "The team does not answer. Trying again." })); }
  asking = false;
  const text = j && JSON.stringify(j);
  if (text && (text !== was || force)) { was = text; D = j; draw(); }
}
addEventListener("popstate", read);
addEventListener("resize", layout);
phone.addEventListener("change", draw);
document.addEventListener("visibilitychange", () => pull());
document.fonts.ready.then(layout);
setInterval(pull, 10000);
read(); pull();
