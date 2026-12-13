"""Matrix leaderboard video of the weekly plan usage (T2535): matrix_render.py "<usage text>" out.mp4 | --still t%.1f.png <t>…"""
import datetime as dt
import multiprocessing as mp
import os
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1350, 30, 13.0
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-%s.ttf'
CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
GREEN, HOT, DIM, MID = (40, 255, 120), (232, 255, 240), (16, 130, 60), (26, 190, 90)
T_TITLE, T_COUNT, T_COUNT_END, T_SEG, T_RANK = 1.5, 1.9, 3.6, 3.0, 4.0
MX = 56
PROCS = 4  # the machine is shared


def num(s):
    return float(s.strip('%').replace(',', '.'))


def parse(text):
    """The numbers of the usage post; each change ('+2') is None when the post has none."""
    m = re.match(r'Plan semanal: (\S+) usado \((?:(\S+) desde el último post; )?reinicia (.+?)\)\. Proyectos Discord: (\S+) del plan'
                 r'(?: \((\S+)\))?, (\S+) de lo usado; fuera de Discord: (\S+)(?: \((\S+)\))?\. Por proyecto: (.*)\.$', text.strip())
    week, dweek, resets, disc, ddisc, share, out, dout, rest = m.groups()
    rows = [re.match(r'(.+) (\S+%)(?: \((\S+)\))?$', p).groups() for p in rest.split(', ')]
    return {'week': week, 'dweek': dweek, 'resets': resets.upper(), 'disc': disc, 'ddisc': ddisc, 'share': share,
            'out': out, 'dout': dout, 'rows': rows}


def font(size, weight='Bold'):
    return ImageFont.truetype(MONO % weight, size)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


# ---------- rain ----------
GLYPHS = 'ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ0123456789Z:.=*+-<>¦'


class Rain:
    """One analytic layer of falling glyph columns: any frame from t alone."""

    def __init__(self, cw, ch, seed, speed, k=3):
        r = np.random.default_rng(seed)
        self.cw, self.ch = cw, ch
        self.cols, self.rows = W // cw + 1, H // ch + 1
        f = ImageFont.truetype(CJK, int(ch * 0.86))
        atlas = []
        for g in GLYPHS:
            im = Image.new('L', (cw, ch), 0)
            ImageDraw.Draw(im).text((cw / 2, ch / 2), g, 255, font=f, anchor='mm')
            atlas.append(np.asarray(im.transpose(Image.FLIP_LEFT_RIGHT), np.float32) / 255)
        self.atlas = np.stack(atlas)
        shape = (k, 1, self.cols)
        self.period = r.uniform(1.2, 2.6, shape) * self.rows
        self.v = r.uniform(9, 26, shape) * speed
        self.off = r.uniform(0, 1, shape) * self.period
        self.len = r.uniform(8, 30, shape)
        self.base = r.integers(0, len(GLYPHS), (self.rows, self.cols))
        self.rate = r.choice([0.0, 0.4, 1.5, 6.0], (self.rows, self.cols), p=[0.45, 0.3, 0.18, 0.07])
        self.phase = r.uniform(0, 1, (self.rows, self.cols))
        self.rr = np.arange(self.rows, dtype=np.float32)[None, :, None]

    def frame(self, t):
        """(trail luminance, head luminance) as H x W arrays."""
        d = ((self.off + self.v * t) % self.period - self.rr) % self.period
        bright = np.where(d < self.len, np.clip(1 - d / self.len, 0, 1) ** 1.7, 0).max(0).astype(np.float32)
        head = (d < 1.2).any(0).astype(np.float32)
        idx = (self.base + np.floor(t * self.rate + self.phase).astype(int)) % len(GLYPHS)
        g = self.atlas[idx]

        def up(a):
            return (g * a[:, :, None, None]).transpose(0, 2, 1, 3).reshape(self.rows * self.ch, self.cols * self.cw)[:H, :W]
        return up(bright), up(head)


# ---------- text ----------
SCR = '01<>/\\#$%&*+=-[]{}?!'


class Ui:
    """The decoded-in text and bars of one frame."""

    def __init__(self, t, frame):
        self.t = t
        self.im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.rng = np.random.default_rng(frame * 7919 + 13)

    def text(self, x, y, s, f, color, t0, stagger=0.028, scr=0.3, right=False):
        """Text whose characters scramble, then lock in one after another from t0."""
        adv = f.getlength('M')
        if right:
            x -= adv * len(s)
        for i, c in enumerate(s):
            tr = t0 + scr + i * stagger
            if self.t < tr - scr or c == ' ':
                continue
            if self.t < tr:
                self.d.text((x + i * adv, y), SCR[self.rng.integers(len(SCR))], HOT, font=f)
            else:
                self.d.text((x + i * adv, y), c, color, font=f)
        return adv * len(s)

    def bar(self, x, y, w, h, frac, t0, color, dur=0.9, track=True):
        """A block-segmented bar filling to frac from t0, with a white-hot leading edge."""
        if self.t < t0:
            return
        step, gap = 14, 4
        n = int(w // step)
        lit = frac * ease((self.t - t0) / dur) * n
        sweep = ((self.t - t0) * 0.45) % 1.6 * n if self.t > t0 + dur else -99
        for i in range(n):
            x0 = x + i * step
            if i < int(lit):
                c = HOT if (i >= int(lit) - 1 and self.t < t0 + dur + 0.25) or abs(i - sweep) < 1.5 else color
                self.d.rectangle((x0, y, x0 + step - gap, y + h), fill=c)
            elif track:
                self.d.rectangle((x0, y + h // 2 - 1, x0 + step - gap, y + h // 2 + 1), fill=(14, 90, 44, 255))


def row_times(n):
    """Reveal time per rank: last place first, first place last and late."""
    ts = [4.6 + (n - 1 - i) * 0.62 for i in range(n)]
    ts[0] += 0.25
    return ts


def draw_ui(data, t, frame):
    ui = Ui(t, frame)
    d = ui.d
    if t < T_TITLE:
        f = font(40)
        for i, (line, t0) in enumerate((('> ACCEDIENDO A LA MATRIX...', 0.1), ('> CUOTA_SEMANAL.DAT', 0.8))):
            n = int(max(0, t - t0) / 0.022)
            if t >= t0:
                d.text((MX + 30, 600 + i * 62), line[:n] + ('█' if int(t * 8) % 2 == 0 or n < len(line) else ''), HOT if i else GREEN, font=f)
        return ui.im
    # header
    ui.text(MX, 44, '> MATRIX://CUOTA_SEMANAL' + ('_' if int(t * 2) % 2 else ''), font(26), MID, T_TITLE)
    ui.text(W - MX, 44, data['stamp'], font(26), MID, T_TITLE + 0.1, right=True)
    d.line((MX, 92, MX + (W - 2 * MX) * ease((t - T_TITLE) / 0.6), 92), fill=DIM, width=2)
    ui.text(MX, 112, 'PLAN SEMANAL', font(84, 'ExtraBold'), HOT, T_TITLE, stagger=0.04)
    # hero
    week = num(data['week'])
    if t >= T_COUNT:
        k = ease((t - T_COUNT) / (T_COUNT_END - T_COUNT))
        shown = data['week'] if k >= 1 else f'{int(week * k)}%'
        pop = 1 + 0.06 * max(0, 1 - abs(t - T_COUNT_END) / 0.18)
        d.text((MX - 8, 205), shown, HOT if k >= 1 else GREEN, font=font(int(230 * pop), 'ExtraBold'))
    ui.text(560, 236, 'USADO', font(64, 'ExtraBold'), GREEN, T_COUNT + 0.2)
    if data['dweek']:
        ui.text(560, 312, f'{arrow(data["dweek"])} VS POST ANTERIOR', font(28, 'ExtraBold'), HOT, T_COUNT_END - 0.2)
    ui.text(560, 360, 'REINICIA', font(30), MID, T_COUNT + 0.7)
    ui.text(560, 396, data['resets'], font(56, 'ExtraBold'), HOT, T_COUNT + 0.9, stagger=0.05)
    # plan split
    disc = num(data['disc'])
    bx, by, bw, bh = MX, 486, W - 2 * MX, 36
    if t >= T_SEG:
        d.rectangle((bx - 4, by - 4, bx + bw + 4, by + bh + 4), outline=DIM, width=2)
        ui.bar(bx, by, bw, bh, week / 100, T_SEG, (18, 120, 58), track=False)
        ui.bar(bx, by, bw, bh, disc / 100, T_SEG, GREEN, track=False)
    tiles = ((W - 2 * MX - 2 * 24) * 0.38, (W - 2 * MX - 2 * 24) * 0.38, (W - 2 * MX - 2 * 24) * 0.24)
    out_share = pct(100 - num(data['share']))
    x = MX
    for k, (label, val, dv, sub, color, sq, tw) in enumerate(zip(
            ('DISCORD', 'FUERA DE DISCORD', 'LIBRE'), (data['disc'], data['out'], pct(100 - week)),
            (data['ddisc'], data['dout'], None), (f'{data["share"]} DE LO USADO', f'{out_share} DE LO USADO', 'DEL PLAN'),
            (GREEN, MID, DIM), (GREEN, (18, 120, 58), (0, 0, 0, 0)), tiles)):
        t0 = T_SEG + 0.4 + 0.25 * k
        if t >= t0:
            fl = max(0, 1 - (t - t0) / 0.35)
            d.rectangle((x, 548, x + tw, 680), fill=(60, 255, 140, int(150 * fl)), outline=color, width=2)
            d.rectangle((x + 16, 564, x + 36, 584), fill=sq, outline=DIM, width=2)
        ui.text(x + 46, 560, label, font(24, 'ExtraBold'), color if k < 2 else MID, t0)
        w = ui.text(x + 16, 594, val, font(54, 'ExtraBold'), HOT if k < 2 else MID, t0 + 0.15, stagger=0.05)
        if dv:
            ui.text(x + 28 + w, 612, arrow(dv), font(30, 'ExtraBold'), HOT, t0 + 0.35)
        ui.text(x + 16, 652, sub, font(20), MID, t0 + 0.25, stagger=0.015)
        x += tw + 24
    # ranking
    d.line((MX, 708, MX + (W - 2 * MX) * ease((t - T_RANK) / 0.6), 708), fill=DIM, width=2) if t >= T_RANK else None
    ui.text(MX, 724, 'RANKING · PROYECTOS DISCORD', font(40, 'ExtraBold'), HOT, T_RANK)
    rows = data['rows']
    if rows[0][2]:
        name, dv = max(((n, dv) for n, _, dv in rows), key=lambda r: num(r[1]))
        sub = f'% DEL PLAN · (+N) VS POST ANTERIOR · MAYOR SUBIDA: {name.upper()[:16]} {dv}'
    else:
        sub = '% DEL PLAN SEMANAL'
    ui.text(MX, 776, sub, font(22), MID, T_RANK + 0.25, stagger=0.012)
    top = max(num(v) for _, v, _ in rows)
    rh = min(110, (H - 24 - 818) // len(rows))
    for i, ((name, val, dv), t0) in enumerate(zip(rows, row_times(len(rows)))):
        if t < t0:
            continue
        y = 818 + i * rh
        first = i == 0
        fl = max(0, 1 - (t - t0) / (0.7 if first else 0.4))
        a = int(255 * fl * 0.75) + (34 if first else 0)
        if a:
            d.rectangle((MX - 20, y - 4, W - MX + 20, y + rh - 12), fill=(60, 255, 140, min(255, a)))
        if first:
            d.rectangle((MX - 20, y - 4, W - MX + 20, y + rh - 12), outline=GREEN, width=3)
        col = HOT if first else GREEN
        ui.text(MX, y + 2, f'#{i + 1}', font(48, 'ExtraBold'), HOT if first else MID, t0, scr=0.15)
        ui.text(MX + 112, y + 4, name[:20], font(44, 'ExtraBold' if first else 'Bold'), col, t0 + 0.05, stagger=0.02)
        w = ui.text(W - MX, y, val, font(54, 'ExtraBold'), HOT, t0 + 0.25, right=True, stagger=0.05)
        if dv:
            ui.text(W - MX - w - 14, y + 16, arrow(dv), font(30, 'ExtraBold'), HOT if num(dv) > 0 else MID, t0 + 0.45, right=True)
        ui.bar(MX + 112, y + rh - 34, W - 2 * MX - 112, 16, num(val) / top, t0 + 0.15, HOT if first else GREEN)
    return ui.im


def arrow(dv):
    """A change with its arrow: ▲+2, ▼-0,3, =0."""
    return f'▲{dv}' if num(dv) > 0 else f'▼{dv}' if num(dv) < 0 else '=0'


def pct(x):
    return (f'{x:.1f}'.replace('.', ',').replace(',0', '') if x < 10 else f'{x:.0f}') + '%'


# ---------- frame ----------
_S = {}


def static():
    if not _S:
        _S['near'] = Rain(24, 30, 1, 1.0)
        _S['far'] = Rain(13, 16, 2, 0.55, k=4)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
        _S['post'] = (np.clip(v, 0, 1) * np.where(yy % 3 == 2, 0.86, 1.0))[..., None].astype(np.float32)
    return _S


def blur(a, scale, radius):
    """A cheap wide blur of an H x W x C float image."""
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im = im.resize((W // scale, H // scale), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32)


def glitch_amount(data, t):
    hits = [(T_TITLE, 1.0, 0.22)] + [(t0, 1.0 if i == 0 else 0.3, 0.3 if i == 0 else 0.1) for i, t0 in enumerate(row_times(len(data['rows'])))]
    return max([s * (1 - (t - t0) / d) for t0, s, d in hits if 0 <= t - t0 < d] or [0.0])


def render(args):
    data, frame = args
    t = frame / FPS
    s = static()
    t1 = row_times(len(data['rows']))[0]
    surge = max(0.0, 1 - (t - t1) / 0.9) if t >= t1 else 0.0
    level = 1.0 if t < T_TITLE else 0.34 + 0.66 * (1 - ease((t - T_TITLE) / 0.7)) + 0.5 * surge
    nl, nh = s['near'].frame(t + 20)
    fl, fh = s['far'].frame(t + 20)
    g = nl + 0.38 * fl
    w = nh + 0.3 * fh
    bg = np.stack([g * 20 + w * 150, g * 235 + w * 255, g * 95 + w * 190], -1) * level
    ui = np.asarray(draw_ui(data, t, frame), np.float32)
    a = ui[..., 3:] / 255
    rgb = ui[..., :3] * a
    shadow = blur(np.repeat(a * 255, 3, 2), 8, 5) / 255
    bg *= 1 - np.clip(shadow * 2.4, 0, 0.93)
    out = bg * (1 - a) + rgb
    out += blur(out, 4, 6) * 0.75
    out *= s['post']
    gl = glitch_amount(data, t)
    if gl > 0:
        r = np.random.default_rng(frame)
        for _ in range(int(3 + 9 * gl)):
            y0 = int(r.integers(0, H - 10))
            hh = int(r.integers(6, 30 + 90 * gl))
            out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], int(r.integers(-70, 70) * gl), 1)
        k = int(3 + 12 * gl)
        out[..., 0] = np.roll(out[..., 0], k, 1)
        out[..., 2] = np.roll(out[..., 2], -k, 1)
        out *= 1 + 0.5 * gl
    return np.clip(out, 0, 255).astype(np.uint8).tobytes()


# ---------- sound ----------
SR = 44100


def audio(data, path):
    """A synthesized score: drone, digital rain, a tick per percent, a note per row, an impact for first place."""
    n = int(DUR * SR)
    r = np.random.default_rng(7)
    L, R = np.zeros(n + SR * 3), np.zeros(n + SR * 3)

    def add(t0, sig, pan=0.5, amp=1.0):
        i = int(t0 * SR)
        L[i:i + len(sig)] += sig * amp * np.cos(pan * np.pi / 2)
        R[i:i + len(sig)] += sig * amp * np.sin(pan * np.pi / 2)

    def tone(f, dur, decay, harm=(1.0,)):
        tt = np.arange(int(dur * SR)) / SR
        return sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm)) * np.exp(-tt / decay) * np.minimum(1, tt / 0.004)

    def impact(t0, amp):
        tt = np.arange(int(1.6 * SR)) / SR
        f = 38 + 80 * np.exp(-tt / 0.09)
        add(t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.55), amp=amp)
        nz = np.convolve(r.normal(size=int(0.5 * SR)), np.ones(24) / 24, 'same') * np.exp(-np.arange(int(0.5 * SR)) / SR / 0.1)
        add(t0, nz, 0.3, amp * 0.5)
        add(t0, nz[::-1].copy()[::-1], 0.7, amp * 0.5)

    def zap(t0, amp, pan):
        m = int(0.09 * SR)
        tt = np.arange(m) / SR
        add(t0, r.normal(size=m) * np.sin(2 * np.pi * 1900 * tt) * np.exp(-tt / 0.025), pan, amp)

    tt = np.arange(n) / SR
    drone = sum(np.sin(2 * np.pi * 36.71 * h * tt * (1 + dt_)) / h for h in (1, 2, 3, 4, 6) for dt_ in (-0.003, 0.004))
    drone *= (0.75 + 0.25 * np.sin(2 * np.pi * 0.23 * tt)) * np.minimum(1, tt / 1.2)
    add(0, drone, 0.5, 0.07)
    for _ in range(520):
        t0 = r.uniform(0, DUR - 0.1)
        m = int(0.012 * SR)
        add(t0, np.sin(2 * np.pi * r.uniform(2500, 7000) * np.arange(m) / SR) * np.hanning(m), r.uniform(0, 1), r.uniform(0.01, 0.035) * (1.6 if t0 < T_TITLE else 1))
    tt = np.arange(int(1.4 * SR)) / SR
    add(0.1, r.normal(size=len(tt)) * (tt / 1.4) ** 3, 0.5, 0.09)
    impact(T_TITLE, 0.8)
    week = int(num(data['week']))
    for i in range(1, week + 1):
        x = 1 - (1 - i / week) ** (1 / 3)
        add(T_COUNT + x * (T_COUNT_END - T_COUNT), tone(500 + 1400 * i / week, 0.05, 0.012, (1, 0.5, 0.3)), 0.2 + 0.6 * i / week, 0.07)
    for f in (587.33, 880.0, 1174.66):
        add(T_COUNT_END, tone(f, 1.6, 0.45, (1, 0.3)), 0.5, 0.09)
    add(T_RANK, tone(220, 0.5, 0.12, (1, 0.5, 0.25)), 0.5, 0.12)
    zap(T_RANK, 0.1, 0.5)
    scale = [293.66, 349.23, 392.0, 440.0, 523.25, 587.33, 698.46]
    ts = row_times(len(data['rows']))
    for i, t0 in enumerate(ts):
        k = len(ts) - 1 - i
        zap(t0, 0.16, 0.35 + 0.3 * (k % 2))
        sw = np.arange(int(0.7 * SR)) / SR
        add(t0 + 0.15, np.sin(2 * np.pi * np.cumsum(180 + 700 * (sw / 0.7) ** 2) / SR) * np.hanning(len(sw)), 0.5, 0.035)
        if i:
            add(t0, tone(scale[k % len(scale)], 1.2, 0.35, (1, 0.4, 0.15)), 0.5, 0.17)
    impact(ts[0], 1.0)
    for f in (293.66, 587.33, 698.46, 880.0, 1174.66):
        add(ts[0], tone(f, 3.5, 1.1, (1, 0.35, 0.12)), 0.5, 0.085)
    arp = [293.66, 440.0, 587.33, 698.46, 440.0, 587.33, 880.0, 587.33]
    t0, i = ts[0] + 0.5, 0
    while t0 < DUR - 1.2:
        add(t0, tone(arp[i % 8], 0.4, 0.09, (1, 0.3)), 0.25 + 0.5 * (i % 2), 0.045)
        t0, i = t0 + 0.125, i + 1
    ir_t = np.arange(int(1.8 * SR)) / SR
    out = []
    for ch, seed in ((L, 1), (R, 2)):
        ir = np.random.default_rng(seed).normal(size=len(ir_t)) * np.exp(-ir_t / 0.45)
        m = 1 << int(np.ceil(np.log2(len(ch) + len(ir))))
        wet = np.fft.irfft(np.fft.rfft(ch, m) * np.fft.rfft(ir, m), m)[:len(ch)]
        out.append((ch + 0.012 * wet)[:n])
    s = np.stack(out, 1)
    s *= np.minimum(1, (DUR - np.arange(n) / SR) / 1.2)[:, None]
    s = np.tanh(s / np.abs(s).max() * 1.6) / np.tanh(1.6) * 0.84
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2), wf.setsampwidth(2), wf.setframerate(SR)
        wf.writeframes((s * 32767).astype('<i2').tobytes())


def main(argv):
    data = parse(argv[0])
    now = dt.datetime.now()
    data['stamp'] = f'{now.day} {"ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()[now.month - 1]} · {now:%H:%M}'
    if argv[1] == '--still':
        for t in argv[3:]:
            Image.frombytes('RGB', (W, H), render((data, int(float(t) * FPS)))).save(argv[2] % float(t))
        return 0
    out = argv[1]
    wav = out + '.wav'
    audio(data, wav)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', wav, '-c:v', 'libx264', '-threads', str(PROCS), '-preset', 'slow', '-crf', '19', '-maxrate', '5.2M', '-bufsize', '5.2M', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    with mp.Pool(PROCS) as pool:
        for b in pool.imap(render, [(data, f) for f in range(int(DUR * FPS))], chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    code = ff.wait()
    os.remove(wav)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
