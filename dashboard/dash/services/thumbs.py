"""/thumb/<path>?w=&whole=: WebP thumbnails of ~/drop images, cropped to the grid's 16:10 cell or whole=1 in full width, disk-cached by mtime."""
import hashlib, os, threading, time, urllib.parse
from PIL import Image, ImageOps
from dash.env import HERE
from dash.routes import route
from dash.services import files

CACHE = os.path.join(HERE, "state", "thumbs")
EXTS = (".png", ".jpg", ".jpeg", ".gif", ".webp")
WIDTHS = (160, 320, 640, 1280)
MAX_AGE = 30 * 86400


def thumb(full, w, whole=False):
    """(webp bytes, ETag) of full scaled and centre-cropped to w x 10/16 w, or whole: full width, at most 2 w high from the top; generated once per (file, mtime, size, w)."""
    st = os.stat(full)
    etag = '"t%d%s-%x-%x"' % (w, "w" * whole, st.st_mtime_ns, st.st_size)
    out = os.path.join(CACHE, hashlib.sha1((full + etag).encode()).hexdigest() + ".webp")
    try:
        with open(out, "rb") as f:
            return f.read(), etag
    except FileNotFoundError:
        pass
    h = w * 10 // 16
    with Image.open(full) as im:
        im.draft("RGB", (w * 2, h * 2))
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info else "RGB")
        W, H = im.size
        if whole:
            w = min(w, W)
            h = max(1, min(2 * w, round(H * w / W)))
        s = min(W / w, H / h)
        cw, ch = w * s, h * s
        top = 0 if whole else (H - ch) / 2
        box = ((W - cw) / 2, top, (W + cw) / 2, top + ch)
        im = im.resize((w, h), Image.LANCZOS, box=box, reducing_gap=2.0)
        os.makedirs(CACHE, exist_ok=True)
        tmp = out + ".%d.%d.tmp" % (os.getpid(), threading.get_ident())
        im.save(tmp, "WEBP", quality=80, method=4)
    os.replace(tmp, out)
    prune()
    with open(out, "rb") as f:
        return f.read(), etag


def prune():
    """Delete cached thumbs not rewritten for MAX_AGE seconds."""
    cut = time.time() - MAX_AGE
    for e in os.scandir(CACHE):
        try:
            if e.name.endswith(".webp") and e.stat().st_mtime < cut:
                os.unlink(e.path)
        except FileNotFoundError:
            pass


@route("GET", "/thumb/", prefix=True)
def thumb_route(h, path):
    hit = files.fs_path(path[7:])
    if not hit or not hit[1] or not os.path.isfile(hit[0]) or os.path.splitext(hit[0])[1].lower() not in EXTS:
        return h.send(404, b"not found\n", "text/plain")
    q = urllib.parse.parse_qs(h.path.partition("?")[2])
    raw = q.get("w", ["320"])[0]
    w = min(WIDTHS, key=lambda x: abs(x - int(raw))) if raw.isdecimal() else 320
    try:
        body, etag = thumb(hit[0], w, "whole" in q)
    except (OSError, Image.DecompressionBombError, ValueError):
        return h.send(404, b"not found\n", "text/plain")
    h.send(200, body, "image/webp", etag)
