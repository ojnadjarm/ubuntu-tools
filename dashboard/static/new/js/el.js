// el("a", {href, textContent}, ...children); OUT marks a link that leaves the dashboard.
export function el(tag, props = {}, ...kids) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids.flat().filter((k) => k != null && k !== false && k !== ""));
  return e;
}
export const OUT = { target: "_blank", rel: "noopener" };
const COUNT = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
export const count = (n) => COUNT[n] || String(n);
export const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
