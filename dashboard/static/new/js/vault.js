// Vault: names, classes, ages and uses from /api/secrets, never a value. Adding and replacing happen on the vault's own page.
import { $, OUT, el, get, many, when } from "./kit.js";

const CLASS = {
  critical: ["Critical", "Each use waits for a yes, yours or the orchestrator's."],
  ruled: ["Ruled", "Free inside its rule. Outside it, the agent asks first."],
  free: ["Free", "Any agent may use it. Every use is written down."],
};
const STATE = { file: "still a plain file", empty: "no value yet" };
const door = (url) => url.replace("/vault/", "/vault/new/");
const by = (s) => s.who.map((w) => (w.ticket || w.agent || "no lease") + (w.result && w.result !== "ok" ? ` (${w.result})` : "")).join(", ");

function row(s) {
  const sealed = s.state === "sealed", facts = [
    s.since ? `${sealed ? "Sealed" : "Changed"} ${when(s.since)}.` : "",
    s.uses_7d ? `${many(s.uses_7d, "use")} in 7 days.` : "Not used in 7 days.",
    s.refusals_7d ? `${many(s.refusals_7d, "time")} refused.` : "",
    s.who.length ? `Last by ${by(s)}.` : ""];
  return el("details", { className: sealed ? "" : "hot" },
    el("summary", {}, el("div", {}, el("b", { textContent: s.name }), el("span", { textContent: s.used_in })),
      el("div", { className: "r", textContent: sealed ? (s.last_used ? `used ${when(s.last_used)}` : "never used") : STATE[s.state] })),
    el("div", { className: "in" }, el("p", { textContent: facts.filter(Boolean).join(" ") }),
      el("div", { className: "act" }, el("a", { href: door(s.replace), textContent: sealed ? "Replace the value" : "Seal a value" }),
        s.reissue ? el("a", { ...OUT, href: s.reissue, textContent: "Make a new one at its site" }) : "")));
}

try {
  const { secrets } = await get("/api/secrets"), open = secrets.filter((s) => s.state !== "sealed").length;
  const refused = secrets.reduce((n, s) => n + s.refusals_7d, 0), uses = secrets.reduce((n, s) => n + s.uses_7d, 0);
  $("head").textContent = open ? `${many(open, "secret")} not sealed yet.` : `All ${secrets.length} secrets are sealed.`;
  $("about").textContent = `Agents used them ${many(uses, "time")} in 7 days, and ${refused ? `were refused ${many(refused, "time")}` : "none was refused"}.`;
  $("list").append(...Object.entries(CLASS).map(([c, [name, why]]) => {
    const rows = secrets.filter((s) => s.class === c).sort((a, b) => (a.state === "sealed") - (b.state === "sealed") || (b.last_used || 0) - (a.last_used || 0));
    return rows.length ? el("section", {}, el("h2", {}, name, el("em", { textContent: rows.length })), el("p", { textContent: why }), el("div", { className: "rows" }, ...rows.map(row))) : "";
  }));
} catch (e) { $("head").textContent = "The vault does not answer."; $("about").textContent = e.message; }
