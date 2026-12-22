// Vitals: one sentence on the machine from /api/status, then what is behind it.
import { $, DM, OUT, age, count, el, get, live, many, when } from "./kit.js";
import { size } from "/static/js/core/fmt.js";

const TRACES = [
  ["cpu", "Processor", (v) => `${Math.round(v)}%`, 100],
  ["ram", "Memory", (v) => `${Math.round(v)}%`, 100],
  ["io", "Disk traffic", (v) => (v < 1000 ? `${Math.round(v)} KB/s` : `${(v / 1024).toFixed(1)} MB/s`)],
  ["net", "Network", (v) => (v < 1000 ? `${Math.round(v)} kbit/s` : `${(v / 1000).toFixed(1)} Mbit/s`)],
];
const SYSTEM = /^(ubuntu-insights-|launchpadlib-|snap\.)/;
let D = null, sent = false;

const nice = (unit) => unit.replace(/\.(service|timer)$/, "").replace(/^agent@/, "").replace(/[@_-]/g, " ");
const at = (t) => { const w = when(t); return /^\d/.test(w) && w.includes(":") ? "today at " + w : w.replace(/ (?=\d\d:)/, " at "); };
const plain = (text) => text.split(/ — | \(|: /)[0];
const fact = (s, k) => (D.status.sections?.[s]?.[k] || {}).value || "";
const num = (s) => (/\d+/.exec(s) || [""])[0];

function troubles() {
  const out = [];
  for (const [s, items] of Object.entries(D.status.sections || {})) for (const [k, v] of Object.entries(items)) if (v.state === "FAIL") out.push({ s, k, v: v.value });
  return out;
}

function why(t) {
  const names = t.k === "failed_units" ? [...t.v.matchAll(/(?:user:|system:)?([\w@.:\\-]+\.(?:service|timer))/g)].map((m) => m[1]) : [];
  if (!names.length) return [`${t.s}, ${t.k.replace(/_/g, " ")}: ${t.v}.`];
  return names.map((u) => {
    const f = (D.failures || []).find((r) => r.what === u), next = (D.timers || []).find((x) => x.activates === u)?.next;
    return `${nice(u)} stopped with an error${f?.last ? " " + at(f.last) : ""}.` + (next ? ` It runs again ${at(next)}.` : "");
  });
}

function say() {
  const T = troubles(), n = T.length === 1 && T[0].k === "failed_units" ? +num(T[0].v) || 1 : 0, box = $("say");
  const head = !D.status.sections ? "No reading from the machine." : !T.length ? "The machine runs well."
    : n ? `${count(n)} service${n === 1 ? "" : "s"} failed.` : T.length === 1 ? `${T[0].s[0].toUpperCase() + T[0].s.slice(1)} needs a look.` : `${count(T.length)} things need a look.`;
  const boot = fact("host", "reboot_required"), told = T.flatMap(why);
  const calm = [num(fact("resources", "temp_max")) + "°", `${Math.round(num(fact("resources", "ram_available")) / 1024)} GB of memory free`, `disk ${num(fact("resources", "disk_root"))}% full`].join(", ");
  const fix = el("button", { className: "yes", textContent: "Have it fixed", onclick: async () => {
    fix.disabled = true;
    try {
      await get("/api/chat/post", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ch: DM, text: "Please look into this and fix it: " + T.map((t) => `${t.k.replace(/_/g, " ")} ${t.v}`).join("; ") }) });
      sent = true; say();
    } catch (e) { fix.disabled = false; box.querySelector(".wrong")?.remove(); box.querySelector(".act").after(el("p", { className: "wrong", textContent: e.message === "owner only" ? "Only your own login can ask. Open this page at its https address." : e.message })); }
  } });
  box.replaceChildren(...[
    el("h1", { textContent: head }),
    ...told.map((t) => el("p", { textContent: t })),
    boot && !/^(none|n\/a)/.test(boot) && el("p", { textContent: `It waits for a restart: ${boot}.` }),
    D.status.sections && el("p", { textContent: (T.length ? "The rest is fine: " : "") + calm + "." }),
    sent && el("p", { className: "soft", textContent: "DarkSaddler has it and will answer in your chat." }),
    T.length && !sent && el("div", { className: "act" }, fix, el("a", { href: "#failed", textContent: "What failed" })),
    el("div", { className: "to" }, ...LISTS().map(([id, name, n]) => el("a", { href: "#" + id }, name, el("em", { textContent: n }))),
      el("a", { ...OUT, href: `https://${new URL(D.netdata).hostname}:8499/` }, "Live metrics", el("em", { textContent: "Netdata" }))),
  ].filter(Boolean));
  document.title = head.replace(/\.$/, "");
}

const mine = () => (D.units || []).filter((u) => u.group !== "desktop"), ports = () => (D.sites || []).filter((s) => !s.group || s.group === "other" || s.state === "stray");
const LISTS = () => [["failed", "Failed today", (D.failures || []).length], ["services", "Services", mine().length], ["timers", "Timers", (D.timers || []).filter((t) => !SYSTEM.test(t.unit)).length], ["ports", "Ports", ports().length]];

function traces(at = -1) {
  const box = $("traces");
  if (!box.childElementCount) {
    box.append(...TRACES.map(([k, name]) => el("div", { className: "trace", id: "t-" + k }, el("div", {}, el("h2", { textContent: name }), el("b"), el("small")), el("div", { className: "plates" }))),
      el("p", { className: "scale" }, el("span", { textContent: "30 minutes ago" }), el("span", { id: "at", textContent: "now" })));
    const probe = (e) => {
      const p = box.querySelector(".plates").getBoundingClientRect(), n = box.querySelector(".plates").childElementCount, i = Math.floor((e.clientX - p.left) / p.width * n);
      traces(i >= 0 && i < n ? i : -1);
    };
    box.onpointermove = probe; box.onpointerdown = probe; box.onpointerleave = () => traces();
  }
  box.classList.toggle("probing", at >= 0);
  let n = 0;
  for (const [k, , say, max] of TRACES) {
    const v = D.sparks?.[k]?.values || [], row = $("t-" + k), plates = row.querySelector(".plates"), top = max || Math.max(...v, 1);
    n = Math.max(n, v.length);
    while (plates.childElementCount < v.length) plates.append(el("i"));
    while (plates.childElementCount > v.length) plates.lastChild.remove();
    [...plates.children].forEach((p, i) => { p.style.setProperty("--v", Math.min(1, v[i] / top)); p.className = i === at ? "at" : ""; });
    row.querySelector("b").textContent = v.length ? say(v[at] ?? v[v.length - 1]) : "no reading";
    row.querySelector("small").textContent = v.length ? `${say(Math.min(...v))} to ${say(Math.max(...v))}` : "Netdata does not answer";
  }
  const m = at < 0 || n < 2 ? 0 : Math.round((n - 1 - at) * 30 / (n - 1));
  $("at").textContent = m ? `at the light plate: ${many(m, "minute")} ago` : "now";
}

function facts() {
  const hot = (s, k) => ["FAIL", "WARN"].includes(D.status.sections?.[s]?.[k]?.state), g = (s) => Math.round(num(s) / 1024);
  const ram = fact("resources", "ram_available").match(/\d+/g) || [0, 0], stacks = Object.values(D.status.sections?.docker || {});
  const rows = [
    ["Heat", num(fact("resources", "temp_max")) + "°", `load ${fact("host", "load").split(" ")[0]} on ${D.nproc} cores`, hot("resources", "temp_max")],
    ["Memory", `${g(ram[0])} GB free`, `of ${g(ram[1])} GB, swap ${num(fact("resources", "swap"))}%`, hot("resources", "ram_available")],
    ["Disk", (/(\d+)G/.exec(fact("resources", "disk_root")) || ["", "?"])[1] + " GB free", `${num(fact("resources", "disk_root"))}% full, wear ${fact("disk", "percent_used")}`, hot("resources", "disk_root") || hot("disk", "smart")],
    ["Battery", fact("power", "battery"), `${fact("power", "source") === "AC" ? "on the charger" : "on battery"}, holds ${num(fact("power", "battery_health"))}% of new`, hot("power", "battery")],
    ["Backup", fact("agents", "backup_age").split(" (")[0] + " ago", "to the USB stick", hot("agents", "backup_age")],
    ["Running for", fact("host", "uptime").split(", ").slice(0, 2).join(", "), /^(none|n\/a|)$/.test(fact("host", "reboot_required")) ? "no restart needed" : "waits for a restart", hot("host", "reboot_required")],
    ["Network", fact("network", "internet") === "reachable" ? "Online" : "Offline", fact("network", "wifi_ssid"), hot("network", "internet") || hot("network", "tailscale")],
    ["Moodle and Docker", `${stacks.filter((s) => s.state === "OK").length} of ${stacks.length} up`, many((D.docker || []).length, "container"), stacks.some((s) => s.state !== "OK")],
  ];
  $("facts").replaceChildren(...rows.map(([k, v, more, bad]) => el("div", { className: bad ? "hot" : "" }, el("dt", { textContent: k }), el("dd", {}, v, el("span", { textContent: more })))));
}

const row = (name, more, right, cls = "", full = "") => el("li", { className: cls, title: full }, el("div", {}, el("b", { textContent: name }), more && el("span", { textContent: more })), el("div", { className: "r" }, right));
const list = (id, name, note, rows, ...more) => el("section", { id }, el("h2", {}, name, el("em", { textContent: note })), el("ul", { className: "rows" }, ...rows.slice(0, 6)), fold(id + "-rest", `${rows.length - 6} more`, rows.slice(6)), ...more);
const fold = (key, name, rows) => rows.length && el("details", { id: key, open: !!$(key)?.open }, el("summary", { textContent: name }), el("ul", { className: "rows" }, ...rows));

function lists() {
  const SRC = { unit: "service", check: "ticket check", ci: "tests", need: "waited for you", audit: "agents", error: "no reading" };
  const NOTE = (s) => s.replace(/.* · failed now/, "still failed").replace("exit-code", "stopped with an error").replace(/^rc \d+$/, "did not pass");
  const failed = (r) => row(r.source === "unit" ? nice(r.what) : r.what, [SRC[r.source] || r.source, r.note && NOTE(r.note), !r.ours && "not ours"].filter(Boolean).join(", "),
    [r.n > 1 ? `${r.n} times${r.last ? ", " : ""}` : "", r.last ? when(r.last) : ""].join(""), /failed now/.test(r.note) ? "hot" : r.dim ? "off" : "", r.what);
  const F = D.failures || [];
  const unit = (u) => row(nice(u.unit), plain(u.what), u.active === "failed" ? "failed" : [u.rss && size(u.rss) + ", ", "up " + age(u.since)].join(""), u.active === "failed" ? "hot" : "", `${u.unit}: ${u.what}`);
  const fresh = (u) => (u.active === "failed" ? Infinity : Date.parse(u.since) || 0);
  const U = mine().sort((a, b) => fresh(b) - fresh(a)), desk = (D.units || []).filter((u) => u.group === "desktop"), today = U.filter((u) => Date.now() - Date.parse(u.since) < 864e5).length;
  const timer = (t) => row(nice(t.unit), t.every || "", t.next ? "next " + when(t.next) : "not planned", t.next ? "" : "off", `${t.unit}, last ${when(t.last)}`);
  const X = D.timers || [];
  const port = (s) => row(s.state === "stray" ? `${s.proc || "Something"} on ${s.port}` : s.name, s.state === "stray" ? `nobody's: ${s.unit || "no service"}${s.pid ? `, process ${s.pid}` : ""}` : [s.what, s.unit && nice(s.unit)].filter(Boolean).join(", "),
    `${s.state === "up" ? "" : s.state === "stray" ? "stray, " : s.state + ", "}${s.state === "stray" ? "" : ":" + s.port + ", "}${s.uptime}`, s.state === "down" ? "hot" : "");
  const P = ports().sort((a, b) => (b.state === "stray") - (a.state === "stray")), stray = P.filter((s) => s.state === "stray").length;
  $("lists").replaceChildren(
    list("failed", "Failed today", F.length ? "in the last 24 hours" : "nothing in the last 24 hours", F.filter((r) => !r.dim).concat(F.filter((r) => r.dim)).map(failed)),
    list("services", "Services", today ? `${count(today).toLowerCase()} started again in the last 24 hours, newest first` : "none restarted today", U.map(unit), fold("desk", `${desk.length} more of the desktop`, desk.map(unit))),
    list("timers", "Timers", "what runs by itself, next first", X.filter((t) => !SYSTEM.test(t.unit)).map(timer), fold("sys", `${X.filter((t) => SYSTEM.test(t.unit)).length} more of the system`, X.filter((t) => SYSTEM.test(t.unit)).map(timer))),
    list("ports", "Ports", stray ? `${stray} without an owner, usually something left running` : "every one has an owner", P.map(port)));
}

live(async () => {
  try { D = await get("/api/status"); } catch (e) { if (!D) $("say").replaceChildren(el("h1", { textContent: "No answer." }), el("p", { textContent: "The dashboard does not answer. This page tries again by itself." })); return; }
  say(); traces(); facts(); lists();
  if (location.hash && !scrollY) document.querySelector(location.hash)?.scrollIntoView();
}, 30000);
