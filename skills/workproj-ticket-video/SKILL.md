---
name: workproj-ticket-video
description: Narrated before/after screen video of a client's ticket from a shot list, in Spanish. Use for antes video, después video, repro video, ticket video.
---

# workproj-ticket-video: a shot list becomes a narrated mp4 in ~/drop/<ticket>/

Made for a client site that is gone; the tool films any site. `go` takes a full URL, or a path on `site` front or back:
`WORKPROJ_FRONT_URL`, `WORKPROJ_MOODLE_URL` and the logins come from the environment or config.env (`--help` lists them).

```bash
V=~/.claude/skills/workproj-ticket-video/scripts/workproj-video
$V --check shots.json                                   # schema only, no browser
$V shots.json                                           # -> ~/drop/<ticket>/<ticket>-<phase>.mp4 + stills + guion-<phase>.md, links
~/.claude/skills/workproj-ticket-video/tests/selftest.test.sh   # offline selftest (no browser, no network)
```

Shot list (keep it in `~/agent-work/research/<date>/<T>/`: it names test users, so never in a tracked file):
```json
{ "ticket": "jira29", "phase": "antes", "front_user": "<student-email>", "back_user": "admin",
  "steps": [
    { "go": "/results/summary", "wait": "text:Netas (último",
      "say": "En Resumen, la tarjeta de {hl}netas muestra menos cinco coma treinta y tres.",
      "highlight": ["Netas (último*"], "still": "resumen" },
    { "click": "link:Objetivos", "wait": "text:Netas (último", "say": "…", "highlight": ["Tu baremo"] },
    { "site": "back", "go": "/admin/settings.php?section=x", "wait": "css:#id_s_x", "say": "…" },
    { "ws": [ { "label": "Resumen", "fn": "local_results_get_results_summary", "user": "<student-email>", "args": {},
                "pick": ["current_netas", "current_order_number"] },
              { "label": "Objetivos", "fn": "local_results_get_objectives_view", "user": "<student-email>",
                "pick": ["current_netas"] } ], "say": "Los dos servicios devuelven valores distintos." },
    { "say": "{hl}Resumen y Objetivos no coinciden.", "overlay": { "title": "Netas", "cols": [
        { "label": "Resumen", "value": "-5,33", "note": "netas", "color": "#e11d48" },
        { "label": "Objetivos", "value": "-4,74", "note": "netas equivalentes" } ] } } ] }
```
- Per step, in order: `go` (path on `site` front|back, or a full URL) / `ws` view → `click` → `fill` [{sel, value}] → `wait`
  (selector or ms) → `settle` ms (default 1200) → the narration line starts → `highlight`/`overlay` at the `{hl}` word (or at once)
  → `still` screenshot near the end → the step lasts the clip + `hold` s (default 0.6).
- Selectors: `link:`, `button:`, `tab:` (exact accessible name), `text:`, `css:`. Highlight labels: exact text, `Prefix*`, or `css:`.
- `ws` runs the function as `user` in the Moodle container at that point of the step order and shows only the `pick` fields
  (dotted paths). Write `say` in natural Spain Spanish, numbers in words ("menos cinco coma treinta y tres").
- Every report gives the direct https `.mp4` link (the `mp4:` line the CLI prints), not only the folder.

## Después

Después shows only the change working, never the old error again: it sits on the same ticket. A small fix gets a very short video that shows
the one screen that is now right; a big one takes what it needs. Without `steps` it reads `guion-antes.md` and reuses those shots:
```json
{ "ticket": "jira29", "phase": "despues", "recall": "Antes, el Resumen mostraba las netas sin convertir.",
  "say": ["Ahora la tarjeta del Resumen {hl}muestra menos cuatro coma setenta y cuatro.", null, "Igual que en {hl}Objetivos.", null],
  "overrides": { "2": { "highlight": ["Netas (último*"] } } }
```
- `say`: one line per antes step; `null` drops that step (its go/click/fill/wait still run, silently, before the next one). Antes overlays are dropped because they show the bug; add new ones in `overrides` (by antes index).
- A big fix may give después its own `steps` instead.

## Before you film

- Put the data there first: this films, it does not create attempts or fix code.
- He is the narrator and a client watches: first person singular ("mi recomendación", never "nuestra"), no days or hours of effort, no word
  about the local environment.
- Our Moodle sites have only `en`: the back office shows English strings. Film the front where you can.
- Vimeo does not play headless: use a YouTube URL.
