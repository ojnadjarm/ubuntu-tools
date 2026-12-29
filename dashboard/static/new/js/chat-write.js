// The box he writes in: draft per conversation, files, a quoted message, @ names in a channel, and what the server said.
import { esc } from "./chat-text.js";
import { answer } from "./need.js";

const MAX_TEXT = 2000, MAX_FILES = 5, MAX_BYTES = 100 * 1024 * 1024, DRAFT = "chat.draft.";
const AT = /(?:^|[^\w@.-])@([a-z0-9-]*)$/i, NAMED = /(?<![\w@.-])@([a-z0-9][a-z0-9-]*)/g;
export const size = (n) => (n < 1024 ? n + " B" : n < 1048576 ? Math.round(n / 1024) + " KB" : (n / 1048576).toFixed(1).replace(".0", "") + " MB");

/** Wires `form`; env = {seats() he can wake, name(id), sent(home?)}. Returns {open, quote, answering, focus}. */
export function writer(form, env) {
  form.innerHTML = `<p class="quote" hidden><span></span><button type="button" data-unquote>Remove</button></p><ul class="chips" hidden></ul><ol class="names" role="listbox" hidden></ol>` +
    `<div class="box"><label title="Add files"><input type="file" multiple><span aria-hidden="true"></span><b class="sr">Add files</b></label><textarea rows="1" aria-label="Message"></textarea><button class="yes" type="submit">Send</button></div><p class="hint" role="status"></p>`;
  const $ = (s) => form.querySelector(s), box = $("textarea"), names = $(".names");
  let ch = "", label = "", files = [], quoted = null, need = null, busy = false, note = "", timer = 0, found = [], pos = 0;

  const save = () => { try { box.value ? localStorage.setItem(DRAFT + ch, box.value) : localStorage.removeItem(DRAFT + ch); } catch { /* private mode keeps no draft */ } };
  function draw() {
    const over = box.value.length > MAX_TEXT, woken = [...new Set([...box.value.toLowerCase().matchAll(NAMED)].map((m) => m[1]))].filter((id) => env.seats().some((s) => s.id === id));
    form.classList.toggle("full", !!box.value.trim() || files.length > 0);
    form.classList.toggle("busy", busy);
    $(".yes").disabled = busy || over;
    $(".quote").hidden = !quoted && !need;
    if (quoted || need) $(".quote span").innerHTML = (need ? "Your answer to " : "Reply to ") + `<b>${esc(quoted ? quoted.name : need.name)}</b> ${esc((quoted || need).text.replace(/\s+/g, " ").slice(0, 90))}`;
    $(".chips").hidden = !files.length;
    $(".chips").innerHTML = files.map((p, i) => `<li>${p.url ? `<img src="${p.url}" alt="">` : ""}<span>${esc(p.file.name)} <i>${size(p.file.size)}</i></span><button type="button" data-drop="${i}">Remove</button></li>`).join("");
    $(".hint").textContent = over ? `${box.value.length} characters, ${MAX_TEXT} fit in one message.` : note || (ch.startsWith("dm-") ? "" : woken.length ? `Wakes ${woken.map(env.name).join(", ")}.` : "Write @ and a name to wake that agent.");
    box.style.height = "auto"; box.style.height = box.scrollHeight + "px";
  }
  function say(text, keep) {
    note = text; clearTimeout(timer);
    if (!keep) timer = setTimeout(() => { note = ""; draw(); }, 6000);
    draw();
  }

  function look() {
    const m = ch.startsWith("dm-") ? null : AT.exec(box.value.slice(0, box.selectionStart)), q = m?.[1].toLowerCase();
    found = m ? env.seats().filter((s) => [s.id, s.name, s.area].some((x) => (" " + (x || "").toLowerCase()).replace(/-/g, " ").includes(" " + q.replace(/-/g, " ")))) : [];
    pos = 0; list();
  }
  function list() {
    names.hidden = !found.length;
    names.innerHTML = found.map((s, i) => `<li role="option" aria-selected="${i === pos}" data-id="${esc(s.id)}"><b>${esc(s.name)}</b> ${esc(s.area || "")}</li>`).join("");
    names.children[pos]?.scrollIntoView({ block: "nearest" });
  }
  function pick(id) {
    const at = box.selectionStart, head = box.value.slice(0, at).replace(/@[a-z0-9-]*$/i, "@" + id + " ");
    box.value = head + box.value.slice(at).replace(/^[\w-]*\s?/, "");
    box.setSelectionRange(head.length, head.length);
    found = []; list(); save(); draw(); box.focus();
  }

  function add(more) {
    const no = [];
    for (const file of more) {
      if (file.size > MAX_BYTES) no.push(file.name + " is over 100 MB");
      else if (files.length >= MAX_FILES) no.push(file.name + " does not fit, five files at most");
      else files.push({ file, url: file.type.startsWith("image/") ? URL.createObjectURL(file) : "", id: "" });
    }
    say(no.join(". "), true);
  }
  const clear = () => { files.forEach((p) => p.url && URL.revokeObjectURL(p.url)); files = []; };

  async function call(url, opt) {
    const r = await fetch(url, { method: "POST", ...opt }), j = await r.json().catch(() => ({}));
    if (r.ok) return j;
    throw new Error(j.held ? `Held back: ${j.held}. Nothing was sent.` : r.status === 403 ? "Not sent. Only your own login can write: open this page at its https address." : "Not sent: " + (j.error || "error " + r.status) + ".");
  }
  async function send() {
    const text = box.value.trim(), to = ch, mine = files, asked = need;
    if (busy || (!text && !mine.length) || text.length > MAX_TEXT) return;
    busy = true; draw();
    try {
      let home, said = "Sent.";
      for (const p of mine) if (!p.id) p.id = (await call("/api/chat/upload", { headers: { "Content-Type": "application/octet-stream", "X-File-Name": encodeURIComponent(p.file.name) }, body: p.file })).id;
      if (asked && !mine.length) home = await answer(asked.id, { act: "say", text });
      else {
        const j = await call("/api/chat/post", { headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ch: to, text, ...(mine.length && { files: mine.map((p) => p.id) }), ...(quoted && { re: quoted.id }) }) });
        const late = j.wakes.filter((w) => w.outcome === "refused").map((w) => env.name(w.seat)), up = j.wakes.filter((w) => w.outcome !== "refused").map((w) => env.name(w.seat));
        said = "Sent." + (up.length ? ` ${up.join(", ")} ${up.length > 1 ? "wake" : "wakes"} up.` : "") + (late.length ? ` ${late.join(", ")} cannot be reached now, the message waits.` : "") + (j.wakes.length ? "" : " Nobody was woken.");
        if (asked) home = await answer(asked.id, { act: "seen" });
      }
      try { localStorage.removeItem(DRAFT + to); } catch { /* no draft was kept */ }
      if (to === ch) { box.value = ""; quoted = need = null; clear(); }
      busy = false; say(said); env.sent(home);
    } catch (e) { busy = false; say(e.message, true); }
  }

  form.onsubmit = (e) => { e.preventDefault(); send(); };
  box.oninput = () => { note = ""; save(); look(); draw(); };
  box.onblur = () => { found = []; list(); document.body.classList.remove("typing"); };
  box.onfocus = () => document.body.classList.add("typing");
  box.onkeydown = (e) => {
    if (e.isComposing) return;
    if (found.length && ["ArrowDown", "ArrowUp"].includes(e.key)) { e.preventDefault(); pos = (pos + (e.key === "ArrowDown" ? 1 : found.length - 1)) % found.length; list(); }
    else if (found.length && ["Enter", "Tab"].includes(e.key)) { e.preventDefault(); pick(found[pos].id); }
    else if (e.key === "Escape") { if (found.length) { found = []; list(); } else if (!box.value) { quoted = need = null; draw(); } }
    else if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
  };
  names.onpointerdown = (e) => { const li = e.target.closest("li"); if (li) { e.preventDefault(); pick(li.dataset.id); } };
  form.onclick = (e) => {
    const d = e.target.closest("[data-drop]");
    if (d) { const [p] = files.splice(+d.dataset.drop, 1); if (p.url) URL.revokeObjectURL(p.url); draw(); }
    if (e.target.closest("[data-unquote]")) { quoted = need = null; draw(); box.focus(); }
  };
  $("input").onchange = (e) => { add([...e.target.files]); e.target.value = ""; };
  box.onpaste = (e) => { const got = [...e.clipboardData.files]; if (got.length) { if (!e.clipboardData.getData("text/plain")) e.preventDefault(); add(got); } };
  const zone = form.parentElement, holds = (e) => !form.hidden && e.dataTransfer?.types.includes("Files");
  zone.ondragover = (e) => { if (holds(e)) { e.preventDefault(); zone.classList.add("over"); } };
  zone.ondragleave = (e) => { if (!zone.contains(e.relatedTarget)) zone.classList.remove("over"); };
  zone.ondrop = (e) => { zone.classList.remove("over"); if (holds(e)) { e.preventDefault(); add([...e.dataTransfer.files]); } };

  return {
    /** Shows the box for channel c named n; a new channel brings its own draft. */
    open(c, n) {
      if (c === ch && n === label) return;
      if (c !== ch) { clear(); quoted = need = null; note = ""; found = []; list(); try { box.value = localStorage.getItem(DRAFT + c) || ""; } catch { box.value = ""; } }
      ch = c; label = n; box.placeholder = "Write to " + n; form.hidden = !c; draw();
    },
    quote(m) { quoted = m; need = null; draw(); box.focus(); },
    answering(n) { need = n; quoted = null; draw(); box.focus(); },
  };
}
