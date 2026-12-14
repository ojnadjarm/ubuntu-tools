// Office timestamps (code-review F25): time.js exports the one ms() parser; model.js and ceo/desk.js import it instead of copying it.
// Run: node tests/test_office_ms.js
"use strict";
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");

const JS = path.join(__dirname, "..", "static", "next", "js", "office");

(async () => {
  const { ms } = await import(pathToFileURL(path.join(JS, "time.js")).href);
  assert.strictEqual(typeof ms, "function", "time.js exports ms");
  assert.strictEqual(ms(1700000000), 1700000000000);
  assert.strictEqual(ms("1700000000"), 1700000000000);
  assert.strictEqual(ms("2026-11-10T15:00:00Z"), Date.parse("2026-11-10T15:00:00Z"));
  assert.ok(Number.isNaN(ms("junk")));
  for (const f of ["model.js", "ceo/desk.js"]) {
    const src = fs.readFileSync(path.join(JS, f), "utf8");
    assert.ok(!/const ms = /.test(src), `${f} has its own ms copy`);
    assert.ok(/import \{[^}]*\bms\b[^}]*\} from "\.{1,2}\/(\.\.\/)?(office\/)?time\.js"/.test(src), `${f} imports ms from time.js`);
  }
  const { tickets } = await import(pathToFileURL(path.join(JS, "ceo", "desk.js")).href);
  const rooms = [{ floor: 1, people: [{ id: "b", name: "B", kind: "agent", pose: "working", since: 1700000100 }, { id: "a", name: "A", kind: "agent", pose: "working", since: "junk" }] }];
  assert.deepStrictEqual(tickets(rooms).map((t) => t.id), ["a", "b"], "an unreadable since sorts as 0, first");
  console.log("ok test_office_ms");
})().catch((e) => { console.error(e); process.exit(1); });
