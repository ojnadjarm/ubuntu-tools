// Boot at 400 px, warm load: no page error, the WebGL stage builds and draws; fixture API, no live services.
// Run: node tests/test_boot_longtask.js   (PWC = path to playwright-core; LT_W = viewport width, default 400)
"use strict";
const assert = require("assert");
const { chromium, serveStatic } = require("./lib/browser");
const W = +(process.env.LT_W || 400);
const now = new Date().toISOString();
const STATUS = {
  host: "fixture",
  sites: Array.from({ length: 6 }, (_, i) => ({ port: 9000 + i, path: "/", name: "site " + i, url: "http://fixture:" + (9000 + i) + "/", group: ["mine", "moodle", "metrics"][i % 3], state: "up", ms: 3 })),
  units: Array.from({ length: 6 }, (_, i) => ({ unit: "fixture-" + i + ".service", group: "fleet", active: "active", sub: "running", rss: 0 })),
  sparks: { cpu: { values: [5, 6, 7] } }, timers: [], docker: [], plans: [], drop: { files: [] }, errors: {},
  verdict: { ok: false, problems: [], asks: [], needs: [{ kind: "need", t: now, text: "fixture need" }] },
};

const srv = serveStatic((u) => u === "/api/status" ? STATUS : undefined, { "Cache-Control": "max-age=600" });

(async () => {
  await new Promise((ok) => srv.listen(0, "127.0.0.1", ok));
  const base = "http://127.0.0.1:" + srv.address().port;
  const b = await chromium.launch({ headless: true, args: ["--mute-audio"] });
  try {
    const p = await (await b.newContext({ viewport: { width: W, height: W < 800 ? 860 : 768 } })).newPage();
    const errs = [];
    p.on("pageerror", (e) => errs.push(String(e)));
    await p.goto(base + "/", { waitUntil: "load" });
    await p.waitForFunction(() => document.body.classList.contains("gl") || document.body.classList.contains("nogl"), null, { timeout: 15000 });
    await p.reload({ waitUntil: "load" });
    await p.waitForFunction(() => document.body.classList.contains("gl") && window.__stage.frames() > 0, null, { timeout: 30000 });
    assert.deepStrictEqual(errs, [], "no page errors");
    console.log(`ok boot at ${W} px: the stage draws, no page errors`);
  } finally {
    await b.close();
    srv.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
