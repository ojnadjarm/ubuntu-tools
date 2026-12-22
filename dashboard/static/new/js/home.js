// The new Home: /api/home in words around the sphere. One need at a time, answered here.
import { words } from "./nav.js";
import { at, edgeX, place, show, sliceY } from "./stage.js";

const $ = (id) => document.getElementById(id), root = document.documentElement;
const phone = matchMedia("(max-width:899px)");
const HEAD = { pick: "needs your pick.", yes: "needs your yes.", go: "needs your go.", ask: "needs your answer.", chat: "needs your answer.", todo: "needs your hands.", failed: "hit a problem.", push: "needs your eyes." };
const COUNT = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
const BUTTONS = {
  yes: [["Yes", { act: "say", text: "Yes" }], ["No", { act: "say", text: "No" }]],
  go: [["Go", { act: "say", text: "go" }], ["Drop it", { act: "say", text: "drop" }]],
  ask: [["Answer", "write"]], chat: [["Answer", "write"]],
  todo: [["Done", { act: "seen" }]],
  failed: [["Fix it", { act: "fix" }], ["Got it", { act: "seen" }]],
  push: [["Got it", { act: "seen" }], ["Fix it", { act: "fix" }]],
};
let D = null, chosen = "", drawn = "";

function el(tag, props = {}, ...kids) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids.filter((k) => k != null));
  return e;
}
const OUT = { target: "_blank", rel: "noopener" };
const links = (text) => text.split(/(https?:\/\/[^\s)]+)/).map((p, i) => (i % 2 ? el("a", { ...OUT, href: p, textContent: p.replace(/^https?:\/\/[^/]+\/?/, "") || p }) : p));

// layout: the sphere where the picture has it, each name beside its slice
function layout() {
  const w = root.clientWidth, h = innerHeight;
  if (phone.matches) {
    const s = .5513 * Math.min(w, 480) / 400, r = $("room").getBoundingClientRect();
    place(s, w + 4, r.top + scrollY + r.height / 2 + 13, w <= 560);
  } else {
    const s = Math.min(w / 1920, h / 1080);
    place(s, w * CENTER, h / 2, false);
  }
  const box = $("room").getBoundingClientRect(), top = phone.matches ? box.top + scrollY : 0;
  const out = D?.needs.length ? +$("need").dataset.slice : -9;
  [...$("crew").children].forEach((li, i) => {
    const y = sliceY(i), [x, yy] = at(edgeX(y) + 40, y);
    li.style.top = yy - top + "px";
    li.style.left = phone.matches ? "" : x + "px";
    li.style.maxWidth = (phone.matches ? at(Math.abs(i - out) < 2 ? 545 : 2 * 1060 - edgeX(y), 0)[0] - 32 : w - x - 24) + "px";
  });
  const need = $("need");
  if (phone.matches) return (need.style.top = "");
  const i = need.dataset.slice || 4, want = at(0, sliceY(+i))[1] - 26 * Math.min(w / 1920, h / 1080);
  need.style.top = Math.max(h * .13, Math.min(want, $("shelf").offsetTop - need.offsetHeight - 28)) + "px";
}
const CENTER = 1060 / 1920;

function drawNeed(n, more) {
  const box = $("need"), id = n ? n.id + more : "calm" + D.working + D.machine.word;
  if (id === drawn) return;
  drawn = id;
  const fill = () => {
    box.classList.remove("busy");
    if (!n) {
      const w = D.working;
      box.replaceChildren(el("h1", { textContent: "Nothing needs you." }),
        el("p", { textContent: w ? `${COUNT[w] || w} agent${w === 1 ? " is" : "s are"} at work.` : "Everyone rests." }));
    } else {
      const picks = n.options.map((o) => [o.label, { act: "pick", key: o.k }]);
      const act = el("div", { className: "act" }, ...(picks.length ? picks : BUTTONS[n.kind]).map(([label, what], i) =>
        el("button", { className: i ? "" : "yes", textContent: label, onclick: () => (what === "write" ? write(n) : send(n, what)) })),
        el("a", { href: D.crew.find((p) => p.id === n.who)?.href || "/#chat" }, "Ask", el("span", { className: "who", textContent: " " + n.name })),
        el("button", { textContent: "Later", onclick: () => send(n, { act: "later" }) }));
      const head = `${n.name} ${HEAD[n.kind]}`, what = el("p", { className: "what", onclick: () => { what.classList.toggle("all"); layout(); } }, ...links(n.text));
      box.replaceChildren(...[el("h1", { textContent: head, className: head.length > 21 ? "long" : "" }), what, n.how && el("p", { className: "how", textContent: n.how }),
        more && el("p", { className: "next", textContent: more === 1 ? "One more waits after this." : `${COUNT[more] || more} more wait after this.` }), act].filter(Boolean));
    }
    box.dataset.slice = n ? D.crew.findIndex((p) => p.id === n.who) : 4;
    layout(); box.classList.remove("off");
  };
  if (!box.childElementCount) return fill();
  box.classList.add("off"); setTimeout(fill, 350);
}

function write(n) {
  const act = $("need").querySelector(".act"), t = el("textarea", { placeholder: "Your answer to " + n.name });
  const go = () => t.value.trim() && send(n, { act: "say", text: t.value });
  t.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); go(); } };
  act.replaceChildren(t, el("button", { className: "yes", textContent: "Send", onclick: go }), el("button", { textContent: "Back", onclick: () => { drawn = ""; draw(); } }));
  layout(); t.focus();
}

async function send(n, what) {
  const box = $("need");
  box.classList.add("busy");
  let said = "The dashboard does not answer. Try again.";
  try {
    const r = await fetch("/api/home/answer", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: n.id, ...what }) });
    const j = await r.json();
    if (r.ok) { chosen = ""; D = j; return draw(); }
    said = j.error || said;
  } catch { /* said already holds the reason */ }
  box.classList.remove("busy");
  box.querySelector(".wrong")?.remove();
  box.append(el("p", { className: "next wrong", textContent: said })); layout();
}

function draw() {
  const n = D.needs.find((x) => x.id === chosen) || D.needs[0], slice = n ? Math.max(0, D.crew.findIndex((p) => p.id === n.who)) : -1;
  $("crew").replaceChildren(...D.crew.map((p) => {
    const mine = p.hot && D.needs.find((x) => x.who === p.id), swap = mine && mine.who !== n.who;
    return el("li", { className: p.hot ? "hot" : p.on ? "" : "rest" },
      el(swap ? "button" : "a", swap ? { onclick: () => { chosen = mine.id; draw(); } } : { href: p.href },
        el("b", { textContent: p.name }), el("span", { className: "line", textContent: p.line }), el("span", { className: "short", textContent: p.short || p.line })));
  }));
  const row = (name, ...items) => [el("dt", { textContent: name }), el("dd", {}, ...items)];
  const m = D.machine;
  $("shelf").replaceChildren(
    ...row("Sites", ...D.sites.map((s) => el("a", { ...OUT, href: s.url, textContent: s.name }))),
    ...row("Drop", ...D.drops.map((d) => el("a", { ...(d.url.startsWith("/") ? {} : OUT), href: d.url }, d.name, el("em", { textContent: d.when })))),
    ...row("Machine", el("a", { href: "/new/vitals" }, m.word, el("em", {}, m.detail, m.more ? el("span", { className: "more", textContent: ", " + m.more }) : null))));
  words(D.parts);
  document.title = n ? `${n.name} ${HEAD[n.kind]}` : "Home";
  $("icon").href = "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="13" fill="#59646f"/><path d="M${n ? "0 12h26" : "3 12h26"}v7H${n ? 0 : 3}z" fill="${n ? "#19cfe0" : "#39424b"}"/></svg>`);
  drawNeed(n, D.needs.length - 1); layout(); show(D.crew, slice);
}

let busy = 0;
async function poll() {
  if (busy || document.hidden || $("need").classList.contains("busy")) return;
  busy = 1;
  try { const r = await fetch("/api/home"); if (r.ok) { D = await r.json(); draw(); } } catch { /* the next poll tries again */ }
  busy = 0;
}
addEventListener("resize", layout);
document.addEventListener("visibilitychange", poll);
document.fonts.ready.then(layout);
setInterval(poll, 10000);
layout(); poll();
