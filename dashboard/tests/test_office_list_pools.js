// Staff list (F19): the seat tree lists the workers of every floor's desk pool, not only the CEO floor's. Pure, under node: no DOM.
// Run: node tests/test_office_list_pools.js
"use strict";
const assert = require("assert");
const path = require("path");
const { pathToFileURL } = require("url");
const FIX = require("./fixtures/office.json");
const ROOT = path.join(__dirname, "..");
require("module").registerHooks({ resolve: (spec, ctx, next) => next(spec.startsWith("/static/") ? pathToFileURL(path.join(ROOT, spec)).href : spec, ctx) });
globalThis.document ??= { querySelector: () => true, hidden: false, documentElement: { classList: { toggle() {} } }, addEventListener() {} };
const load = (f) => import(pathToFileURL(path.join(ROOT, "static", "next", "js", f)).href);

(async () => {
  const { build } = await load("office/model.js"), { list } = await load("office/overlay/list.js");
  const P = JSON.parse(JSON.stringify(FIX));
  P.floors = [{ id: "discord", name: "Discord", teams: ["discord", "operations"] }];
  P.sessions.push({ seat: null, parent: null, state: "working", since: 1794322500, pid: 2003, name: "T9103", cwd: "~", rank: "Worker", started_by: "discord-liaison" });
  const M = build(P, { needs: false }), pools = M.rooms.filter((r) => r.kind === "pool");
  assert.ok(pools.length > 1, "the fixture has a floor pool besides the CEO's");
  const h = list(M);
  for (const p of pools.flatMap((r) => r.people)) assert.ok(h.includes(`data-who="${p.id}"`), `list(M) holds pool worker ${p.id} (${p.room})`);
  console.log("ok 1 list: every desk pool's workers are listed");
})().catch((e) => { console.error(e); process.exit(1); });
