// One dropped file over the whole screen: picture, video, sound, text or PDF. Arrows and swipes step, a tap on a picture shows its real size.
import { el } from "./el.js";

const PLAIN = new Set(["markdown", "text", "code"]);
let box = null, at = null;

const src = (f) => "/files/" + f.path.split("/").map(encodeURIComponent).join("/");

function body(f, stage) {
  if (f.kind === "image") return el("img", { src: src(f), alt: f.name, onclick: () => stage.classList.toggle("real") });
  if (f.kind === "video") return el("video", { src: src(f), controls: true, autoplay: true, playsInline: true });
  if (f.kind === "audio") return el("audio", { src: src(f), controls: true });
  if (f.kind === "pdf") return el("iframe", { src: src(f), title: f.name });
  if (!PLAIN.has(f.kind)) return el("p", { textContent: "This kind of file has no preview. Download it to open it." });
  const prose = el("div", { className: "prose", textContent: "Reading…" });
  stage.classList.add("read");
  fetch(src(f) + "?md=1").then((r) => (r.ok ? r.text() : Promise.reject())).then((h) => (prose.innerHTML = h), () => (prose.textContent = "It could not be read."));
  return prose;
}

/** show(files, i, {step(i), close(), actions(file) -> nodes}) draws files[i]. */
export function show(files, i, how) {
  const f = files[i], step = (d) => files.length > 1 && how.step((i + d + files.length) % files.length);
  const stage = el("div", { className: "stagebox" });
  stage.append(body(f, stage));
  const next = el("div", { className: "view" },
    el("div", { className: "top" }, el("b", {}, files.length > 1 && el("i", { textContent: `${i + 1} of ${files.length}` }), f.name),
      el("a", { href: src(f) + "?dl=1", textContent: "Download" }), how.actions(f),
      el("button", { className: "wide", textContent: "Full screen", onclick: () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()) }),
      el("button", { textContent: "Close", onclick: how.close })),
    stage,
    files.length > 1 && el("button", { className: "step prev", ariaLabel: "Previous", onclick: () => step(-1) }),
    files.length > 1 && el("button", { className: "step next", ariaLabel: "Next", onclick: () => step(1) }));
  next.role = "dialog"; next.ariaLabel = f.name; next.tabIndex = -1;
  stage.onclick = (e) => e.target === stage && how.close();
  let from = null;
  stage.addEventListener("touchstart", (e) => (from = e.touches.length === 1 && !stage.classList.contains("real") && !stage.classList.contains("read") ? e.touches[0] : null), { passive: true });
  stage.addEventListener("touchend", (e) => {
    const t = e.changedTouches[0], dx = from ? t.clientX - from.clientX : 0;
    if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(t.clientY - from.clientY) && (visualViewport?.scale || 1) < 1.05) step(dx < 0 ? 1 : -1);
  }, { passive: true });
  box ? box.replaceWith(next) : document.body.append(next);
  box = next; at = { step, close: how.close };
  document.body.style.overflow = "hidden";
  next.focus({ preventScroll: true });
}

export function hide() {
  if (!box) return;
  if (document.fullscreenElement) document.exitFullscreen();
  box.remove(); box = at = null;
  document.body.style.overflow = "";
}

addEventListener("keydown", (e) => {
  if (!at || e.target.closest?.("video,audio")) return;
  if (e.key === "Escape") at.close();
  else if (e.key === "ArrowLeft") at.step(-1);
  else if (e.key === "ArrowRight") at.step(1);
});
