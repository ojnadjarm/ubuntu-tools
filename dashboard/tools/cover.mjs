// The photo of a dropped page for /new/drop: node tools/cover.mjs <url> <out.jpg>. An empty file means the page would not open.
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const dir = path.join(path.dirname(process.execPath), '..', 'lib', 'node_modules', '@playwright/mcp/node_modules/playwright-core');
const { chromium } = createRequire(path.join(dir, 'package.json'))(dir);
const [url, out] = process.argv.slice(2);
const b = await chromium.launch({ headless: true, args: ['--mute-audio'] });
try {
  const p = await (await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: .75 })).newPage();
  await p.goto(url, { waitUntil: 'load', timeout: 30000 });
  await p.waitForTimeout(5000);
  await p.screenshot({ path: out + '.tmp.jpg', type: 'jpeg', quality: 82, timeout: 30000 });
  fs.renameSync(out + '.tmp.jpg', out);
} catch (e) { console.error(String(e)); fs.writeFileSync(out, ''); }
await b.close();
