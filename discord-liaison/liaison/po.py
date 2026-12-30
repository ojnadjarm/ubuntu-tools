"""Product-owner handoff (T1412 P5, T1515 P31): inbox messages go by code to their project's manager or the router with
`po-ask`; the PO's replies in <po>/outbox/discord/ are posted to their thread. `python -m liaison.po handoff|relay`."""
import asyncio
import glob
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import unicodedata
from contextlib import redirect_stdout

import aiohttp
from discordbot.config import Config
from discordbot.rest import RestError
from discordbot.vault import make_rest
from discordbot.store import save_json

from .cli import App
from agent_work import po_papers  # noqa: E402  (lib/, as above)
from chat_guard import outward  # noqa: E402  (lib/ is on sys.path via .cli)
from .runlock import run_lock
from .watch import AUDIO_EXT, FILE_EXT, lost, unpack

UPLOAD_MAX = 10 * 1024 * 1024
FILE_MAX, FILES_MAX = 1024 * 1024, 5
FILE_TYPES = ('.md', '.txt')
FRESH = 5


def emoji(text):
    """True when the text is one emoji alone (an ack: ✅ 👍 👀 🙌), modifiers and joiners allowed."""
    cats = [unicodedata.category(c) for c in text.strip()]
    return 0 < len(cats) <= 8 and 'So' in cats and all(c in ('So', 'Sk', 'Mn', 'Cf') for c in cats)


async def react(app, tid, text):
    """React the emoji on the newest message in the thread not written by our bot; '' on success, else the why."""
    if not await app.allowed(tid):
        return f'refused: {tid} is neither a thread of the forum nor #general'
    me = (await app.rest.me())['id']
    target = next((m for m in await app.rest.messages(tid, 50) if (m.get('author') or {}).get('id') != me), None)
    if target is None:
        return f'no message in thread {tid} to react to'
    await app.rest.react(tid, target['id'], text.strip())
    return ''


async def askers(app, tid, text):
    """The ids `<@id>` in the text that belong to someone who wrote in the thread's recent messages: the only pings allowed."""
    ids = set(re.findall(r'<@!?(\d+)>', text))
    if not ids:
        return []
    return sorted(ids & {(m.get('author') or {}).get('id') for m in await app.rest.messages(tid, 100)})


def po_home(env):
    return env.get('LIAISON_PO_HOME') or env.get('HARNESS_HOME') or os.path.expanduser('~/agents')


async def handoff(app, env):
    """po-ask every inbox message `Registry.dispatch` gives an agent, once (state/po-asked.json, saved after each), its images copied into
    that agent's folder; with a router set the handed message leaves the liaison inbox, so no triage run wakes for it.
    Posts nothing: the agent's first reply is the ack. Returns the number handed off."""
    path = os.path.join(app.home, 'state', 'po-asked.json')
    with app.locked():
        app.reload()
        try:
            with open(path) as f:
                asked = set(json.load(f))
        except (OSError, ValueError):
            asked = set()
        handed = set()
        for m in app.state.inbox:
            pid = (app.state.thread(m['thread_id']) or {}).get('project', '')
            to = app.registry.dispatch(m, pid)
            if to is None:
                continue
            if m['id'] not in asked:
                if not await deliver(app, env, to, m, pid):
                    continue
                save_json(path, sorted(asked | handed | {m['id']}))
            handed.add(m['id'])
        n = len(handed - asked)
        save_json(path, sorted(asked | handed))
        if app.registry.router and handed:
            app.state.inbox = [m for m in app.state.inbox if m['id'] not in handed]
            save_json(os.path.join(app.home, 'state', 'inbox.json'), app.state.inbox)
    return n


async def deliver(app, env, to, m, pid):
    """File one message with po-ask, a payload.json's text as its text, its downloaded images, audio and .zip/.md/.txt
    files attached; when po-ask refuses the audio or files, filed again without them and a note each. The liaison keeps
    no copy. True when filed."""
    await app.fetch_images([m])
    m, imgs = unpack(m, app.images(m['id']))
    notes = ''.join(f'\n[image {i + 1}: {app.note(p)}]' for i, p in enumerate(imgs) if app.note(p)) + lost(m)
    audio = [p for p in imgs if os.path.splitext(p)[1].lower() in AUDIO_EXT + FILE_EXT]
    try:
        if subprocess.call(ask(env, to, m, pid, imgs, notes), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL) == 0:
            return True
        if not audio:
            return False
        for p in audio:
            n = m['attachments'][int(os.path.basename(p).split('.')[0].rsplit('-', 1)[1])]['filename']
            notes += f'\n[{"audio" if os.path.splitext(p)[1].lower() in AUDIO_EXT else "file"} {n} not passed: po-ask refused it]'
        return subprocess.call(ask(env, to, m, pid, [p for p in imgs if p not in audio], notes),
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL) == 0
    finally:
        for f in glob.glob(os.path.join(glob.escape(app.work), f'{m["id"]}-*')):
            os.unlink(f)


async def approvals(app, env):
    """Pass each owner ✅ the bot recorded (`approvals/<message>.json` beside its nudge file) to the thread's manager once,
    as his word: re-checked on Discord, the message's id and first 200 characters. Returns the number passed."""
    folder = os.path.join(os.path.dirname(app.nudge_file), 'approvals')
    path = os.path.join(app.home, 'state', 'approved.json')
    try:
        with open(path) as f:
            done = set(json.load(f))
    except (OSError, ValueError):
        done = set()
    n = 0
    for f in sorted(glob.glob(os.path.join(glob.escape(folder), '*.json'))):
        try:
            with open(f) as fh:
                rec = json.load(fh)
            tid, mid = str(rec['channel_id']), str(rec['message_id'])
        except (OSError, ValueError, KeyError):
            os.unlink(f)
            continue
        pid = (app.state.thread(tid) or {}).get('project', '')
        to = app.registry.route(pid) if pid else None
        if mid in done or not app.owner or rec.get('user_id') != app.owner or to in (None, 'liaison'):
            os.unlink(f)
            continue
        try:
            if app.owner not in {u['id'] for u in await app.rest.reactors(tid, mid, '✅')}:
                os.unlink(f)
                continue
            text = (await app.rest.call('GET', f'/channels/{tid}/messages/{mid}')).get('content', '')
        except (RestError, aiohttp.ClientError, asyncio.TimeoutError):
            continue
        m = {'id': mid, 'thread_id': tid, 'thread': (app.state.thread(tid) or {}).get('title', ''), 'author_id': app.owner,
             'author': 'owner', 'content': f'the owner approved this message (✅): message {mid}: "{text[:200]}"'}
        if subprocess.call(ask(env, to, m, pid), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL) != 0:
            continue
        done.add(mid)
        save_json(path, sorted(done))
        os.unlink(f)
        n += 1
    return n


def ask(env, to, m, pid, images=(), notes=''):
    """The po-ask command that files one Discord message for agent `to` (the router also gets the thread's project), audio
    as `--audio`, .zip/.md/.txt (.patch/.diff/.csv/.tsv/.json as <name>.txt) as `--file`, other files as `--image`; `--owner` only when its author id is DISCORD_OWNER_ID."""
    where = f'thread "{m["thread"]}"' + (f', project {pid or "none"}' if to != f'po-{pid}' else '')
    owner = ['--owner'] if env.get('DISCORD_OWNER_ID') and m.get('author_id') == env['DISCORD_OWNER_ID'] else []
    return shlex.split(env.get('LIAISON_PO_ASK', 'po-ask')) + [
        to.removeprefix('po-'), '--from', 'liaison', '--channel', 'discord', '--thread', m['thread_id'],
        *[a for p in images for a in (flag(p), p)],
        *owner, '--copy',
        f'{m["author"]} (Discord{f" <@{m["author_id"]}>" if m.get("author_id") else ""}, {where}, message {m["id"]}): {m["content"]}{notes}']


def flag(path):
    """The po-ask flag for a downloaded attachment."""
    ext = os.path.splitext(path)[1].lower()
    return '--audio' if ext in AUDIO_EXT else '--file' if ext in FILE_EXT else '--image'


def outbox_files(app, env):
    agents = {p['po'] for p in app.registry.projects.values() if p.get('po')} | {app.registry.router} - {None}
    for name in sorted(agents):
        yield from sorted(glob.glob(os.path.join(glob.escape(po_home(env)), name, 'outbox', 'discord', '*.md')))


def media_roots(app, env, name):
    """Where agent `name`'s reply images may live: its own folder, its papers and the clones of the projects it manages."""
    clones = [p['clone'] for p in app.registry.projects.values() if p.get('po') == name and p.get('clone')]
    return [os.path.join(po_home(env), name), os.path.join(po_papers(), name.removeprefix('po-'))] + [home_path(env, c) for c in clones]


def home_path(env, path):
    return os.path.join(env.get('HOME', os.path.expanduser('~')), path[2:]) if path.startswith('~/') else path


def file_types(app, name):
    """The `file:` extensions agent `name` may post: .md/.txt plus its projects' `files` in projects.json."""
    return FILE_TYPES + tuple(e for p in app.registry.projects.values() if p.get('po') == name for e in p.get('files', ()))


def file_breach(files, roots, types=FILE_TYPES):
    """Why a reply's `file:` attachments may not go out (one of `types`, existing, under `roots`, <= FILE_MAX, <= FILES_MAX,
    passing the outward guard), or ''."""
    if len(files) > FILES_MAX:
        return f'more than {FILES_MAX} files'
    for p in files:
        real = os.path.realpath(p)
        if not p.endswith(types):
            return f'file not a {"/".join(types)}: {p}'
        if not os.path.isfile(real):
            return f'file missing: {p}'
        if not any(real.startswith(os.path.realpath(r) + os.sep) for r in roots):
            return f'file outside your folder or clone: {p}'
        if os.path.getsize(real) > FILE_MAX:
            return f'file over 1 MB: {p}'
        with open(real, errors='replace') as fh:
            ok, rule = outward(fh.read())
        if not ok:
            return f'file refused ({rule}): {p}'
    return ''


async def relay(app, env, kept=None):
    """Post each PO reply (`thread: <id>` line, `image: <path>` lines, then the text) with the liaison's own post; move it
    to sent/ or refused/ (with a `<name>.why` line and a line in the agent's REPORT.md; the router may post in any forum
    thread or #general, a manager only in its own projects' threads); one emoji alone is a reaction (T2360). A transient
    error on the thread lookup leaves the file in the outbox (added to `kept`) for the next relay; a file with no text
    younger than FRESH seconds (half written) waits for a later pass. Images must sit in the agent's own folder or its clone; a ZIP (PK magic, <= cap) only there.
    `file: <path>` lines after the images (outbox-post --file) attach a .md/.txt (or a type in the project's `files`) from the same roots, <= 1 MB, <= 5."""
    n, kept = 0, set() if kept is None else kept
    cap = int(env.get('LIAISON_UPLOAD_MAX') or UPLOAD_MAX)
    for f in outbox_files(app, env):
        if f in kept:
            continue
        with open(f) as fh:
            head, _, text = fh.read().partition('\n')
        if not text.strip() and time.time() - os.path.getmtime(f) < FRESH:
            await asyncio.sleep(0.5)
            continue
        images = []
        while text.startswith('image:'):
            line, _, text = text.partition('\n')
            images += ['--image', home_path(env, line.removeprefix('image:').strip())]
        files = []
        while text.startswith('file:'):
            line, _, text = text.partition('\n')
            files.append(home_path(env, line.removeprefix('file:').strip()))
        name = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(f))))
        app.media_roots = media_roots(app, env, name)
        bad = file_breach(files, app.media_roots, file_types(app, name))
        tid = head.removeprefix('thread:').strip()
        big = [p for p in images[1::2] if os.path.isfile(p) and os.path.getsize(p) > cap]
        mine = name == app.registry.router or app.registry.route((app.state.thread(tid) or {}).get('project', '')) == name
        ok = not big and not bad and mine and head.startswith('thread:') and tid.isdigit() and bool(text.strip())
        why = (f'image over LIAISON_UPLOAD_MAX ({cap} bytes): {" ".join(big)}' if big else bad if bad else
               f'thread {tid} is not a thread of a project {name} manages' if tid.isdigit() and not mine else
               '' if ok else 'no `thread: <id>` line or no text')
        if ok:
            try:
                await app.allowed(tid)
            except (RestError, aiohttp.ClientError, asyncio.TimeoutError, OSError):
                kept.add(f)
                continue
            out = io.StringIO()
            try:
                if not images and not files and emoji(text):
                    why = await react(app, tid, text)
                    ok = not why
                else:
                    with redirect_stdout(out):
                        ok = await app.post([tid, *images, text.strip()], await askers(app, tid, text)) == 0
                    for path in files if ok and not env.get('LIAISON_DRY_RUN') else ():
                        await app.rest.send_file(tid, '', path)
            except (RestError, aiohttp.ClientError, OSError) as e:
                ok, why = False, f'{type(e).__name__}: {e}'
            sys.stdout.write(out.getvalue())
            if not ok and not why:
                why = (out.getvalue().strip().splitlines() or ['post failed'])[-1]
        dest = os.path.join(os.path.dirname(f), 'sent' if ok else 'refused')
        os.makedirs(dest, exist_ok=True)
        shutil.move(f, os.path.join(dest, os.path.basename(f)))
        if not ok:
            with open(os.path.join(dest, os.path.basename(f) + '.why'), 'w') as w:
                w.write(why + '\n')
            with open(os.path.join(po_home(env), name, 'REPORT.md'), 'a') as r:
                r.write(f'refused reply: outbox/discord/refused/{os.path.basename(f)} ({why})\n')
        n += bool(ok)
    return n


async def amain(argv, env=None, rest=None):
    env = dict(os.environ) if env is None else env
    cmd = argv[0] if argv else ''
    if cmd == 'handoff':
        n = await handoff(App(env, rest), env)
        if n:
            print(f'handed {n} message(s) to their PO agent')
        return 0
    if cmd != 'relay':
        print('usage: python -m liaison.po handoff|relay')
        return 2
    probe = App(env, rest)
    with run_lock(os.path.join(probe.home, 'state', 'relay.lock'), wait=True):
        if not any(True for _ in outbox_files(probe, env)):
            return 0
        own = rest is None
        if own:
            cfg = Config.from_env(env)
            rest = make_rest(cfg, env, 'discord-liaison')
        try:
            n, kept = 0, set()
            while any(f not in kept for f in outbox_files(probe, env)):
                n += await relay(App(env, rest), env, kept)
            print(f'relayed {n} PO repl(ies)')
            return 0
        finally:
            if own:
                await rest.close()


if __name__ == '__main__':
    sys.exit(asyncio.run(amain(sys.argv[1:])))
