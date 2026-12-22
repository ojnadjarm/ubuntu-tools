// Sites: today's rows of /api/status, one light bar each. A site opens in a new tab, a page of the dashboard in this one.
import { words } from "./nav.js";
import { count, el, OUT } from "./el.js";
import { copyText } from "/static/js/ui/copy.js";

const $ = (id) => document.getElementById(id);
const GROUPS = [["mine", "Yours"], ["moodle", "Moodle"], ["metrics", "Machine"]];
const OWN = { "Dashboard": ["Home", "/new"], "Drop folder": ["Drop", "/new/drop"], "Health": ["Health", "/new/health"], "Finances": ["Finance", "/new/finance"] };
const NAMES = { "ailearning": "AI Learning" };
const EYE = 8644;   // the retired Dark Eye: its front still listens, so it would stand here as down for ever
const UNITS = { min: "minute", h: "hour", d: "day" };
const open = new Map();   // port -> its login, once he asked for it

const cap = (s) => s[0].toUpperCase() + s.slice(1);
const name = (s) => OWN[s.name]?.[0] || NAMES[s.name] || s.name;
const age = (s) => s.replace(/^(\d+) (min|h|d)$/, (_, n, u) => `${n} ${UNITS[u]}${n === "1" ? "" : "s"}`);
const speed = (ms) => (ms == null ? "" : ms < 100 ? "" : `, ${(ms / 1000).toFixed(1)} s to answer`);
const state = (s) => (s.state === "up" ? (!s.uptime ? "Up" : s.uptime === "0 min" ? "Just started" : "Up " + age(s.uptime)) + speed(s.ms) : s.state === "warn" ? "Answers with an error" + (/HTTP \d+/.exec(s.why || "") ? ", " + /HTTP \d+/.exec(s.why)[0] : "") : "Does not answer");

function login(s) {
  const c = open.get(s.port);
  if (!c) return el("button", { className: "more", textContent: "Test login", onclick: async (e) => {
    const r = await fetch("/api/sites/login?port=" + s.port).catch(() => null);
    if (!r?.ok) return void (e.target.textContent = r?.status === 403 ? "Only for your own login, at the https address" : "No login here");
    open.set(s.port, await r.json()); draw();
  } });
  const line = (label, value) => [el("dt", { textContent: label }), el("dd", {}, el("button", { title: "Copy", onclick: (e) => {
    const i = e.currentTarget.querySelector("i");
    copyText(value).then(() => (i.textContent = "Copied"), () => (i.textContent = "Not copied")).then(() => setTimeout(() => (i.textContent = "Copy"), 1500));
  } }, value, el("i", { textContent: "Copy" })))];
  return el("div", {}, el("dl", { className: "login" }, line("User", c.user), line("Password", c.password)),
    el("button", { className: "more", textContent: "Hide", onclick: () => { open.delete(s.port); draw(); } }));
}

const row = (s, name, says) => el("li", { className: s.state === "up" ? "" : "down" }, name, el("span", { textContent: says }));

function site(s, board) {
  return el("div", { className: "site" + (s.state === "up" ? "" : " down") },
    el("a", { ...OUT, ...(s.url ? { href: s.url } : {}) }, el("b", { textContent: name(s) }),
      s.group !== "other" && el("span", { textContent: cap(s.what) }), el("span", { className: "low", textContent: state(s) })),
    s.login && login(s), s.name === "ailearning" && board && el("a", { ...OUT, className: "more", href: board.url, textContent: "Lesson board" }));
}

let D = null;
function draw() {
  const rows = D.sites.filter((s) => s.group && !(s.port === EYE && s.state === "down")), others = rows.filter((s) => s.group === "other");
  const linked = (s) => s.group !== "other" || s.url;
  const main = rows.filter(linked), bad = rows.filter((s) => s.state !== "up"), board = (D.test_site || []).find((t) => /board/.test(t.url));
  $("head").replaceChildren(
    el("h1", { textContent: !bad.length ? "Every site is up." : bad.length === 1 ? name(bad[0]) + (bad[0].state === "warn" ? " answers with an error." : " does not answer.") : `${count(bad.length)} do not answer.` }),
    el("p", { textContent: !bad.length ? `${count(main.length)} to open.` : bad.length === 1 ? "The rest are up." : bad.map(name).join(", ") + "." }));
  $("groups").replaceChildren(...GROUPS.map(([g, title]) => {
    const list = main.filter((s) => s.group === g || (g === "metrics" && s.group === "other")), own = list.filter((s) => OWN[s.name]);
    const quiet = g === "metrics" ? others.filter((s) => !s.url) : [];
    return el("section", {}, el("h2", { textContent: title }), el("div", { className: "big" }, list.filter((s) => !OWN[s.name]).map((s) => site(s, board))),
      own.length > 0 && el("ul", { className: "small own" }, own.map((s) => row(s, el("a", { href: OWN[s.name][1], textContent: name(s) }), state(s)))),
      quiet.length > 0 && el("h2", { textContent: "Behind them, nothing to open" }),
      quiet.length > 0 && el("ul", { className: "small" }, quiet.map((s) => row(s, s.name, s.state === "up" ? age(s.uptime) : "Down"))));
  }));
}

async function poll() {
  if (document.hidden) return;
  try { const r = await fetch("/api/status"); if (r.ok) { D = await r.json(); draw(); } } catch { /* the next poll tries again */ }
}
document.addEventListener("visibilitychange", poll);
setInterval(poll, 30000);
poll();
fetch("/api/home").then((r) => r.json()).then((h) => words(h.parts), () => {});
