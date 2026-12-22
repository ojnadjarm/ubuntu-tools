# Put a Godot game on GitHub Pages
Words: web export, wasm, pck, playable in browser

Not for desktop exports (`/gamedev`) or hosts that can set COOP/COEP (the threads export is faster there).
Script and preset: `~/agent-work/archive/T1031-web-export/` (copy back into `<project>/tools/web/`; runs on a temp copy).

- No COOP/COEP on Pages: `variant/thread_support=false` (the `web_nothreads_*` templates).
- The game reads PNGs with `Image.load_from_file`; an import ships only .ctex (4,822 PNGs imported, then load failed).
  Fix: `importer="keep"` for every art PNG on a temp copy, plus `include_filter="assets/*.png, assets/*.json, *.json"`.
- `FontFile.load_dynamic_font(res://…ttf)` reads the raw .ttf, which an export never ships: text rendered as boxes.
  Use `f.data = (load(path) as FontFile).data`.
- GitHub warns at 50 MiB.
- `ProjectSettings.globalize_path("res://x")` still works inside the pck. Lossless PNG recompression saved 0.4 of 52 MB: skip it.
- No LLM gateway on the web: sed `"args":[]` → `["--","--offline"]` in index.html.
- Playwright MCP's browser renders WebGL on the CPU (screenshots time out, load 11): test in standalone Chromium with
  `--use-angle=vulkan --enable-gpu --ignore-gpu-blocklist` (50-60 fps).
