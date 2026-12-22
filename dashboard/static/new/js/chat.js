// Chat: who waits for him, every agent and channel, and one conversation that reads like an interview: his words bright, theirs calm.
// Addresses: /new/chat/<seat> his own chat with an agent, /new/chat/room/<channel>, /new/chat/dm-<a>--<b>, /new/chat/all, ?q= search, ?m= one message.
import { words as parts } from "./nav.js";
import { esc, mark, rich } from "./chat-text.js";
import { size, writer } from "./chat-write.js";
import { face } from "./face.js";
import { BUTTONS, COUNT, HEAD, answer } from "./need.js";
import { copyText } from "/static/js/ui/copy.js";

const $ = (id) => document.getElementById(id), phone = matchMedia("(max-width:899px)"), ROOT = "/new/chat";
const ROOMS = ["harness", "org"], GAP = 5 * 60000;
let C = null, T = [], W = {}, O = [], H = { needs: [], read: [], people: {} }, paused = false;
let known = false, missed = "", picked = false;   // known: /api/home has answered; picked: he has touched the page
let V = null, S = null, kind = "", trouble = "", timer = 0, stuck = true, fresh = 0;
const kept = new Map(), seen = {}, drawn = {};

const get = (u) => fetch(u, { cache: "no-cache", signal: AbortSignal.timeout(20000) }).then(async (r) => (r.ok ? r.json() : Promise.reject(new Error((await r.json().catch(() => ({}))).error || "error " + r.status))));
const put = (id, html, key = html) => { if (drawn[id] !== key) { drawn[id] = key; $(id).innerHTML = html; } };

// names, faces, states
const seat = (id) => O.find((s) => s.id === id);
const name = (id) => (id === "owner" ? "You" : seat(id)?.name || id);
const dm = (id) => "dm-" + ["owner", id].sort().join("--");
const pair = (ch) => (ch.startsWith("dm-") ? ch.slice(3).split("--") : []);
const other = (ch) => (pair(ch).includes("owner") ? pair(ch).find((x) => x !== "owner") : "");
const label = (ch) => (other(ch) ? name(other(ch)) : pair(ch).length ? pair(ch).map(name).join(" and ") : "#" + ch);
const plain = (ch) => label(ch).replace(/^#/, "");
const href = (ch) => ROOT + "/" + (other(ch) || (ch.startsWith("dm-") ? ch : "room/" + ch));
const needs = (id) => [...H.needs, ...(H.read || [])].filter((n) => n.who === id);
const state = (id) => (needs(id).length ? "wait" : T.some((t) => t.seat === id) ? "think" : H.people?.[id]?.on ? "work" : "rest");
const pic = (id, st = state(id)) => face(id, st, seat(id)?.role);
const mug = (ch) => (ch.startsWith("dm-") ? pair(ch).filter((x) => x !== "owner").map((x) => pic(x)).join("") : `<span class="hash">#</span>`);

// words
const p2 = (n) => String(n).padStart(2, "0"), hm = (m) => { const d = new Date(m.ts); return p2(d.getHours()) + ":" + p2(d.getMinutes()); };
function day(m) {
  const d = new Date(m.ts), off = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(m.ts).setHours(0, 0, 0, 0)) / 864e5);
  return off === 0 ? "Today" : off === 1 ? "Yesterday" : d.toLocaleDateString("en-GB", { weekday: off < 7 ? "long" : undefined, day: "numeric", month: "long" });
}
const when = (m) => { const d = day(m); return d === "Today" ? hm(m) : d === "Yesterday" ? d : new Date(m.ts).toLocaleDateString("en-GB", { day: "numeric", month: "short" }); };
const peek = (m, own) => (m.from === "owner" ? "You: " : own || m.kind === "system" ? "" : name(m.from) + ": ") + ((m.text || "").replace(/https?:\/\/\S+/g, "(link)").replace(/\s+/g, " ").trim() || "sent a file");

// addresses
function read() {
  const [a, b] = location.pathname.slice(ROOT.length).split("/").filter(Boolean).map(decodeURIComponent), q = new URLSearchParams(location.search), at = +q.get("m") || 0;
  if ((q.get("q") || "").trim().length > 1) return { q: q.get("q").trim(), ch: "" };
  if (a === "all") return { all: true, ch: "", at };
  const ch = a === "room" ? b || "" : a ? (a.startsWith("dm-") ? a : dm(a)) : "";
  return { ch, at };
}
const key = (v) => (v.q ? "?" + v.q : v.all ? "*" : v.ch);
function go(url, replace) {
  if (url !== location.pathname + location.search) history[replace ? "replaceState" : "pushState"]({ in: !replace || !!history.state?.in }, "", url);
  show();
}

/** Opens what the address says; on the desk an empty address opens whoever waits, else the last conversation. */
function show() {
  V = read();
  if (!key(V) && !phone.matches) V = { ch: C ? first() : "", auto: true };
  if (V.ch) kind = other(V.ch) ? "agents" : "rooms";
  const k = key(V);
  if (!S || S.k !== k || V.at) {
    const old = V.at ? null : kept.get(k);
    S = { k, msgs: old?.msgs || [], more: old?.more || false, ready: !!old, unread: C?.find((c) => c.ch === V.ch)?.unread || 0, mark: 0, at: V.at };
    stuck = !V.at; fresh = 0; drawn.msgs = null; open = "";
  }
  document.body.classList.toggle("in", !!k && !!key(read()));
  if (document.activeElement !== $("find")) $("find").value = V.q || "";
  draw(); pull();
}
const first = () => rows("agents")[0]?.ch || "";

// reading
async function pull() {
  clearTimeout(timer);
  const s = S, v = V, last = s.msgs.at(-1)?.id;
  try {
    if (v.q) { if (!s.ready) { s.msgs = (await get("/api/chat/search?q=" + encodeURIComponent(v.q))).messages; s.ready = true; } }
    const at = v.q || !s.k ? "" : (v.ch ? "ch=" + encodeURIComponent(v.ch) : "recent=1") + (last ? "&after=" + last : s.at ? "&before=" + (s.at + 1) : "");
    const j = await get("/api/chat?" + at);
    trouble = j.degraded ? "Who is thinking cannot be read now." : "";
    C = j.channels; T = j.thinking || []; W = j.wakes?.today || {}; paused = !!j.paused;
    if (at) {
      const was = s.msgs.length;
      s.msgs = last ? s.msgs.concat(j.messages.filter((m) => m.id > last)) : j.messages;
      if (!last) s.more = j.more;
      if (!s.ready || (s.unread && last)) { const theirs = s.msgs.filter((m) => m.from !== "owner"); s.mark = s.unread ? theirs.at(-s.unread)?.id || 0 : s.mark; s.unread = 0; }
      if (last && s === S && !stuck) fresh += s.msgs.length - was;
      s.ready = true;
      if (!s.at) { kept.delete(s.k); kept.set(s.k, s); if (kept.size > 12) kept.delete(kept.keys().next().value); }
    }
  } catch (e) { trouble = "The chat does not answer: " + e.message; }
  if (s !== S) return;
  if (!s.k && !phone.matches && C && O.length) return show();
  draw(); seenIt();
  clearTimeout(timer);
  if (!document.hidden) timer = setTimeout(pull, 3000);
}
async function older() {
  const s = S;
  if (!s.more || s.early || !s.msgs.length || V.q) return;
  s.early = true;
  try {
    const j = await get("/api/chat?" + (V.ch ? "ch=" + encodeURIComponent(V.ch) : "recent=1") + "&before=" + s.msgs[0].id);
    s.msgs = j.messages.concat(s.msgs); s.more = j.more;
    if (s === S) { const log = $("log"), from = log.scrollHeight - log.scrollTop; drawn.msgs = null; draw(); log.scrollTop = log.scrollHeight - from; }
  } catch { /* the next scroll tries again */ }
  s.early = false;
}
function seenIt() {
  const c = C?.find((x) => x.ch === V.ch), last = S.msgs.at(-1)?.id;
  if (!c?.unread || !last || seen[c.ch] >= last || document.hidden || !stuck || (V.auto && !known && !picked)) return;
  seen[c.ch] = last; c.unread = 0;
  fetch("/api/chat/seen", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ch: c.ch, id: last }) }).catch(() => {});
}
let asking = false;
async function home() {
  if (asking) return;
  asking = true;
  const late = setTimeout(() => { if (!known) { missed = "Still asking who waits."; draw(); } }, 2000);
  try { H = await get("/api/home"); const now = known; known = true; missed = ""; parts(H.parts); if (!now && V.auto && !picked && performance.now() < 1500 && first() !== V.ch) show(); else draw(); seenIt(); }
  catch { missed = "Who waits cannot be read now."; draw(); }
  clearTimeout(late); asking = false;
}
async function team() {
  try { O = (await get("/api/org")).seats; if (V.auto && !V.ch) show(); else draw(); } catch { if (!O.length) setTimeout(team, 3000); }
}

// the list
function rows(k) {
  const have = (ch) => C?.find((c) => c.ch === ch) || { ch, unread: 0 };
  const seats = O.filter((s) => s.role !== "owner"), id = (c) => c.last?.id || 0;
  if (k === "agents") return seats.map((s) => have(dm(s.id))).sort((a, b) => { const x = needs(other(a.ch)), y = needs(other(b.ch)); return !!y.length - !!x.length || (x.length && x[0].t - y[0].t) || id(b) - id(a); });
  const rooms = [...new Set([...ROOMS, ...seats.filter((s) => s.role === "po").map((s) => s.id), ...(C || []).map((c) => c.ch).filter((c) => !c.startsWith("dm-"))])].map(have);
  return [...rooms.sort((a, b) => id(b) - id(a)), ...(C || []).filter((c) => pair(c.ch).length && !other(c.ch)).sort((a, b) => id(b) - id(a))];
}
const DOTS = `<i class="run" aria-hidden="true"></i>`;
function row(c, i, all) {
  const who = other(c.ch), n = who ? needs(who) : [], t = T.find((x) => x.ch === c.ch), two = pair(c.ch).length && !who;
  const line = n.length ? esc((n[0].name = name(who)) && HEAD[n[0].kind].replace(/^./, (x) => x.toUpperCase())) + " " + esc(n[0].text.replace(/\s+/g, " ").slice(0, 120)) : t ? `${esc(who ? "Thinking" : name(t.seat) + " is thinking")}${DOTS}` : c.last ? esc(peek(c.last, who)) : "No messages yet";
  const head = two && !(pair(all[i - 1]?.ch || "").length) ? `<li class="cap">Between agents</li>` : "";
  return `${head}<li><a class="row${n.length ? " hot" : ""}${t ? " thinks" : ""}${c.unread ? " new" : ""}${who && state(who) === "rest" ? " rest" : ""}" href="${href(c.ch)}"${c.ch === V.ch ? ` aria-current="page"` : ""}><span class="mug${two ? " two" : ""}">${mug(c.ch)}</span>` +
    `<b>${esc(plain(c.ch))}<em>${esc(who ? seat(who)?.area || "" : "")}</em></b><time>${c.last ? when(c.last) : ""}</time><span class="line">${line}</span>${c.unread ? `<span class="count" title="Not read yet">${c.unread}</span>` : ""}</a></li>`;
}
function drawList() {
  const ids = [...new Set([...H.needs, ...(H.read || [])].map((n) => n.who))].filter(seat), k = kind || "agents", L = rows(k);
  const one = ids.length === 1 && needs(ids[0])[0];
  put("waits", ids.length ? `<a href="${ROOT}/${esc(ids[0])}">${one ? esc(name(ids[0]) + " " + HEAD[one.kind]) : `${COUNT[ids.length] || ids.length} agents wait for you.`}</a>` : missed || (known && O.length ? "Nobody waits for you." : "Chat"));
  const news = (g) => rows(g).reduce((n, c) => n + (c.unread || 0), 0), tab = (g, t) => `<button role="tab" data-kind="${g}" aria-selected="${!V.all && k === g}">${t}${news(g) ? `<i>${news(g)} new</i>` : ""}</button>`;
  put("kinds", tab("agents", "Agents") + tab("rooms", "Channels") + `<a role="tab" href="${ROOT}/all" aria-selected="${!!V.all}">Everything</a>`);
  put("list", O.length && C ? L.map(row).join("") : `<li class="sys slow">${esc(trouble || "Still loading the conversations.")}</li>`);
  document.title = V.ch ? label(V.ch) : V.all ? "Everything" : "Chat";
  const hot = ids.length > 0;
  $("icon").href = "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="13" fill="#59646f"/><path d="M${hot ? "0" : "3"} 12h26v7H${hot ? 0 : 3}z" fill="${hot ? "#19cfe0" : "#39424b"}"/></svg>`);
}

// the conversation
const joined = (a, m) => a && a.from === m.from && a.ch === m.ch && a.kind === "msg" && m.kind === "msg" && m.re == null && day(a) === day(m) && new Date(m.ts) - new Date(a.ts) < GAP;
const KIND = [[/\.(mp3|ogg|oga|opus|m4a|wav|aac|flac)$/i, "audio"], [/\.(mp4|mov|webm|m4v)$/i, "video"]];
const TYPE = { mp3: "audio/mpeg", m4a: "audio/mp4", wav: "audio/wav", flac: "audio/flac", aac: "audio/aac", mp4: "video/mp4", mov: "video/mp4", m4v: "video/mp4", webm: "video/webm" };
function things(files) {
  return files?.length ? `<div class="files">${files.map((f) => {
    const url = "/api/chat/file/" + encodeURIComponent(f.id), what = KIND.find(([re]) => re.test(f.name))?.[1];
    if (f.mime.startsWith("image/")) return `<a class="pic" href="${url}" target="_blank" rel="noopener"><img src="${url}?thumb=1" alt="${esc(f.name)}"></a>`;
    const get = `<a href="${url}" download="${esc(f.name)}">${what ? "Save" : `<b>${esc(f.name)}</b> <i>${size(f.size)}</i>`}</a>`;
    return what ? `<div class="media"><button type="button" data-play="${what}" data-url="${url}" data-name="${esc(f.name)}"><b>Play</b> ${esc(f.name)} <i>${size(f.size)}</i></button>${get}</div>` : `<div class="file">${get}</div>`;
  }).join("")}</div>` : "";
}
function message(m, i, all) {
  const a = all[i - 1], byId = S.byId, first = day(m) !== (a && day(a)) ? `<li class="day">${esc(day(m))}</li>` : "", cut = m.id === S.mark ? `<li class="fresh">New</li>` : "";
  if (m.kind === "system") return first + `<li class="sys">${rich(m.text)}</li>`;
  const him = m.from === "owner", grp = !first && !cut && !V.q && joined(a, m), many = !other(V.ch), re = m.re == null ? null : byId.get(m.re);
  const who = !many || grp ? "" : `<p class="who">${him ? "" : `<a href="${ROOT}/${esc(m.from)}">${pic(m.from, "work")}<b>${esc(name(m.from))}</b></a>`}${him ? "<b>You</b>" : ""}${V.ch ? "" : ` <a class="where" href="${href(m.ch)}?m=${m.id}">in ${esc(other(m.ch) ? (him ? label(m.ch) + "'s chat" : "your chat") : label(m.ch))}</a>`}</p>`;
  const text = V.q ? mark(rich(m.text), V.q.split(/\s+/)) : rich(m.text);
  return `${first}${cut}<li class="msg${him ? " him" : ""}${grp ? " grp" : ""}" data-id="${m.id}"><time datetime="${esc(m.ts)}" title="${esc(new Date(m.ts).toLocaleString("en-GB"))}">${hm(m)}</time>${who}` +
    (m.re == null ? "" : `<p class="re">${re ? `To ${re.from === "owner" ? "your" : esc(name(re.from)) + "'s"} "${esc(re.text.replace(/\s+/g, " ").slice(0, 80))}"` : "To an earlier message"}</p>`) +
    `<div class="tx">${text}</div>${things(m.files)}<p class="acts">${V.q ? `<a href="${href(m.ch)}?m=${m.id}">Open there</a>` : V.ch ? `<button type="button" data-reply>Reply</button>` : ""}<button type="button" data-copy-all>Copy</button></p></li>`;
}
function drawTalk() {
  const s = S, log = $("log"), n = s.msgs.length, k = s.k + "|" + s.msgs[0]?.id + "|" + O.length;
  s.byId = new Map(s.msgs.map((m) => [m.id, m]));
  if (drawn.msgs !== k) { $("msgs").innerHTML = s.msgs.map(message).join(""); drawn.msgs = k; drawn.n = n; }
  else if (n > drawn.n) { $("msgs").insertAdjacentHTML("beforeend", s.msgs.slice(drawn.n).map((m, i) => message(m, drawn.n + i, s.msgs)).join("")); drawn.n = n; }
  const here = V.q ? [] : T.filter((t) => V.all || t.ch === V.ch);
  put("busy", !n ? `<li class="sys${s.ready || trouble ? "" : " slow"}">${trouble && !s.ready ? esc(trouble) : !s.ready ? (phone.matches && !s.k ? "" : "Still loading the messages.") : V.q ? "No message has " + esc(V.q) + "." : "No messages yet."}</li>` :
    here.map((t) => `<li class="thinks">${esc(name(t.seat))} ${t.state === "thinking" ? "is thinking" : "wakes up"}${DOTS}</li>`).join(""));
  if (stuck) log.scrollTop = log.scrollHeight;
  if (s.at && s.ready) { const li = log.querySelector(`[data-id="${s.at}"]`); s.at = 0; if (li) { li.scrollIntoView({ block: "center" }); li.classList.add("found"); } }
  $("newer").hidden = stuck || !n || V.q; $("newer").textContent = fresh ? `${fresh} new` : "Latest";
}
function drawHead() {
  const id = other(V.ch), t = T.find((x) => x.ch === V.ch), p = H.people?.[id];
  const line = V.q ? (S.ready ? `${S.msgs.length === 30 ? "The newest 30 messages" : S.msgs.length === 1 ? "One message" : S.msgs.length + " messages"} with these words` : "Looking") : V.all ? "Every conversation, as it happens" :
    t && id ? "Thinking" + DOTS : id ? esc(p?.line || seat(id)?.area || "") : pair(V.ch).length ? "Their own conversation" : V.ch === "harness" ? "How the machine works" : V.ch === "org" ? "Everyone who leads a project" : seat(V.ch) ? esc(name(V.ch) + "'s channel") : "";
  put("head", !S.k ? "" : `<button type="button" class="back" aria-label="All conversations"></button>${V.ch ? `<span class="mug${pair(V.ch).length && !id ? " two" : ""}">${mug(V.ch)}</span>` : ""}<h2>${esc(V.q ? "“" + V.q + "”" : V.all ? "Everything" : plain(V.ch))}</h2><p>${line}${paused ? " · Agents are paused, nobody wakes" : ""}${trouble && S.ready ? " · " + esc(trouble) : ""}</p>`);
}
function drawAsk() {
  const mine = V.ch && !V.q ? needs(other(V.ch)) : [], n = mine[0], box = $("ask");
  if (drawn.ask === (n?.id || "") + mine.length) return;
  drawn.ask = (n?.id || "") + mine.length; box.hidden = !n; box.className = "ask" + (n?.kind === "chat" ? " own" : "");
  if (!n) return box.replaceChildren();
  n.name = name(n.who);
  const own = n.kind === "chat", acts = own ? [["Got it", { act: "seen" }]] : n.options?.length ? n.options.map((o) => [o.label, { act: "pick", key: o.k }]) : BUTTONS[n.kind];
  box.innerHTML = `<h3>${esc(n.name + " " + HEAD[n.kind])}</h3>${own ? "" : `<div class="tx">${rich(n.text)}</div>`}${n.how ? `<pre>${esc(n.how)}</pre>` : ""}<p class="acts">${[...acts, ["Later", { act: "later" }]].map(([t], i) => `<button type="button"${i || own ? "" : ` class="yes"`} data-i="${i}">${esc(t)}</button>`).join("")}${mine.length > 1 ? `<i>${mine.length === 2 ? "One more waits" : (COUNT[mine.length - 1] || mine.length - 1) + " more wait"} after this.</i>` : ""}</p><p class="wrong"></p>`;
  box.onclick = async (e) => {
    const b = e.target.closest("[data-i]");
    if (!b) return;
    const what = [...acts, ["", { act: "later" }]][+b.dataset.i][1];
    if (what === "write") return write.answering(n);
    box.classList.add("busy");
    try { H = await answer(n.id, what); drawn.ask = null; draw(); pull(); } catch (x) { box.classList.remove("busy"); box.querySelector(".wrong").textContent = x.message; }
  };
}
function drawSide() {
  const id = other(V.ch), s = seat(id), out = [], block = (t, h) => h && out.push(`<section><h3>${t}</h3>${h}</section>`);
  const person = (x) => `<a href="${ROOT}/${esc(x)}">${pic(x)}<b>${esc(name(x))}</b></a>`;
  if (s) block(s.area || (s.role === "ceo" ? "Runs the whole team" : ""), `<p>${esc(s.about || "")}</p>`);
  else if (S.k) block("Who writes here", [...new Set(V.ch.startsWith("dm-") ? pair(V.ch) : S.msgs.map((m) => m.from))].filter(seat).filter((x) => x !== "owner").map(person).join(""));
  const files = V.q ? [] : S.msgs.flatMap((m) => m.files || []).reverse(), pics = files.filter((f) => f.mime.startsWith("image/")).slice(0, 6), rest = files.filter((f) => !f.mime.startsWith("image/")).slice(0, 4);
  block("Files here", files.length ? things([...pics, ...rest]) : "");
  const often = (n) => (n === 1 ? "once" : n === 2 ? "twice" : n + " times"), woken = Object.entries(W).filter(([x, n]) => n && (V.all || x === id));
  block("Woken by agents today", woken.map(([x, n]) => `<p>${esc(name(x))}, ${often(n)}</p>`).join(""));
  put("side", out.join(""));
}
function draw() {
  if (!V || !S) return;
  drawList(); drawHead(); drawTalk(); drawAsk(); drawSide();
  if (O.length || !V.ch) write.open(V.ch, V.ch ? label(V.ch) : "");
}

// pictures, sound and film open in the page
const view = document.body.appendChild(Object.assign(document.createElement("dialog"), { id: "view" }));
let shots = [], shot = 0;
function look(i) {
  shot = (i + shots.length) % shots.length;
  view.innerHTML = `<img src="${shots[shot]}" alt=""><p><a href="${shots[shot]}" target="_blank" rel="noopener">Open alone</a>${shots.length > 1 ? `<button data-step="-1">Before</button><button data-step="1">Next</button><i>${shot + 1} of ${shots.length}</i>` : ""}<button data-shut>Close</button></p>`;
  if (!view.open) view.showModal();
}
view.onclick = (e) => { const b = e.target.closest("[data-step]"); if (b) look(shot + +b.dataset.step); else if (!e.target.closest("a")) view.close(); };
view.onkeydown = (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) look(shot + d); };
async function play(b) {
  const { play: what, url, name: file } = b.dataset;
  b.disabled = true;
  try {
    const r = await fetch(url);
    if (!r.ok) throw 0;
    const type = TYPE[file.split(".").pop().toLowerCase()] || what + "/ogg", el = Object.assign(document.createElement(what), { controls: true, autoplay: true, playsInline: true, src: URL.createObjectURL(new Blob([await r.arrayBuffer()], { type })) });
    b.replaceWith(el);
  } catch { b.disabled = false; b.querySelector("b").textContent = "Cannot play"; }
}

// his hands
let open = "";
const write = writer($("write"), {
  seats: () => O.filter((s) => s.role !== "owner" && s.wake !== "pull"), name,
  sent(h) { if (h) H = h; stuck = true; pull(); home(); },
});
document.addEventListener("click", (e) => {
  const at = (s) => e.target.closest(s), a = at("a[href]"), li = at(".msg"), m = li && S.byId.get(+li.dataset.id);
  if (at(".pic")) { e.preventDefault(); const all = [...at("#msgs, #side").querySelectorAll(".pic")]; shots = all.map((x) => x.href); return look(all.indexOf(at(".pic"))); }
  if (a && a.origin === location.origin && !a.target && (a.pathname + "/").startsWith(ROOT + "/") && !e.metaKey && !e.ctrlKey && !e.shiftKey && !at("nav")) { e.preventDefault(); return go(a.pathname + a.search); }
  if (at("[data-kind]")) { kind = at("[data-kind]").dataset.kind; $("list").scrollTop = 0; if (V.all) V.ch = ""; return draw(); }
  if (at(".back")) return history.state?.in ? history.back() : go(ROOT, true);
  if (at("[data-play]")) return play(at("[data-play]"));
  if (at("[data-reply]")) return write.quote({ id: m.id, name: name(m.from), text: m.text });
  const copy = at("[data-copy-all]") || at("[data-copy]");
  if (copy) { const was = copy.textContent; return void copyText(copy.matches("[data-copy]") ? copy.nextElementSibling.textContent : m.text).then(() => "Copied", () => "Cannot copy").then((t) => { copy.textContent = t; setTimeout(() => (copy.textContent = was), 1500); }); }
  if (a || at("button") || String(getSelection())) return;
  $("msgs").querySelector(".msg.open")?.classList.remove("open");
  open = li && open !== li.dataset.id ? li.dataset.id : "";
  if (open) li.classList.add("open");
});
const log = $("log");
let was = 0, tall = "";
log.onscroll = () => {
  const now = log.clientHeight + "/" + log.scrollHeight, up = log.scrollTop < was - 2 && now === tall, end = log.scrollHeight - log.scrollTop - log.clientHeight < 40 || (stuck && !up);   // a picture that loads or a box that grows is not him scrolling up
  was = log.scrollTop; tall = now;
  if (end !== stuck) { stuck = end; if (end) { fresh = 0; seenIt(); } $("newer").hidden = end || V.q; $("newer").textContent = fresh ? `${fresh} new` : "Latest"; }
  if (log.scrollTop < 300) older();
};
$("newer").onclick = () => { stuck = true; fresh = 0; log.scrollTop = log.scrollHeight; $("newer").hidden = true; };
new ResizeObserver(() => stuck && (log.scrollTop = log.scrollHeight)).observe(log);
new ResizeObserver(() => stuck && (log.scrollTop = log.scrollHeight)).observe($("msgs"));
let wait = 0, from = "";
$("find").oninput = () => {
  clearTimeout(wait);
  wait = setTimeout(() => {
    const q = $("find").value.trim();
    if (q.length > 1) { if (!V.q) from = location.pathname; go(ROOT + "?q=" + encodeURIComponent(q), !!V.q); } else if (V.q) go(from || ROOT, true);
  }, 250);
};
addEventListener("keydown", (e) => {
  if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); $("find").focus(); }
  if (e.key === "Escape" && V.q) { $("find").blur(); $("find").value = ""; go(from || ROOT, true); }
});
addEventListener("popstate", show);
phone.addEventListener("change", show);
document.addEventListener("visibilitychange", () => { if (!document.hidden) { pull(); home(); } });
setInterval(() => document.hidden || home(), 10000);
setInterval(() => document.hidden || team(), 60000);
for (const e of ["pointerdown", "keydown", "wheel"]) addEventListener(e, () => (picked = true), { once: true, passive: true });
show(); team(); home();
