// The new Chat: safe message HTML, links that never open an old page, and a page that fills while /api/home is silent. Run: node tests/test_new_chat.js
"use strict";
const assert = require("assert"), path = require("path"), { chromium, serveStatic } = require("./lib/browser");
(async () => {
  const { rich, mark } = await import(path.join(__dirname, "../static/new/js/chat-text.js"));
  const here = new URL("https://box.example.ts.net:8498/new/chat"), html = (t) => rich(t, here);
  const href = (t) => /href="([^"]*)"/.exec(html(t))[1], old = "https://box.example.ts.net:8498/";
  assert.equal(html('<img src=x onerror="a()">'), "<p>&lt;img src=x onerror=&quot;a()&quot;&gt;</p>");
  assert.equal(html("- one\n- two"), "<ul><li>one</li><li>two</li></ul>");
  assert.match(html("so:\n```bash\na <b\n```\nend"), /<pre>a &lt;b<\/pre><\/div><p>end<\/p>$/);
  assert.equal(href(old + "#files?p=T12"), "/new/drop?p=T12");
  assert.equal(href(old + "#chat?ch=dm-owner--p1"), "/new/chat/dm-owner--p1");
  assert.equal(href(old + "#chat?ch=harness"), "/new/chat/room/harness");
  assert.equal(href(old + "#memory"), "/new/memory");
  assert.equal(href(old), "/new");
  assert.match(html("see https://example.test/a."), /href="https:\/\/example\.test\/a" target="_blank" rel="noopener"[^>]*>example\.test\/a<\/a>\.<\/p>$/);
  assert.equal(mark('<a href="/fix">fix</a>', ["fix"]), '<a href="/fix"><mark>fix</mark></a>');

  const msg = { id: 5, ch: "dm-owner--p1", from: "p1", kind: "msg", ts: "2026-12-22T10:00:00+01:00", text: "Hello", re: null };
  const API = { "/api/org": { seats: [{ id: "p1", name: "Wisp", area: "Games", role: "po" }] }, "/api/chat": { messages: [msg], more: false, thinking: [], channels: [{ ch: msg.ch, unread: 0, last: msg }] } };
  const srv = serveStatic((u) => API[u]).listen(0, "127.0.0.1"), b = await chromium.launch({ args: ["--mute-audio"] });
  await new Promise((r) => (srv.listening ? r() : srv.once("listening", r)));
  try {
    for (const width of [400, 1920]) {
      const page = await b.newPage({ viewport: { width, height: 900 } });
      await page.route("**/api/home", () => {});
      await page.route("**/new/chat/p1", (r) => r.fulfill({ path: path.join(__dirname, "../static/new/chat.html"), contentType: "text/html" }));
      await page.goto(`http://127.0.0.1:${srv.address().port}/new/chat/p1`);
      await page.waitForSelector(".msg >> text=Hello", { timeout: 5000 });
      await page.waitForSelector("#list .row", { state: "attached", timeout: 5000 });
      await page.waitForFunction(() => document.querySelector("#waits").textContent === "Still asking who waits.", null, { timeout: 5000 });
      await page.close();
    }
  } finally { await b.close(); srv.close(); srv.closeAllConnections(); }
  console.log("ok");
})().catch((e) => { console.error(e); process.exit(1); });
