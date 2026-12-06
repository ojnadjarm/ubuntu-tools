#!/usr/bin/env python3
"""Owner-facing review files for built avatars: labelled x2 sheet, portraits + maps strip, all-anims x3 MP4."""
import os, sys, json, argparse, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'Silkscreen-Regular.ttf')
BG, BAND, GOLD, BLUE = (12, 16, 40, 255), (16, 22, 52), (242, 196, 90), (157, 181, 218)
FPS = {'idle': 6, 'walk': 12, 'talk': 8}
DIRS = ('down', 'left', 'right', 'up')


def font(sz):
    return ImageFont.truetype(FONT, sz)


def on_bg(im, col=(20, 26, 60, 255)):
    bg = Image.new('RGBA', im.size, col); bg.alpha_composite(im.convert('RGBA')); return bg


def sheet(src, name, lay, out):
    s = Image.open('%s/%s.png' % (src, name)); c = lay['cell']; k = 2; lw = 150
    rows = sorted(lay['anims'].items(), key=lambda kv: kv[1]['row']); cols = s.width // c
    im = Image.new('RGBA', (lw + cols * c * k, 40 + len(rows) * c * k), BG); d = ImageDraw.Draw(im)
    d.text((10, 8), '%s - %d frames, cell %dx%d, 4 directions' % (name, sum(v['frames'] for _, v in rows), c, c), font=font(16), fill=GOLD)
    for key, v in rows:
        y = 40 + v['row'] * c * k
        if v['row'] % 2: d.rectangle((0, y, im.width, y + c * k - 1), fill=BAND)
        d.text((10, y + c * k // 2 - 8), key.replace('_', ' '), font=font(16), fill=BLUE)
        row = s.crop((0, v['row'] * c, cols * c, v['row'] * c + c))
        im.alpha_composite(row.resize((row.width * k, row.height * k), Image.NEAREST), (lw, y))
    im.save(out, optimize=True)


def maps(src, name, lay, out):
    """Portrait strip (talk, blink, open, signature) over albedo / normal / emissive / glow of idle_down frame 0."""
    c, k = lay['cell'], 3; row = lay['anims']['idle_down']['row']
    im = Image.new('RGBA', (4 * c * k + 40, 2 * c * k + 110), BG); d = ImageDraw.Draw(im)
    d.text((20, 10), '%s - portraits, then albedo / normal / emissive / glow' % name, font=font(16), fill=GOLD)
    p = on_bg(Image.open('%s/%s_portrait.png' % (src, name)))
    im.alpha_composite(p.resize((p.width * k, p.height * k), Image.NEAREST), (20, 40))
    for i, suf in enumerate(('', '_n', '_e', '_g')):
        t = Image.open('%s/%s%s.png' % (src, name, suf)).convert('RGBA').crop((0, row * c, c, row * c + c))
        t = on_bg(t, (0, 0, 0, 255) if suf in ('_e', '_g') else (20, 26, 60, 255))
        im.alpha_composite(t.resize((c * k, c * k), Image.NEAREST), (20 + i * c * k, 70 + c * k))
    im.save(out, optimize=True)


def mp4(src, name, lay, out, k=3, loops=2):
    """Every anim in turn, 4 directions side by side, at its own fps on a 24 fps clock."""
    s = Image.open('%s/%s.png' % (src, name)); c = lay['cell']
    anims = list(dict.fromkeys(key.rsplit('_', 1)[0] for key in lay['anims']))
    tmp = tempfile.mkdtemp(prefix='avatar-mp4-'); t = 0
    for an in anims:
        n = lay['anims'][an + '_down']['frames']; fps = FPS.get(an, 8)
        for tt in range(max(48, loops * n * 24 // fps)):
            im = Image.new('RGBA', (4 * c * k, c * k + 50), BG); d = ImageDraw.Draw(im)
            d.text((10, 14), '%s - %s %d fps' % (name, an, fps), font=font(20), fill=GOLD)
            fr = (tt * fps // 24) % n
            for ci, dn in enumerate(DIRS):
                r = lay['anims']['%s_%s' % (an, dn)]['row']
                spr = s.crop((fr * c, r * c, fr * c + c, r * c + c)).resize((c * k, c * k), Image.NEAREST)
                im.alpha_composite(spr, (ci * c * k, 50))
            im.convert('RGB').save('%s/f%05d.png' % (tmp, t)); t += 1
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', tmp + '/f%05d.png', '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p', '-crf', '16', '-tune', 'animation', out], check=True)
    subprocess.run(['rm', '-rf', tmp])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--src', required=True, help='build.py --out dir'); ap.add_argument('--out', required=True)
    ap.add_argument('--no-mp4', action='store_true'); ap.add_argument('names', nargs='+')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    lays = json.load(open(a.src + '/layout.json'))
    for n in a.names:
        sheet(a.src, n, lays[n], '%s/sheet-%s.png' % (a.out, n))
        maps(a.src, n, lays[n], '%s/maps-%s.png' % (a.out, n))
        if not a.no_mp4:
            mp4(a.src, n, lays[n], '%s/%s-anims.mp4' % (a.out, n))
    print('sheets ok', a.out)
