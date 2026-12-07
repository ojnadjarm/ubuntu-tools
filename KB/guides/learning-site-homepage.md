# ailearning homepage: shared content JSON, promise copy, path map data, mockup lessons

Index: ailearning homepage (+ T96 smooth sheet changes: hold until drawn, press guard, blank/white frame capture, page transition, blink, first click): shared content JSON (43 path units, promise, CTAs, 12 phantom silhouettes), schema + validator with hygiene deny-list, mockup lessons (T78), repo port as a Vite plugin + phone folds + home budget (T82), unit pages as sheets of the set + cross-document view-transition book page turn + page-turn sound (T83) · triggers: view transition, page turn, page flip, book, turn sound, autoplay, compositor, clip-path, sheet change, page transition, pagereveal, sheet frame, vite plugin, fold, exploded assembly, homepage, landing page, ailearning, learning site, path map, promise, cta, content json, schema, validator, hygiene, silhouette, phantom, mockup, units, rings · verified 2026-10-20
Not for: unit pages (`unit.json`), the plate art (guide `cutaway-style`).

## Pitfalls
- Read copy and the 43 path units from `content/homepage.json` (checked by `tools/content-check.mjs`); never retype them, never edit the drifted T78 copy.
- Credits go to Claude, never the owner's name or handle (`site.credits.drawn`, owner rule).
- The validator returns schema errors alone when there are any: fix those before reading semantic output. To test "unused silhouette",
  re-point its only user (`gears`, U06): a 13th silhouette trips `maxProperties: 12` first.
- Hygiene bans `T\d{2,}` and the word "drop" (not `drop-shadow`) in copy and names (write "falls", name helpers `clear`), and its `/home/`
  leak pattern hits any `home` folder (name it `homepage`).
- SVG `<use>`: only inherited properties and custom properties cross in; drive per-instance looks with CSS variables.
- Preload all 5 kit fonts (2 of 5 gave CLS 0.106). The drop server does not gzip: count raw bytes.
- Stills: Playwright `fullPage` drops finished CSS draw-on callouts and IntersectionObserver effects; set the viewport to the page height.
  An observer with a 0.35 threshold on a phone-long list never fires: observe each entry.
- Per-row grids cannot share a `max-content` track: a hidden zero-height `::before{content:var(--pw)}` ghost of the widest numeral in every cell aligns them.
- Hint text on a centre line reads as struck through: put it outside the casing with a leader.
- `auto-fit` grids leave dead cells at some widths (2+1 at 768): flex-wrap rows or fixed breakpoints.
- Label floor in one CSS var: a ResizeObserver sets `--lbl = max(30, 12.5 × viewBoxW / px)`, SVG text uses `calc(var(--lbl) * 1px)`.
- Prove an idle page draws nothing by counting `DrawFrame` in a 3 s trace, after a selftest of the counter on a running animation.
- View transitions: Vite's CSS minifier rewrote `animation:` shorthand on `::view-transition-*` to `none` (use longhands); clip-path animations
  run on the main thread (2-4 dropped frames while U01 boots), transforms do not.
- An on-demand WebGL canvas without `preserveDrawingBuffer: true` is captured white in the old snapshot (21 white frames).
- `blocking="render"` on a module script ends at evaluation start, not at its top-level await.
- During a transition hit testing goes to `<html>`: clicks on visible buttons did nothing and people click twice.
- Page-turn sound at `pagereveal`: Chromium plays it (sticky activation carries over), Playwright WebKit rejects silently; playing on the old page fails (it unloads).
  WebKit here needed `sudo apt-get install libevent-2.1-7t64 libmanette-0.2-0` then `npx playwright-core install webkit`.
- A unit sheet cannot `zoom` at ≥ 2200 px like the homepage (WebGL canvas + pointer maths): scale inset and padding, zoom only `.top` and `.zones`.
- Speculation Rules prerender cannot be verified under Playwright/CDP: left out.
- Keyframes carry their own easing: `getComputedTiming().progress` is linear, solve the bezier for the fold position.
- Measuring: re-send `Emulation.setCPUThrottlingRate` on every navigation; never `pkill -f` a pattern in your own command line.

Pointer: `~/projects/personal/ailearning/src/site/`
