// Terminal: his own shell, served by its own front on :8476 (his login only), in the new frame.
import { $, OUT, el, get } from "./kit.js";

const host = location.hostname.endsWith(".ts.net") ? location.hostname : new URL((await get("/api/status")).voice_url).hostname;
const url = `https://${host}:8476/new.html`;
$("room").append(el("iframe", { src: url, title: "Terminal", allow: "clipboard-read; clipboard-write" }),
  el("p", {}, "Your shell on the laptop. ", el("a", { ...OUT, href: url, textContent: "Open it alone" })));

// the phone keyboard takes a third of the height or more; the bar gives its place to the shell
let tall = innerHeight, wide = innerWidth;
addEventListener("resize", () => {
  if (innerWidth !== wide) { wide = innerWidth; tall = innerHeight; }
  tall = Math.max(tall, innerHeight);
  document.body.classList.toggle("typing", innerHeight < tall * .75);
});
