# ailearning repo: set up, build, check and preview the public learning site (Vite multi-page on GitHub Pages)

Index: ailearning public repo: vendored kits (sync-kit + sha256 VERSION), base-routed URLs + base-check, two-tier hygiene with external deny-list, pages-sim, e2e at 5 widths, npm run drop preview, owner push steps (T79), content-check, link-check, homepage credit spans (T82), parallel e2e runner + test:changed (T100) · triggers: test:changed, targeted tests, changed files, link-check, content-check, ailearning, learning site, repo, github pages, pages, base path, base url, deploy, vite, multi-page, hygiene, public repo, leak, deny-list, pages-sim, 404, sync-kit, vendored kit, drop preview, push steps, cue-check, narrate.sh, git-less build · verified 2026-10-20
Not for: the plate look (guide `cutaway-style`), the engine (guide `explainer-engine`), homepage copy (guide `learning-site-homepage`).

## Pitfalls
- Kits are vendored, never aliased to `~/agents`: fix a kit upstream in `~/agents/kits/*`, then `npm run kit:sync` (kit files are hashed, never edited here).
- `npm run build` fails in a copy without `.git` (hygiene then scans every file, ignored `CLAUDE.local.md` included):
  build such a copy with `node tools/content-check.mjs && npx vite build && npm run postbuild`.
- Paths: CSS may use root-absolute public paths (Vite rewrites `url(/fonts/…)`), scripts may not: use `import.meta.env.BASE_URL`, and `%BASE_URL%` in HTML.
- Hygiene fixtures and patterns must not match themselves: split strings (`'.ts' + '.net'`), write `ateli[e]r`.
- The global git identity is the owner's real name: never set it for him; pushes use a repo-local handle and noreply email.
- Credits (owner's choice): "Drawn by Claude · Directed by Oscar Nadjar". The deny-list blocks his name except `allow <path-glob> <regex>` spans:
  a new credit spot or a new unit's title block needs its own `allow` line (a lazy plate chunk: `allow dist/assets/main-*.js`).
- Never name an html class like a component: `.narrow{display:none}` hid `html.narrow` (blank page).
- Read counts (chapters, parts) from `unit.json`; a test that hardcodes them breaks when the lesson grows.
- Committable files are ~41 MB, 37 MB of it audio; no LFS here.

Pointer: `~/projects/personal/ailearning/CLAUDE.md`
