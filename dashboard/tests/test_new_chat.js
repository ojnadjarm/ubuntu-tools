// The new Chat's message text: safe HTML, lists and code, and links that never open an old page. Run: node tests/test_new_chat.js
"use strict";
const assert = require("assert"), path = require("path");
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
  console.log("ok");
})().catch((e) => { console.error(e); process.exit(1); });
