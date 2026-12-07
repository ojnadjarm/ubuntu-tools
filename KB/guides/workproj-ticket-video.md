# Work-project ticket antes/después video in Spanish from a shot list

Index: Spanish narrated antes/después video for a work-project ticket from a JSON shot list: front (e-mail login) and Moodle back steps, clicks, highlights at a {hl} cue, overlay, WS JSON side-by-side via docker exec (mws refuses the work project env); edge Álvaro paces the steps; mp4 + stills + guion.md in ~/drop/<ticket>/ + checked link (T1430); skill /workproj-ticket-video · triggers: work project, ticket video, antes, después, despues, repro video, replication video, fix video, vídeo, video del ticket, marina, campus front, jira, mirasges, mirasmant, side by side, ws json, narrated screen recording · verified 2026-10-29
Every work-project ticket ships a Spanish "antes" video (bug replicated) and a "después" video (fixed): skill
`/workproj-ticket-video` (shot list format, owner rules, pitfalls). Not for game or promo videos (`/motion-video`) or English
explainers (`/kokoro-narration`).

## Pitfalls
- Owner rule (2026-10-29): después goes straight to the change working, never re-explains the old error; its length scales
  with the change. Every report gives the direct https `.mp4` link.
- Shot lists name test users: keep them in `~/agent-work`, never in a tracked file.
- A dropped antes step's actions still run silently (`pre`), or the next step's `click` breaks.
- Playwright's video starts at page creation (3.8 s spinner): assemble trims to 0.4 s before the first line.
- Results cards say "último Simulacro" (local editions are past `secondcalldate`): seed Simulacro attempts and say so.
- A restore left the work project `config.php` mode 600: pages died while the WS still answered from opcache; the back login
  now fails fast with "Moodle login page broken".

Pointer: `skills/workproj-ticket-video/` (`SKILL.md`, `scripts/workproj-video`, `tests/selftest.test.sh`).
