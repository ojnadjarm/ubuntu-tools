// What the Machine pages share: elements, words for times, the bar's true words.
import { when } from "/static/js/core/fmt.js";
import { words } from "./nav.js";

export { when };
export const $ = (id) => document.getElementById(id);
export const OUT = { target: "_blank", rel: "noopener" };
export const DM = "dm-orchestrator--owner";

export function el(tag, props = {}, ...kids) {
  const { style, ...rest } = props, e = Object.assign(document.createElement(tag), rest);
  if (style) e.style.cssText = style;
  e.append(...kids.flat().filter((k) => k != null && k !== false));
  return e;
}

export async function get(url, opts) {
  const r = await fetch(url, opts), j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || j.held || "The dashboard does not answer.");
  return j;
}

const COUNT = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
export const count = (n) => COUNT[n] || String(n);
export const many = (n, one, more = one + "s") => `${n} ${n === 1 ? one : more}`;

/** How long since a unix time or an ISO string: 14 min, 5 hours, 2 days. */
export function age(t) {
  const s = Date.now() / 1000 - (typeof t === "number" ? t : Date.parse(t) / 1000);
  return s < 5400 ? many(Math.max(1, Math.round(s / 60)), "minute") : s < 172800 ? many(Math.round(s / 3600), "hour") : many(Math.round(s / 86400), "day");
}

/** Runs fn now, every `ms` while the page is seen, and when he comes back to it. */
export function live(fn, ms) {
  const tick = () => document.hidden || fn();
  setInterval(tick, ms); document.addEventListener("visibilitychange", tick); tick();
}

get("/api/home").then((h) => words(h.parts), () => {});
