// Chat send across a channel switch (F21): a message sent with a chip whose upload is still running when he opens another
// channel still posts with its file id, and the other channel's box and draft are left as they were; the sent channel's draft goes.
// Run: node tests/test_chat_send_switch.js   (fixture API only: the upload answers only when the test lets it)
"use strict";
const assert = require("assert");
const { chromium, serveStatic } = require("./lib/browser");
const STATUS = { host: "fixture", sites: [], units: [], timers: [], docker: [], plans: [], drop: { files: [] }, verdict: { ok: true, problems: [], needs: [] } };
const ORG = { seats: [{ id: "owner", name: "You", role: "owner", parent: null, wake: null, match: null }], sessions: [], hidden: 0 };
const posts = [];
let release = null;

const api = serveStatic((u) => {
  if (u === "/api/status") return STATUS;
  if (u === "/api/org") return ORG;
  if (u === "/api/chat") return { messages: [], more: false, channels: [{ ch: "harness", unread: 0 }, { ch: "org", unread: 0 }], wakes: { cap: 12, today: {} } };
});
const statics = api.listeners("request")[0];
api.removeAllListeners("request");
api.on("request", (req, res) => {
  if (req.method !== "POST") return statics(req, res);
  const parts = [];
  req.on("data", (d) => parts.push(d));
  req.on("end", () => {
    const u = req.url.split("?")[0], json = (o) => { res.writeHead(200, { "Content-Type": "application/json" }); res.end(JSON.stringify(o)); };
    if (u === "/api/chat/upload") return new Promise((ok) => { release = ok; }).then(() => json({ id: "000000000000000a" }));
    if (u === "/api/chat/post") posts.push(JSON.parse(Buffer.concat(parts)));
    json({ id: 1, wakes: [] });
  });
});

const BOX = ".chat .compose textarea";
(async () => {
  await new Promise((ok) => api.listen(0, "127.0.0.1", ok));
  const base = "http://127.0.0.1:" + api.address().port;
  const b = await chromium.launch({ args: ["--disable-3d-apis", "--mute-audio"] });
  try {
    const p = await (await b.newContext({ viewport: { width: 1366, height: 768 } })).newPage(), errs = [];
    p.on("pageerror", (e) => errs.push(String(e)));
    await p.addInitScript(() => { if (!sessionStorage.seeded) { localStorage.setItem("chat.draft.org", "org draft"); sessionStorage.seeded = 1; } });
    await p.goto(base + "/#chat?ch=harness", { waitUntil: "load" });
    await p.waitForSelector(BOX, { timeout: 15000 });
    await p.waitForTimeout(600);
    await p.setInputFiles(".chat .compose input[type=file]", { name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("x") });
    await p.waitForFunction(() => document.querySelectorAll(".chat .compose .chip").length === 1, null, { timeout: 3000 });
    await p.focus(BOX);
    await p.keyboard.type("look");
    await p.keyboard.press("Enter");
    await new Promise((ok) => { const t = setInterval(() => { if (release) { clearInterval(t); ok(); } }, 20); });

    await p.click('.chat .chans [data-ch="org"]');
    await p.waitForFunction(() => document.querySelector(".chat .compose").dataset.to === "org" && document.querySelector(".chat .compose textarea").value === "org draft", null, { timeout: 5000 });
    release();
    await p.waitForFunction(() => !document.querySelector(".chat .compose button[type=submit]").disabled, null, { timeout: 5000 });
    await p.waitForTimeout(300);

    assert.deepStrictEqual(posts, [{ ch: "harness", text: "look", files: ["000000000000000a"] }], "the post carries the chip's file id although the channel changed");
    const st = await p.evaluate(() => [document.querySelector(".chat .compose textarea").value, localStorage.getItem("chat.draft.org"), localStorage.getItem("chat.draft.harness")]);
    assert.deepStrictEqual(st, ["org draft", "org draft", null], "the other channel's box and draft stay; the sent channel's draft goes");
    assert.deepStrictEqual(errs, [], "no page errors");
    console.log("ok · a send across a channel switch keeps its files and leaves the new channel's box alone");
  } finally { await b.close(); api.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
