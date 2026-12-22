# Dashboard — agents panel (port 19998, https front 8498)

Unit `agents-dashboard.service` (stdlib `http.server`, no framework, no bundler). Restart after
server changes: `systemctl --user restart agents-dashboard`, then read back that 19998 answers.

## Layout

```
server.py            unit entry + facade: `import server` / `server.X = v` reach the dash/ modules (tests use it)
dash/env.py          machine constants, run() for CLIs
dash/http.py         Handler: route lookup, one-write send() (TCP_NODELAY, gzip ≥ 1 KB, ETag/304), pages, /static
dash/routes.py       @route(method, path, prefix=False) registry
dash/cache.py        cached() TTL memo; swr() stale-while-revalidate, blocks refreshed in parallel
dash/services/       system, sites, files, drops, home, thumbs, voice, state, agents, projects, runners, todo, reports, org, office, chat, memory, secrets, building — each registers its own routes
index.html           classic shell, served at /classic; loads static/js/app.js (module)
static/eye.css       the one design system: tokens, chrome, @component blocks, responsive
static/css/          machine.css, files.css, org.css, chat.css, office.css (Agents › Office), familiars.css
static/js/core/      fmt, api, router, poll
static/js/app.js     boot + lazy import() of the active screen
static/js/screens/   sites, services, files, docs, machine, style, todo — each exports render(grid, data)
static/js/ui/        lightbox, head, copy, spark, confirm, toast
static/next/         the front end served at / (/next redirects): index.html, next.css, voice.css, js/{app,screens,store,stage,shapes,avatar,verdict,summary}.js, js/screens/ (record.js, pron.js = Voice section; org.js = Agents › Office (`#org`, composition root of `js/office/`), chat.js = Agents › Chat), js/voice/{common,recorder}.js, js/gl/ (eye.js picks eyes/swarm.js), vendor/three.sub.js
static/new/          the new Home at /new (T2870): index.html, new.css, js/{home,stage}.js; shell.css + js/nav.js = type, colours, haze and tab bar shared with Health and Finance; art/ (sphere layers baked by ~/agent-work/T2870/{orb,bake}.py); data and answers in dash/services/home.py. /new/<name> serves <name>.html with no route of its own. The Machine pages (T2881): {vitals,terminal,memory,style,vault}.html on machine.css + js/kit.js; the shell in terminal.html is terminal/web/new.html on :8476, and the vault's add and replace pages in this look are lib/vault/look.py (its own copy, live after vault/install). The money page serves its own copy: after changing shell.css, nav.js or the fonts run `finance-month shell`
                     Sites and Drop (T2880): sites.html, drop.html + js/{sites,drop,viewer}.js; dash/services/drops.py names each drop (page title or brief title), its work (the brief's `memory load`) and its picture. `echo T123 >> ~/drop/.away` puts a refused drop aside; a drop with an index.html is photographed by tools/cover.mjs into state/covers
                     Chat (T2882): chat.html, chat.css, js/{chat,chat-text,chat-write,face}.js; need.js = what an agent waits for and its buttons, shared with Home; /new/chat/<seat>, /room/<channel>, /dm-<a>--<b>, /all, ?q= search, ?m= one message
                        Office (T2893): office.html, office.css, js/office.js; /new/office and /new/office/<team>; data dash/services/building.py (GET /api/building, states from home.compose()), pictures baked by tools/office/ into state/office (guide `dashboard-office`)
                        Office live (T2893): office-3d.html at /new/office-3d and /new/office-3d/<team>, same js/office.js and data; office3d/ = house.js (the building from the team list), stage.js (WebGL2 renderer, no library), live.js (states, clock), things.bin (rooms' objects, exported by tools/office/things.py), cast/ (the bodies, T2909)
src/                 node CLIs floor.js (Kokoro error floor), tts-gen.js (drill wavs); lattice.js (WebGL backdrop source)
tools/shots.mjs      `node tools/shots.mjs <out> [screens|all] [base]`: every registry screen (or the list) at 400/768/1366/1920/2560, headless, muted, POSTs blocked → `<s>-<w>.png` + `metrics.json` (sw, small, tiny, errs); exit 1 on sideways scroll
static/next/js/office/  the 3D office (guide `dashboard-office`): model, layout, fields, time, theme, kit (node-pure); build/ (batch, props, room, sign, hall, index: chunks, no three.js); gl/ (stage, chunks, creatures, fx, halos, index: the only three.js importers); overlay/ (list, card, talk, full)
tools/perf.py        endpoint timings (5× keep-alive + 5× fresh, raw/gzip bytes); --cold times each /api/status block computed without the cache
tests/               pytest + node test_pronunciation_page.js (registerHooks maps /static/ to the tree), test_next.js
```

## Rules

- New endpoints: `@route` in the owning `dash/services/*.py`. Never an if-chain in http.py.
- No inline `<style>` or `<script>` in any page. CSS in eye.css or `static/css/`, JS as ES modules in `static/js/`.
- Colours, fonts, radii: eye.css tokens only (`var(--…)`), no hex literals in page CSS.
- Slow reads go behind `cached()` / `swr()`; no idle timers (idle cost stays ~0 CPU).
- Tests use fixtures only: temp corpus. Never record into or delete from `~/agents/asr-corpus`.
- Private endpoints are tailnet only via `sites.trusted(ip, X-Forwarded-For)`. The only password served is the admin login of
  the local Moodle test sites (`/api/sites/login`, his own login only: `chat.is_owner`); vault values and tokens never enter `/api/status`, logs or state.
- Before done: the tests of the screen or endpoint you changed (`python3 -m pytest tests/test_<name>.py -q`,
  `node tests/test_<name>.js`), and a look at the screen at 1366 and 400 px.

