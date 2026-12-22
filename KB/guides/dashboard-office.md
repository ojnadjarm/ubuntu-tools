# Dashboard office: add a team, a member, a name; the 3D Org page (`staff.json`, `/api/office`)

Index: the 3D office on Agents › Office (#org): add a team, member, name or rank as one line in staff.json, a seat or machine floor in org.local.json (never tracked org.json), new hires land in Unassigned by themselves; GET /api/office shape; avatar-only (owner rejected tags, floor names, side boards); GPU=1 tools/shots.mjs (T1601) · triggers: office, staff, team, staff.json, member, rank, display name, unassigned, new hire, org page, roster, court, api/office, 3d office, room sign, office camera, office cpu, new office, building, office bake · verified 2026-12-22

Ticket: T1601, T1658, T1666, T1687, T1755-T1759, T1767, T2893 · Last verified: 2026-11-18 (T1767 tests, shots `~/drop/T1767/`)

## When to use
Not for chat rules or seats' wakes (guide `agent-chat`) or the dashboard eye (guide `dashboard-threejs-glyph-eye`).

## The path we took
- Owner's pick: mockup A2 (`~/drop/T1596/A2/`), ported, not redesigned. Plan and decisions:
  `~/agent-work/research/2026-11-10/T1601/{PLAN,PARITY,DECISIONS}.md`.
- Content is data, no restart: teams, members, names, ranks, floors in `~/agents/staff.json` (read on every `/api/office`
  build, 3 s cache); seats and machine floors in `org.local.json` beside the harness config (T2526,
  guide `product-owner-agents` §Seats); tracked `org.json` keeps only `owner` and `orchestrator`.
  A rostered agent not named in `staff.json` lands in "Unassigned".
- Avatar-only (owner, T1601-17): every Org, Court and Roster field lives on a card a click opens. Owner rejected (2026-11-10)
  name tags over the scene, room names on the floor and boards beside the scene: do not bring them back.
- Floors (T1755-T1759): `staff.json` `floors`, bottom floor first; the line holding `orchestrator` is the CEO's floor and the
  default view. A newcomer seat with no line goes to its nearest listed parent's floor, else the `"rest": ["po"]` floor;
  an unlisted staff team to the `"rest": ["team"]` floor. Without a CEO line the old `main` floor returns (T1755/T1756 fixtures).
- CEO floor = the Switchboard (T1758, T1767): its own shell when the line holds only the CEO and the desk pool. A new floor
  shell is one `{hall, rooms, at}` entry in `build/index.js` `shellOf` plus a plan in `layout.js`.

## The new Office (/new/office, T2893)
- Pictures, not 3D: Blender draws the building asleep (`base`) and every room at work, asking, away and with up to two helpers;
  the page lays only the rooms that are not at rest over it. No WebGL, no loop: it asks `/api/building` every 10 s while visible.
- Nothing to do for a new project or member: `building.py` compares the team with `state/office/index.json` and starts the bake
  itself (`systemd-run --user`, one Blender at a time, CPU); a Discord project redraws the whole building and the Discord floor.
  Until then the page names the newcomer without a room. A bake that failed is tried again after 6 h.
- States are Home's (`home.compose()`): cyan drawer = needs him, lit = at work or on call, dark = rests, shutter = `status` away.
- What stands in a project's room: `PROJECT` and `OTHERS` by seat id in `tools/office/projects.py`; an unknown one gets one of `SPARE` (`house.py`) by its name.
- By hand: `python3 dashboard/tools/office/bake.py dashboard/state/office/plan.json dashboard/state/office [view]`; `KEEP=<dir>` keeps the
  renders, `HOUSE="s=6 k=.5"` draws a rough one. The packaged Blender has no denoiser, so the bake runs bpy 5.0.1 through `uv`.

## The live Office (/new/office-3d, T2893)
- Same page code and data as /new/office. `house.js` builds the whole building in the browser from `views` in `/api/building`, so a new
  project has its room and a body at the next read (10 s), without Blender. No WebGL2, or reduced motion set: the baked pictures serve.
- Cost: only rooms where something moves are repainted, at most 30 a second (24 on a phone); all at rest, tab hidden or building
  scrolled away: no frames. `document.querySelector("canvas.live").live.seen` counts frames, ms and pixels.
- Light: visibility is worked out once per building, per corner, on the card (`Stage.steps`); lamps and colours are in the shaders of `stage.js`,
  a creature's own lamp in `Live.draw`. A lit room has its lamp in front on the left (`LAMP`): the building's key light never reaches the creature.
- Helpers = `workers` of a person: heads beside the boss (at most eight drawn) and the number over the room, which is always the true count.
- After a change in `parts.py` or `projects.py` export the objects again: `node tools/office/cast.mjs <spec> <cast>`, then
  `uv run --no-project --python 3.11 --with bpy==5.0.1 python tools/office/things.py -- cast=<cast> out=static/new/office3d state=state/office`. Who has which object
  is `state/office/rooms.json`, served at `/api/building/rooms`: this repo is public, so names and seats stay out of it.

## Exact commands
```bash
cd ~/agents
# staff.json: team {"id","name","members":[{"id","name","rank"}]}; "unit" only for a member with no ~/agents/<id>; "hidden": ["<id>"]
# floor line {"id","name","teams":[<head seat>|<staff team>], "head"?, "rest"?: ["po"]|["team"], "deck"?: false}
# section status on a seat or staff team: "status": {"id": "paused|vacation", "since", "note"?}; ids in lib/section_status.py
python3 -c 'import sys; sys.path.insert(0, "lib"); import staff; d = staff.load(); print(len(d["teams"]), "teams ok")'   # ValueError names the problem
curl -s http://127.0.0.1:19998/api/office | python3 -c 'import sys,json; d=json.load(sys.stdin); print([(t["id"], len(t["members"])) for t in d["staff"]], d.get("error"))'
cd dashboard
python3 -m pytest tests/test_staff.py tests/test_office_api.py tests/test_office_floors.py -q
for t in model build fields gl screen signs gap touch keys avatar_only patch workers_drawn; do node tests/test_office_$t.js || break; done
node --test tests/test_office_floor*.js
bash ~/agents/bin/tests/dashboard-office-chat.test.sh; bash ~/agents/bin/tests/dashboard-office-drag.test.sh   # sandboxed
GPU=1 node tools/shots.mjs ~/drop/T<n>/after org        # 3D shots at 5 widths (without GPU=1: the still picture)
```

## Pitfalls (measured)
- A drag on the talk panel's header closed it (T1666): without pointer capture the click lands on the dialog outside its
  box and reads as "outside click". `ui/drag.js` captures the pointer and eats the click that ends a move.
- Element fullscreen on `.office .stage` drew the canvas over the card popover (the Message click timed out); fullscreen on
  `documentElement` plus fill CSS keeps cards on top. iPhone Safari has no element fullscreen: it only fills the window (T1658).
- The office reads `/api/office` fast only while `/api/agents` shows someone working; with the empty fixture it reads every
  30 s, so a "keeps updating" test must serve working agents (T1658, T1767: 29.7 → 4.6 s).
- A po-work worker (`po-work-<p>-T<n>`) was placed on the seat and also listed as a pool sub-agent (T1627); `office.crews()`
  moves sessions started by `<seat folder>-T<n>` under the seat.
- In the model is not on screen (T1630): a worker behind a 1.3 m rack showed 16-18 % of its pixels. `test_office_workers_drawn.js`
  checks pixels (`__office.seen(id)` ≥ 50 %) at 1920/1366/400. Front desks first failed: the next row's board hid them (32-42 %).
- Rest CPU 4.8 % (gate < 2) came from the list's Familiar CSS loops (`familiars.css`), not WebGL; pausing them while the list
  is hidden: rest 0.95-1.15 %.
- One 294 ms first build froze input: split into 8 sliced tasks, longest 69 ms. Baking all 94 lamps into the hall cost
  44-74 ms, over the 30 ms budget: the hall carries its own lamps only.
- The camera aimed at the hall's box centre landed 51-116 px off centre by perspective; `gl/stage.js` `centre()` balances margins.
- Three.js r186 `ColorManagement` is shared with the eye: never set `enabled`. A signed `>>` in rack rows gave NaN colours: use `>>>`.
- The ResizeObserver's first call re-fitted the camera after the first frame (1 run in 3): measure the canvas at construction.
- At 400 px board capitals are 3.4-5.1 px: boards are tapped through a 44 px pick area, not read.
- Headless shots of Library › Terminal log a `frame-ancestors` error over http :19998; through the https :8498 front it is clean.
- Unread mark over a creature: left out (T1658); it needs a per-creature lamp in `model.js` + `gl/` (Room.key, diff).

## Links
- New Office: `dashboard/dash/services/building.py`, `dashboard/static/new/{office.html,office.css,js/office.js,office-3d.html,office3d/}`, `dashboard/tools/office/`, `dashboard/tests/test_building.py`
- Code: `~/agents/lib/staff.py`, `dashboard/dash/services/office.py`, `dashboard/static/next/js/office/`, `screens/org.js`
- Tests: `dashboard/tests/test_staff.py`, `test_office_*`, fixture `tests/fixtures/office.json`
