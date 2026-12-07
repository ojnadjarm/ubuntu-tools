# Serve a Vite site locally like GitHub Pages (ailearning, portfolio) at a stable https link

Index: local GitHub Pages mirror of <github-user>.github.io: `sites publish|status|check`, caddy in bwrap on :8072 → https :8472, atomic snapshot swap (mv --exchange), 301 trailing slash, per-site 404, gzip/zstd, max-age=600, MIME for opus/m4a/avif/wasm/woff2; CLI `sites` (T85) · triggers: local site, github pages, pages mirror, serve site, ailearning, portfolio, preview, publish, snapshot, atomic swap, caddy, 404, 301, trailing slash, gzip, https link, 8472 · verified 2026-11-10
Not for: a one-off file or throwaway build (`/drop-link`, `~/drop`, :8470).

## Pitfalls
- ailearning is the only test site (owner, T271): `sites publish ailearning` (= `.local/drop.sh`), never a `~/drop/tNNN/` build. Review mode is on
  by default; `?review=0` shows the Pages view.
- A new Pages project: one line in the `REPO` table of `~/agents/bin/sites` (Vite `base: '/<name>/'`); the dashboard Sites screen needs one
  tuple in `PAGES[8072]` in `~/agents/dashboard/dash/services/sites.py`.
- `--no-build` snapshots whatever `dist/` holds: a plain `npm run build` has no review switch, so rebuild through `sites`.
- `base-check` refuses a bare `?review=1` link: use the page's own path.
- Bind the `~/sites` directory into the sandbox, never replace `~/sites` itself: the bwrap bind keeps the old inode. Stage on the same
  filesystem, outside `~/sites`.
- caddy 2.6.2 has no `canonical_uris`: the explicit `redir @dir … 301` in the Caddyfile does it.
- Tailnet only since T1559: `curl http://<lan-ip>:8072` and `curl https://127.0.0.1:8472` are refused; the tailnet URLs work.
- The old port-8071 LAN ufw rule remains with nothing listening: dropping it is the owner's call.

Pointer: `~/agents/bin/sites`
