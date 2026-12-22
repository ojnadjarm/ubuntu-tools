# Serve a site here like GitHub Pages (`sites publish`)
Words: local site, test site, single site, ailearning, pages, preview, 8472

Not for: a one-off file or throwaway build (`/drop-link`, `~/drop`, :8470).

- ailearning is the only test site (owner, T271): `sites publish ailearning` (= `.local/drop.sh`), never a `~/drop/tNNN/` build. Review mode is on
  by default; `?review=0` shows the Pages view.
- A new Pages project: one line in the `REPO` table of `~/agents/bin/sites` (Vite `base: '/<name>/'`); the dashboard Sites screen needs one
  tuple in `PAGES[8072]` in `~/agents/dashboard/dash/services/sites.py`.
- `--no-build` snapshots whatever `dist/` holds: a plain `npm run build` has no review switch, so rebuild through `sites`.
- `base-check` refuses a bare `?review=1` link: use the page's own path.
- Tailnet only since T1559: `curl http://<lan-ip>:8072` and `curl https://127.0.0.1:8472` are refused; the tailnet URLs work.

Code: `~/agents/bin/sites`
