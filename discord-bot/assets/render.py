#!/usr/bin/env python3
"""Renders avatar.html in headless Chrome to avatar.png, plus round previews with --previews DIR."""
import argparse, http.server, pathlib, subprocess, tempfile, threading
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ALLOW = ("/dashboard/static/next/", "/discord-bot/assets/avatar.html")
done = threading.Event()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def do_GET(self):
        if not self.path.split("?")[0].startswith(ALLOW):
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        (HERE / "avatar.png").write_bytes(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(204)
        self.end_headers()
        done.set()

    def log_message(self, *a):
        pass


def round_preview(im, size, path):
    """Saves im at size px in a circle on Discord's dark grey."""
    big = size * 4
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
    small = im.resize((size, size), Image.LANCZOS)
    Image.composite(small, Image.new("RGB", (size, size), "#313338"), mask.resize((size, size), Image.LANCZOS)).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--previews")
    ap.add_argument("--query", default="")
    a = ap.parse_args()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/discord-bot/assets/avatar.html?{a.query}"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        chrome = subprocess.Popen(["google-chrome", "--headless=new", "--mute-audio", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                   "--ignore-gpu-blocklist", f"--user-data-dir={prof}", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = done.wait(90)
        chrome.terminate()
        chrome.wait()
    if not ok:
        raise SystemExit("render timed out")
    im = Image.open(HERE / "avatar.png").convert("RGB")
    im.save(HERE / "avatar.png", optimize=True)
    if a.previews:
        d = pathlib.Path(a.previews)
        d.mkdir(parents=True, exist_ok=True)
        for s in (1024, 128, 32):
            round_preview(im, s, d / f"avatar-round-{s}.png")
    print(HERE / "avatar.png", im.size)


main()
