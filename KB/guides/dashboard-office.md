# Dashboard Office: add a team, a member, a name; the building and its live 3D page
Words: office, staff, team, staff.json, member, rank, display name, unassigned, new hire, org page, api/office, 3d office, building, office bake

Not for chat rules (guide `agent-chat`).

## Who is in it
- Teams, members, names, ranks and floors are data in `~/agents/staff.json`, read again without a restart. A seat or a machine floor goes in
  `org.local.json` beside the harness config: tracked `org.json` keeps only `owner` and `orchestrator`, this repo is public. An agent
  nobody named lands in "Unassigned".
- Team: `{"id","name","members":[{"id","name","rank"}]}`; `unit` only for a member without a folder `~/agents/<id>`; `hidden: ["<id>"]`.
- Floor, bottom first: `{"id","name","teams":[…]}`, with `head`, `rest` (`["po"]` or `["team"]`: where newcomers go) and `deck` if needed. The line
  with `orchestrator` is the CEO's floor and the first view.
- Away: `"status": {"id": "paused|vacation", "since", "note"}`; ids in `lib/section_status.py`.
- Check: `python3 -c 'import sys; sys.path.insert(0, "lib"); import staff; staff.load()'` names what is wrong.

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

## The old page (`/next`, Agents › Office)
- He rejected name tags over the scene, room names on the floor and boards beside it: everything about a person is on the card a click opens.
- A new floor shape is one entry in `build/index.js` `shellOf` plus a plan in `layout.js`.
- A test that waits for updates must serve working agents: with nobody at work the page reads only every 30 s.
- three.js `ColorManagement` is shared with the eye: never set `enabled`. In the rack rows use `>>>`: a signed shift gives NaN colours.
- In the model is not on screen: `test_office_workers_drawn.js` counts the pixels a worker really shows.

Tests: the one that names what you touched, in `dashboard/tests/` (`test_building.py`, `test_staff.py`, `test_office_*`).
Code: `lib/staff.py`, `dashboard/dash/services/{building,office}.py`, `dashboard/static/new/` (`office*.html`, `js/office.js`, `office3d/`),
`dashboard/tools/office/`; the old page in `dashboard/static/next/js/office/`.
