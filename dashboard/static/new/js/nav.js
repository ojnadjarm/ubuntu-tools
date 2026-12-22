// The tab bar of the new dashboard. A page has <nav data-on="Health"></nav>, shell.css and this module; it may stand on another port of this machine.
const BASE = new URL(import.meta.url).origin;
const TABS = [
  ["Home", "/new"],
  ["Team", "/new/office", ["Office", "/new/office", "office"], ["Chat", "/new/chat", "chat"]],
  ["Sites", "/new/sites", ["Sites", "/new/sites", "sites"], ["Drop", "/new/drop", "drop"]],
  ["Health", "/new/health"],
  ["Finance", "/new/finance"],
  ["Machine", "/new/vitals", ["Vitals", "/new/vitals", "vitals"], ["Terminal", "/new/terminal"], ["Vault", "/new/vault"], ["Memory", "/new/memory", "memory"], ["Style", "/new/style"]],
];
const nav = document.querySelector("nav[data-on]"), veil = document.createElement("div"), phone = matchMedia("(max-width:899px)");
const link = (href, text) => Object.assign(document.createElement("a"), { href: BASE + href, textContent: text });

/** Puts a true word under each part: {office: "5 at work", ...}. */
export function words(parts) {
  for (const i of nav.querySelectorAll("i")) i.textContent = parts[i.dataset.part] || "";
}

// point at a tab and every part shows; on the phone a tap opens its own
function open(tab) {
  document.body.classList.toggle("open", !!tab);
  for (const d of nav.children) d.classList.toggle("at", d === tab);
}

for (const [name, href, ...parts] of TABS) {
  const top = link(href, name), tab = document.createElement("div");
  top.className = "top";
  tab.append(top);
  if (name === nav.dataset.on) { tab.className = "on"; top.setAttribute("aria-current", "page"); }
  if (parts.length) {
    const list = document.createElement("ul");
    for (const [label, to, key] of parts) {
      const li = document.createElement("li"), a = link(to, label), i = document.createElement("i");
      i.dataset.part = key || ""; a.append(i); li.append(a); list.append(li);
    }
    tab.append(list);
    let how = "";
    top.onpointerdown = (e) => (how = e.pointerType);
    top.onclick = (e) => { if (how !== "mouse" || phone.matches) { e.preventDefault(); open(tab.classList.contains("at") ? null : tab); } how = ""; };
  }
  tab.onpointerenter = (e) => { if (e.pointerType === "mouse" && !phone.matches) open(parts.length || document.body.classList.contains("open") ? tab : null); };
  nav.append(tab);
}
nav.setAttribute("aria-label", "Pages");
nav.onpointerleave = (e) => e.pointerType === "mouse" && !phone.matches && open(null);
veil.className = "veil"; veil.onclick = () => open(null);
nav.before(veil);
addEventListener("keydown", (e) => e.key === "Escape" && open(null));
