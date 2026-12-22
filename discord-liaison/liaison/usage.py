"""discord-liaison usage [--dry-run|--render <out.mp4>]: the daily #general post of the weekly plan % and the Discord projects' share (T2075),
as the Matrix leaderboard MP4 with the text as caption, or the text alone when the render fails or is over the upload cap (T2535);
each figure carries its change since the previous post, kept in state/usage-last.json (T2560)."""
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

from discordbot.store import save_json

# USD per million tokens (input, output, cache write 5m, cache write 1h, cache read): Claude Code's baked model catalog.
PRICES = {
    'claude-fable-5-2': (8, 40, 10, 16, 0.2),
    'claude-fable-5-1': (10, 50, 12.5, 20, 0.25),
    'claude-fable-5': (10, 50, 12.5, 20, 1),
    'claude-opus-5-6': (4, 20, 5, 8, 0.2),
    'claude-opus-5-5': (4, 20, 5, 8, 0.2),
    'claude-opus-5': (5, 25, 6.25, 10, 0.5),
    'claude-sonnet-5-6': (2, 10, 2.5, 4, 0.1),
    'claude-sonnet-5-5': (2, 10, 2.5, 4, 0.1),
    'claude-sonnet-5': (2, 10, 2.5, 4, 0.2),
    'claude-haiku-5-5': (0.1, 0.5, 0.125, 0.2, 0.01),
    'claude-haiku-4-5': (1, 5, 1.25, 2, 0.1),
}
FAMILY = {'fable': 'claude-fable-5-2', 'opus': 'claude-opus-5-6', 'sonnet': 'claude-sonnet-5-6', 'haiku': 'claude-haiku-5-5'}
COORD = 'coordinación'
TZ = ZoneInfo('Europe/Madrid')
DAYS = ('lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom')
TOP = 5
HELP = ('usage: discord-liaison usage [--dry-run|--render <out.mp4>]  (no flag: post to #general; --dry-run: print the text, '
        'post nothing; --render: print the text and write its Matrix MP4, post nothing)')
RENDER_TIMEOUT = 240


def price(model):
    """The price row of a model id, by exact id or by family; None for synthetic or unknown turns."""
    model = (model or '').split('[')[0]
    if model in PRICES:
        return PRICES[model]
    fam = next((f for f in FAMILY if f in model), None)
    return PRICES[FAMILY[fam]] if fam else None


def weight(model, u):
    """API list cost of one turn's usage, the proxy for its plan weight."""
    p = price(model)
    if not p:
        return 0.0
    write = u.get('cache_creation_input_tokens') or 0
    hour = min(write, (u.get('cache_creation') or {}).get('ephemeral_1h_input_tokens') or 0)
    return ((u.get('input_tokens') or 0) * p[0] + (u.get('output_tokens') or 0) * p[1] + (write - hour) * p[2]
            + hour * p[3] + (u.get('cache_read_input_tokens') or 0) * p[4]) / 1e6


class Classifier:
    """Maps a session's start directory to its Discord bucket (a project id or COORD), or None when it is not Discord."""

    def __init__(self, home, projects):
        ag = os.path.join(home, 'agents')
        self.roots = [(os.path.join(ag, d), COORD) for d in ('po-discord', 'discord-liaison', 'discord-bot')]
        for p in projects:
            self.roots.append((os.path.join(ag, f'po-{p["id"]}'), p['id']))
            if p.get('clone'):
                self.roots.append((os.path.join(home, p['clone'].removeprefix('~/')), p['id']))
        self.roots.sort(key=lambda r: -len(r[0]))

    def bucket(self, cwd):
        for root, name in self.roots:
            if cwd == root or cwd.startswith(root + '/') or cwd.startswith(root + '-wt-'):
                return name
        return None


def tally(root, start, end, classify):
    """(all weighted, {bucket: weighted}) over the assistant turns in [start, end), each message counted once."""
    total, buckets, seen = 0.0, {}, set()
    for f in glob.glob(os.path.join(root, '*', '**', '*.jsonl'), recursive=True):
        try:
            if os.path.getmtime(f) < start.timestamp():
                continue
            lines = open(f, errors='replace').read().splitlines()
        except OSError:
            continue
        cwd, turns = None, []
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            cwd = cwd or r.get('cwd')
            if r.get('type') == 'assistant' and r.get('timestamp'):
                turns.append(r)
        name = classify.bucket(cwd) if cwd else None
        for r in turns:
            m = r.get('message') or {}
            k = (m.get('id'), r.get('requestId'))
            when = dt.datetime.fromisoformat(r['timestamp'].replace('Z', '+00:00'))
            if k in seen or not start <= when < end:
                continue
            seen.add(k)
            w = weight(m.get('model'), m.get('usage') or {})
            total += w
            if name:
                buckets[name] = buckets.get(name, 0.0) + w
    return total, buckets


def pct(x):
    """A percentage in Spanish style: one decimal under 10 (comma), none above."""
    return (f'{x:.1f}'.replace('.', ',').replace(',0', '') if x < 10 else f'{x:.0f}') + '%'


def change(x):
    """A signed change in plan points, Spanish style, e.g. +2, +1,1, -0,3."""
    s = pct(abs(x))[:-1]
    return f'+{s}' if x >= 0 or s == '0' else f'-{s}'


def snapshot(week, resets, total, buckets):
    """The figures a post shows, in plan points: week, Discord, and each bucket."""
    plan = {k: v / total * week for k, v in buckets.items()} if total else {}
    return {'resets_at': resets.isoformat(), 'week': week, 'disc': sum(plan.values()), 'plan': plan}


def render(week, resets, total, buckets, prev=None):
    """The Spanish post: week used %, its reset, Discord vs outside Discord, top projects; with prev, each one's change."""
    now = snapshot(week, resets, total, buckets)
    if prev and abs((dt.datetime.fromisoformat(prev['resets_at']) - resets).total_seconds()) > 3600:
        prev = None
    # Spend never shrinks: a dip is the token proxy's rescaling, shown as +0.
    since = (lambda new, old: f' ({change(max(0.0, new - old))})') if prev else (lambda new, old: '')
    r = resets.astimezone(TZ) + dt.timedelta(seconds=30)
    moved = f'{change(week - prev["week"])} desde el último post; ' if prev else ''
    head = f'Plan semanal: {pct(week)} usado ({moved}reinicia {DAYS[r.weekday()]} {r:%H:%M}).'
    disc = now['disc']
    if not disc:
        return f'{head} Proyectos Discord: 0% del plan.'
    ranked = sorted(((v, k) for k, v in now['plan'].items() if v > 0), key=lambda r: (-r[0], r[1]))
    parts = [(k, v, [k]) for v, k in ranked[:TOP]] + (
        [('otros', sum(v for v, _ in ranked[TOP:]), [k for _, k in ranked[TOP:]])] if ranked[TOP:] else [])
    old = (prev or {}).get('plan') or {}
    split = ', '.join(f'{k} {pct(v)}{since(v, sum(old.get(x, 0.0) for x in ks))}' for k, v, ks in parts)
    out = week - disc
    return (f'{head} Proyectos Discord: {pct(disc)} del plan{since(disc, (prev or {}).get("disc", 0.0))}, '
            f'{pct(disc / week * 100)} de lo usado; fuera de Discord: {pct(out)}'
            f'{since(out, (prev or {}).get("week", 0.0) - (prev or {}).get("disc", 0.0))}. Por proyecto: {split}.')


def report(plan, root, home, projects, now, prev=None):
    """(post, snapshot) for a `plan-usage --json` reading, changes against prev; None when it has no weekly figure."""
    w = (plan or {}).get('week') or {}
    if w.get('pct') is None or not w.get('resets_at'):
        return None
    resets = dt.datetime.fromisoformat(w['resets_at'])
    total, buckets = tally(root, resets - dt.timedelta(days=7), now, Classifier(home, projects))
    week = float(w['pct'])
    return render(week, resets, total, buckets, prev), snapshot(week, resets, total, buckets)


def draw(text, out, env):
    """Render the Matrix MP4 of `text` to out; True on success."""
    py = shutil.which('python3', path=env.get('PATH')) or sys.executable
    cmd = [env['LIAISON_USAGE_RENDER']] if env.get('LIAISON_USAGE_RENDER') else [
        'nice', '-n', '10', py, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'matrix_render.py')]
    try:
        return subprocess.run(cmd + [text, out], timeout=RENDER_TIMEOUT, env=env).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def video(text, env):
    """The MP4 of `text` in the liaison's papers jobs/usage/ (earlier renders removed), or None on a failure or over the cap."""
    from .cli import liaison_papers
    from .po import UPLOAD_MAX
    d = os.path.join(env.get('LIAISON_PAPERS') or liaison_papers(), 'jobs', 'usage')
    os.makedirs(d, exist_ok=True)
    for old in os.listdir(d):
        os.remove(os.path.join(d, old))
    fd, out = tempfile.mkstemp('.mp4', 'usage-', d)
    os.close(fd)
    ok = draw(text, out, env)
    cap = int(env.get('LIAISON_UPLOAD_MAX') or UPLOAD_MAX)
    if ok and 0 < os.path.getsize(out) <= cap:
        return out
    print(f'discord-liaison usage: no video ({"render failed" if not ok else f"{os.path.getsize(out)} bytes, cap {cap}"}); '
          'posting the text', file=sys.stderr)
    for p in (out, out + '.wav'):
        if os.path.exists(p):
            os.remove(p)
    return None


def main(argv, env=None):
    env = dict(os.environ) if env is None else env
    if argv not in ([], ['--dry-run']) and not (len(argv) == 2 and argv[0] == '--render' and argv[1].endswith('.mp4')):
        print(HELP)
        return 0 if argv[0] in ('-h', '--help') else 2
    dry = bool(argv)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    last = os.path.join(env.get('LIAISON_HOME') or here, 'state', 'usage-last.json')
    try:
        prev = json.load(open(last))
    except (OSError, ValueError):
        prev = None
    home = env.get('HOME') or os.path.expanduser('~')
    projects = json.load(open(os.path.join(here, 'projects.json')))['projects']
    r = subprocess.run(['plan-usage', '--json'], capture_output=True, text=True, timeout=60, env=env)
    try:
        plan = json.loads(r.stdout)
    except ValueError:
        plan = None
    root = os.path.join(env.get('HARNESS_CONTEXT_DIR') or os.path.join(home, '.claude'), 'projects')
    got = report(plan, root, home, projects, dt.datetime.now(dt.timezone.utc), prev)
    if got is None:
        print('discord-liaison usage: no weekly reading from plan-usage; nothing posted', file=sys.stderr)
        return 1
    text, snap = got
    if dry:
        print(text)
        return 0 if argv == ['--dry-run'] or draw(text, argv[1], env) else 1
    channel = env.get('DISCORD_USAGE_CHANNEL') or env.get('DISCORD_GENERAL_ID') or ''
    if not channel.isdigit():
        print('discord-liaison usage: no DISCORD_USAGE_CHANNEL or DISCORD_GENERAL_ID; nothing posted', file=sys.stderr)
        return 1
    mp4 = video(text, env)
    image = ['--image', mp4] if mp4 else []
    code = subprocess.run(['outbox-post', 'discord', channel, *image, '-'], input=text, text=True, env=env).returncode
    if code == 0:
        os.makedirs(os.path.dirname(last), exist_ok=True)
        save_json(last, snap)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
