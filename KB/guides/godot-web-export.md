# Godot 4 web export for GitHub Pages (single-threaded, raw PNG art, offline mode)

Index: Godot 4 game in a static page (GitHub Pages): single-threaded export, raw-PNG keep-imports on a temp copy, offline args, pck < 50 MB; script archived in ~/agent-work/archive/T1031-web-export (T1031, owner chose video + stills) · triggers: godot web, web export, html5, wasm, pck, github pages game, playable in browser, nothreads, SharedArrayBuffer, COOP, COEP, gallery · verified 2026-10-20

Not for desktop exports (`/gamedev`) or hosts that can set COOP/COEP (the threads export is faster there).
Script and preset: `~/agent-work/archive/T1031-web-export/` (copy back into `<project>/tools/web/`; runs on a temp copy).

## Pitfalls (measured)
- No COOP/COEP on Pages: `variant/thread_support=false` (the `web_nothreads_*` templates).
- The game reads PNGs with `Image.load_from_file`; an import ships only .ctex (4,822 PNGs imported, then load failed).
  Fix: `importer="keep"` for every art PNG on a temp copy, plus `include_filter="assets/*.png, assets/*.json, *.json"`.
- `FontFile.load_dynamic_font(res://…ttf)` reads the raw .ttf, which an export never ships: text rendered as boxes.
  Use `f.data = (load(path) as FontFile).data`.
- Keep `index.pck` under 50 MB (GitHub warns at 50 MiB): exclude unused worlds, tools, tests (Magic Forest: 49.7 MB).
- `ProjectSettings.globalize_path("res://x")` still works inside the pck. Lossless PNG recompression saved 0.4 of 52 MB: skip it.
- No LLM gateway on the web: sed `"args":[]` → `["--","--offline"]` in index.html.
- Playwright MCP's browser renders WebGL on the CPU (screenshots time out, load 11): test in standalone Chromium with
  `--use-angle=vulkan --enable-gpu --ignore-gpu-blocklist` (50-60 fps).
