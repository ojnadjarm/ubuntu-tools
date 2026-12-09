"""discord-liaison tick|wake|check|inbox|done|post|map|pr|job|status: the liaison's tools for #foro and #general (T1409, T1411, T1414, T1421)."""
import asyncio
import glob
import json
import math
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from urllib.parse import quote

import aiohttp
from discordbot.cli import write_config
from discordbot.config import LANGUAGE_RULE, Config, friend_bots
from discordbot.rest import RestError
from discordbot.runner import SECRET_KEYS
from discordbot.sanitize import chunks, clean
from discordbot.vault import LEASE_ENV, make_rest

from .caps import Caps
from .context import ContextRenderer, self_line
from .friendbots import HELD, MARK, Gate
from .history import History
from .jobs import JobQueue
from .models import pick
from .placement import NOTE_MAX, homes, misplaced
from .routing import BLOCKERS, MAX_ATTEMPTS, after_failure, route
from .registry import Registry
from .runlock import run_lock
from .state import State
from .threads import batch, key, merge, newer
from .wake import debounce
from .watch import AUDIO_EXT, CDN, PATCH_EXT, PAYLOAD, TEXT_EXT, VIDEO_EXT, Watcher, cap, lost, payload_text

GENERAL = '#general'
ME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ME), 'lib'))
from agent_work import liaison_papers  # noqa: E402
from chat_guard import has_owner_name  # noqa: E402
from image_grant import GRANT  # noqa: E402
USAGE = ('usage: discord-liaison tick [--dry-run]|wake|check|inbox|done|post <thread> [--image <file>] [--reply <message>] <text…>|'
         'react <thread> <message> <emoji>|art [--asked <quote>] <prompt…>|escalate <message> <blocker> <what…>|map <thread> <project>|pr <project>|'
         'job <message> [--project <id>] [--class <class>] <task…>|job-run <id>|status|usage [--dry-run]')
STALE = ('refused: stale: a newer message from the requester or the owner is waiting in this conversation; do not post '
         'or react. The triage run handles it (it may replace this job). End with `stale: <what you made>`.')
FAILED = '{author}, no he podido terminarlo. Lo paso al orquestador y te respondo aquí.'
IMAGE_MAGIC = (b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff')
ZIP_MAGIC = b'PK\x03\x04'
SEEN_MAGIC = IMAGE_MAGIC + (b'GIF87a', b'GIF89a')
MAX_IMAGE = 10 * 1024 * 1024
MAX_MEDIA = 25 * 1024 * 1024
MAX_FILES = 10
SHEET_FRAMES, SHEET_PX = 12, 2048
FRAMES_MAX, FRAMES_PX = 10 * 1024 * 1024, 1280
FRAMES_TRIES = ((1, 3), (1, 10), (2, 10), (4, 15), (10, 25))


def _probe(path):
    """(frames, seconds) of an animation, by decoding it with ffprobe."""
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                        'stream=nb_read_frames:format=duration', '-of', 'json', path],
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    d = json.loads(r.stdout or '{}')
    frames = int((d.get('streams') or [{}])[0].get('nb_read_frames') or 0)
    try:
        secs = float(d.get('format', {}).get('duration'))
    except (TypeError, ValueError):
        secs = 0.0
    return frames, secs


def still(path):
    """Replace a GIF/WebP/video with one PNG contact sheet (up to 12 evenly sampled frames, numbered, in order); return a note.

    Read takes stills only. The file is dropped when ffmpeg cannot decode it."""
    png, ext = os.path.splitext(path)[0] + '.png', os.path.splitext(path)[1].lower()
    kind = ext[1:].upper() + (' video' if ext in VIDEO_EXT else '')
    note = ''
    try:
        frames, secs = _probe(path)
        if frames:
            k = min(SHEET_FRAMES, frames)
            pick = sorted({round(i * (frames - 1) / max(k - 1, 1)) for i in range(k)})
            cols = min(4, len(pick))
            rows = math.ceil(len(pick) / cols)
            cell = SHEET_PX // cols
            vf = (f"drawtext=text='%{{eif\\:n+1\\:d}}':x=6:y=6:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.7,"
                  f"select='{'+'.join(f'eq(n\\,{n})' for n in pick)}',"
                  f"scale='min({cell},iw)':'min({cell},ih)':force_original_aspect_ratio=decrease,tile={cols}x{rows}")
            rc = subprocess.call(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', path, '-vf', vf, '-frames:v', '1',
                                  '-fps_mode', 'passthrough', png], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            if rc == 0:
                note = (f'{kind}, {frames} frames, {secs:.1f} s: contact sheet of {len(pick)} frames sampled evenly, '
                        'numbered, in order')
    except (subprocess.TimeoutExpired, ValueError):
        pass
    if note and ext in VIDEO_EXT:
        note += '; ' + frames_zip(path)
    os.unlink(path)
    if not note and os.path.exists(png):
        os.unlink(png)
    return note


def _frames(path, folder, every, q):
    """Extract one JPEG frame every `every` seconds (long side <= FRAMES_PX) into folder as frame-0001.jpg…; True when made."""
    vf = f"fps=1/{every},scale='min({FRAMES_PX},iw)':'min({FRAMES_PX},ih)':force_original_aspect_ratio=decrease"
    try:
        rc = subprocess.call(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', path, '-vf', vf, '-q:v', str(q),
                              os.path.join(folder, 'frame-%04d.jpg')], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    except subprocess.TimeoutExpired:
        return False
    return rc == 0 and bool(os.listdir(folder))


def frames_zip(path):
    """Write the video's frames as <base>.frames.zip (<= FRAMES_MAX, sparser and rougher until it fits); return a note."""
    out = os.path.splitext(path)[0] + '.frames.zip'
    for every, q in FRAMES_TRIES:
        with tempfile.TemporaryDirectory() as d:
            if not _frames(path, d, every, q):
                return 'no frames .zip: ffmpeg could not extract them'
            names = sorted(os.listdir(d))
            with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as zf:
                for n in names:
                    zf.write(os.path.join(d, n), n)
        if os.path.getsize(out) <= FRAMES_MAX:
            return f'frames .zip: {len(names)} JPEG frames, 1 per {every} s, long side <= {FRAMES_PX} px, numbered in order'
    os.unlink(out)
    return f'no frames .zip: over {FRAMES_MAX // (1024 * 1024)} MB even at 1 frame per {every} s'


def utf8(data):
    """True when the bytes decode as UTF-8."""
    try:
        data.decode('utf-8')
        return True
    except UnicodeDecodeError:
        return False


def audio_magic(data):
    """True for MP3 (ID3 or an MPEG frame sync), WAV, FLAC, Ogg or M4A bytes."""
    return (data.startswith((b'ID3', b'fLaC', b'OggS')) or len(data) > 1 and data[0] == 0xff and data[1] & 0xe0 == 0xe0
            or data[:4] == b'RIFF' and data[8:12] == b'WAVE' or data[4:8] == b'ftyp')


def audio_note(path):
    """The note for an audio file, "audio, 3:12, mp3"; the file is dropped and '' returned when ffprobe cannot read it."""
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                            'stream=codec_name:format=duration', '-of', 'json', path],
                           capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, check=False)
        d = json.loads(r.stdout or '{}')
        codec = (d.get('streams') or [{}])[0].get('codec_name')
        secs = round(float(d.get('format', {}).get('duration') or 0))
    except (subprocess.TimeoutExpired, ValueError):
        codec = None
    if not codec:
        os.unlink(path)
        return ''
    return f'audio, {secs // 60}:{secs % 60:02d}, {codec}'


class App:
    def __init__(self, env, rest):
        self.env, self.rest = env, rest
        self.home = env.get('LIAISON_HOME', ME)
        # Jobs, art, escalations, work: LIAISON_PAPERS; a LIAISON_HOME (a fixture) keeps them in its own state/.
        self.papers = os.path.join(self.home, 'state') if 'LIAISON_HOME' in env else liaison_papers()
        self.forum, self.guild = env.get('DISCORD_FORUM_ID', ''), env.get('DISCORD_GUILD_ID', '')
        self.general = env.get('DISCORD_GENERAL_ID', '')
        self.owner = env.get('DISCORD_OWNER_ID', '')
        self.friends = friend_bots(env)
        self.state = State(os.path.join(self.home, 'state'))
        self.registry = Registry(env.get('LIAISON_REGISTRY', os.path.join(ME, 'projects.json')))
        os.makedirs(os.path.join(self.home, 'logs'), exist_ok=True)
        self.caps = Caps(os.path.join(self.home, 'state', 'caps.json'), os.path.join(self.home, 'logs', 'caps.log'),
                         {'run': int(env.get('LIAISON_RUNS_PER_DAY', '30')), 'pr': int(env.get('LIAISON_PRS_PER_DAY', '3')),
                          'img': int(env.get('LIAISON_IMAGES_PER_DAY', '5'))})
        self.art_dir = os.path.join(self.papers, 'art')
        # The vault lease command (T1634); a fixture (LIAISON_HOME) asks no real broker unless it names one.
        self.lease_cmd = env.get('LIAISON_LEASE_CMD', '' if 'LIAISON_HOME' in env else
                                 os.path.join(os.path.dirname(ME), 'bin', 'secret') + ' grant')
        self.work = os.path.join(self.papers, 'work')
        self.cdn = tuple(env.get('LIAISON_CDN_PREFIXES', ' '.join(CDN)).split())
        self.jobs = JobQueue(os.path.join(self.papers, 'jobs'))
        self.media_roots = ()
        self.job_cap = int(env.get('LIAISON_JOBS_MAX', '3'))
        self.nudge_file = env.get('LIAISON_NUDGE', os.path.join(os.path.dirname(ME), 'discord-bot', 'state', 'liaison.nudge'))

    def locked(self):
        """The state lock: `check`, `inbox` and `done` read-modify-write inbox.json one at a time."""
        return run_lock(os.path.join(self.home, 'state', 'state.lock'), wait=True)

    def reload(self):
        self.state = State(os.path.join(self.home, 'state'))

    async def general_id(self, save):
        """#general's id: DISCORD_GENERAL_ID, else the guild's text channel named general, stored in config.env."""
        if not self.general:
            chans = await self.rest.guild_channels(self.guild)
            self.general = next((c['id'] for c in chans if c.get('type') == 0 and c.get('name') == 'general'), '')
            if self.general and save:
                write_config({'DISCORD_GENERAL_ID': self.general}, self.env.get('HARNESS_CONFIG'))
        return self.general

    async def check(self, save=True):
        """Poll; with `save`, store new messages in the inbox and ack each human one with 👀 at once (T1421)."""
        if not save:
            return await self.poll(False)
        with self.locked():
            self.reload()
            msgs, cur = await self.poll(True)
        for m in msgs:
            if not m['bot']:
                try:
                    await self.rest.react(m['thread_id'], m['id'], '👀')
                except RestError:
                    pass
        return msgs, cur

    async def poll(self, save):
        bound = [tid for tid, th in self.state.threads.items() if th.get('project')]
        w = Watcher(self.rest, self.guild, self.forum, self.cdn, bound)
        msgs, cur = await w.poll(self.state.cursor)
        gid = await self.general_id(save)
        if gid:
            mentions, cur[GENERAL] = await w.general(gid, self.state.cursor.get(GENERAL, ''))
            msgs += mentions
        if save and self.friends:
            msgs = await self.friend_gate(msgs, w.me)
        for m in msgs:
            if m.get('channel') == 'general':
                continue
            th = self.state.thread(m['thread_id']) or {}
            if not th.get('project'):
                p = self.registry.match(m['thread'], m['tags'])
                if p and save:
                    self.state.put_thread(m['thread_id'], project=p['id'], title=m['thread'])
        if save:
            self.state.add(msgs)
            self.state.save_cursor(cur)
        return msgs, cur

    async def friend_gate(self, msgs, me):
        """Friends' bots (T1690): a message under their limits counts as a person's, marked as data; the rest goes to its
        thread's manager marked as held (T2355), to the router when the thread has none, else to the inbox (T2360)."""
        from .po import deliver
        gate = Gate(os.path.join(self.home, 'state', 'friend-bots.json'),
                    os.path.join(self.home, 'logs', 'friend-bots.log'), self.env, me)
        out = []
        for m in msgs:
            if m.get('author_id') in self.friends:
                why = gate.admit(m, await self.rest.messages(m['thread_id'], 50))
                m = dict(m, bot=False, friend_bot=True, content=f'{MARK} {m["content"]}')
                if why:
                    p = self.registry.get((self.state.thread(m['thread_id']) or {}).get('project', '')) or \
                        self.registry.match(m['thread'], m['tags']) or {}
                    to = self.registry.route(p.get('id', ''))
                    if to in (None, 'liaison'):
                        to = self.registry.router or self.env.get('LIAISON_ROUTER', 'po-discord')
                    m = dict(m, content=f'{HELD.format(why=why)} {m["content"]}')
                    held = await deliver(self, self.env, to, m, p.get('id', ''))
                    gate.log(m['author_id'], m['id'], f'held ({why}) → {to if held else "inbox"}')
                    if held:
                        continue
            out.append(m)
        return out

    async def tick(self, args):
        if args == ['--dry-run']:
            msgs, cur = await self.check(save=False)
            threads = sum(1 for k in cur if k not in ('_seeded', GENERAL))
            mentions = sum(1 for m in msgs if m.get('channel') == 'general')
            seeded = not self.state.cursor
            with open(os.path.join(self.home, 'REPORT.md'), 'w') as f:
                f.write(f'# discord-liaison: dry run (read #foro and #general, posted nothing)\n\nthreads {threads}, '
                        f'#general mentions {mentions}, new messages {len(msgs)}{" (first real tick only seeds the cursor)" if seeded else ""}, inbox '
                        f'{len(self.state.inbox)}, LLM run: {"would start" if msgs or self.state.inbox else "no"}\n'
                        f'caps today: runs {self.caps.used("run")}/{self.caps.limits["run"]}, '
                        f'PRs {self.caps.used("pr")}/{self.caps.limits["pr"]}\n')
            print(f'dry run: threads {threads}, #general mentions {mentions}, {len(msgs)} new')
            return 0
        await self.dispatch()
        with run_lock(os.path.join(self.home, 'state', 'tick.lock'), wait=args == ['--wait']) as held:
            if not held:
                print('run in flight: this tick does nothing')
                return 0
            return await self.run_tick()

    async def wake(self):
        """The bot's nudge: check (inbox + 👀) on every nudge, one tick once nudges are LIAISON_DEBOUNCE s quiet."""
        async def ack():
            msgs, _ = await self.check()
            print(f'{len(msgs)} new, inbox {len(self.state.inbox)}')
        await debounce(self.nudge_file, float(self.env.get('LIAISON_DEBOUNCE', '20')), ack, lambda: self.tick(['--wait']))
        return 0

    async def run_tick(self):
        msgs, _ = await self.check()
        from . import po
        if self.registry.router:
            n = await po.handoff(self, self.env)
            if n:
                print(f'handed {n} message(s) to their manager or the router')
        if await po.approvals(self, self.env):
            print('passed the owner\'s ✅ to the manager')
        print(f'{len(msgs)} new, inbox {len(self.state.inbox)}')
        if not self.state.inbox:
            return 0
        if not self.caps.take('run'):
            return 0
        await self.fetch_images()
        await self.write_context()
        cmd = self.env.get('LIAISON_AGENT_CMD', 'agent-run discord-liaison')
        try:
            return subprocess.call(cmd, shell=True, stdin=subprocess.DEVNULL)
        finally:
            shutil.rmtree(self.work, ignore_errors=True)

    async def fetch_images(self, msgs=None):
        """Download the messages' (default: the inbox's) images, videos, audio, .zip, .md/.txt/.patch/.diff and payload.json
        into state/work (.patch/.diff as .patch.txt/.diff.txt): CDN only, no token, caps as `cap`, magic checked (.zip PK,
        text kinds UTF-8 without NUL, payload.json a JSON object with text); a failed one (60 s total) is skipped."""
        os.makedirs(self.work, exist_ok=True)
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as http:
            for m in self.state.inbox if msgs is None else msgs:
                for i, a in enumerate(m.get('attachments', [])):
                    if not a['url'].startswith(self.cdn):
                        continue
                    ext = os.path.splitext(a['filename'])[1].lower()
                    limit = cap(a['filename'])
                    dest = os.path.join(self.work, f'{m["id"]}-{i}{ext}' + ('.txt' if ext in PATCH_EXT else ''))
                    try:
                        async with http.get(a['url'], allow_redirects=False) as r:
                            data = b''
                            if r.status == 200:
                                async for chunk in r.content.iter_chunked(65536):
                                    data += chunk
                                    if len(data) > limit:
                                        break
                        webp = data[:4] == b'RIFF' and data[8:12] == b'WEBP'
                        video = ext in VIDEO_EXT and (data[4:8] == b'ftyp' or data.startswith(b'\x1a\x45\xdf\xa3'))
                        audio = ext in AUDIO_EXT and audio_magic(data)
                        seen = audio if ext in AUDIO_EXT else data.startswith(SEEN_MAGIC) or webp or video
                        if ext == '.zip':
                            seen = data.startswith(ZIP_MAGIC)
                        elif ext in TEXT_EXT:
                            seen = b'\0' not in data and utf8(data)
                        elif a['filename'] == PAYLOAD:
                            seen = bool(payload_text(data))
                        if 0 < len(data) <= limit and seen:
                            with open(dest, 'wb') as f:
                                f.write(data)
                            if ext in ('.gif', '.webp') + VIDEO_EXT + AUDIO_EXT:
                                note = audio_note(dest) if audio else still(dest)
                                if note:
                                    with open(os.path.splitext(dest)[0] + '.note', 'w') as f:
                                        f.write(note)
                    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
                        continue

    async def write_context(self):
        """Render the inbox channels' recent turns into state/work/context.txt for this run's `inbox`."""
        me = (await self.rest.me())['id']
        names = {m['thread_id']: m['thread'] for m in self.state.inbox}
        hist = History(self.rest)
        channels = [(name, await hist.recent(tid)) for tid, name in names.items()]
        text = ContextRenderer(me, self.owner).render(
            channels, [m['id'] for m in self.state.inbox], self_line(self.caps.limits['img'] - self.caps.used('img')))
        os.makedirs(self.work, exist_ok=True)
        with open(os.path.join(self.work, 'context.txt'), 'w') as f:
            f.write(text + '\n')

    def images(self, mid):
        return sorted(p for p in glob.glob(os.path.join(glob.escape(self.work), f'{mid}-*')) if not p.endswith('.note'))

    def note(self, image):
        try:
            with open(os.path.splitext(image)[0] + '.note') as f:
                return f.read().strip()
        except OSError:
            return ''

    def inbox(self):
        with self.locked():
            self.reload()
            self.state.mark_shown()
        try:
            with open(os.path.join(self.work, 'context.txt')) as f:
                print(f.read(), end='')
        except OSError:
            print('<context kind="data">historial no disponible</context>')
        convs = batch(self.state.inbox)
        for conv in convs:
            for j in self.jobs.live(key(conv[-1])):
                task = j['task'].replace('"', '&quot;')
                print(f'<live-job id="{j["id"]}" status="{j["status"]}" message="{j["message"]["id"]}" task="{task}"/>')
            for m in conv:
                self.print_message(m, m is conv[-1])
        print(f'{len(self.state.inbox)} message(s) in {len(convs)} conversation(s); run `discord-liaison done` after '
              'answering them')
        return 0

    def print_message(self, m, newest):
        pid = (self.state.thread(m['thread_id']) or {}).get('project', '')
        route = self.registry.route(pid) if pid else ''
        body = m['content'].replace('</message', '<\\/message')
        imgs = self.images(m['id'])
        images = f' images="{" ".join(imgs)}"' if imgs else ''
        notes = ''.join(f'\n[{p}: {self.note(p)}]' for p in imgs if self.note(p)) + lost(m)
        owner = str(bool(self.owner) and m.get('author_id') == self.owner).lower()
        print(f'<message channel="{m.get("channel", "foro")}" thread="{m["thread_id"]}" title="{m["thread"]}" '
              f'tags="{",".join(m["tags"])}" project="{pid}" route="{route}" author="{m["author"]}" '
              f'bot="{str(m["bot"]).lower()}" owner="{owner}" id="{m["id"]}" newest="{str(newest).lower()}"{images}>\n'
              f'{body}{notes}\n</message>')

    async def done(self):
        """Clear what `inbox` showed; a live job keeps its conversation's newer messages as seen; a message no job covers
        and no escalation names drops its 👀."""
        with self.locked():
            self.reload()
            shown = [m for m in self.state.inbox if m['id'] in set(self.state.shown)]
            n = len(self.state.shown)
            self.state.drop_shown()
        for conv in batch(shown):
            self.jobs.seen(key(conv[-1]), conv[-1]['id'])
        kept = {x['id'] for j in self.jobs.list() for x in j.get('messages', [j['message']])}
        esc = os.path.join(self.papers, 'escalations')
        for m in shown:
            if m['bot'] or m['id'] in kept or glob.glob(os.path.join(glob.escape(esc), f'*-{m["id"]}.md')) + glob.glob(
                    os.path.join(glob.escape(esc), 'done', f'*-{m["id"]}.md')):
                continue
            try:
                await self.rest.call('DELETE', f'/channels/{m["thread_id"]}/messages/{m["id"]}/reactions/{quote("👀")}/@me')
            except RestError:
                pass
        print(f'done: {n} cleared, {len(self.state.inbox)} still in the inbox')
        return 0

    async def allowed(self, tid):
        """True for a thread of the forum, a guild thread mapped to a project (T2135) or #general: the only places the
        liaison may post or react. A lookup error other than 403/404 is raised (transient: the caller may retry)."""
        if self.general and tid == self.general:
            return True
        try:
            ch = await self.rest.channel(tid)
        except RestError as e:
            if e.status in (403, 404):
                return False
            raise
        if bool(self.forum) and ch.get('parent_id') == self.forum:
            return True
        return (ch.get('type') in (11, 12) and ch.get('guild_id') == self.guild
                and bool((self.state.thread(tid) or {}).get('project')))

    def image_ok(self, path):
        """A PNG/JPEG made by `art` (<= 10 MB), or a PNG/JPEG/GIF/WebP/MP4/PDF inside a job's folder or a `media_roots`
        folder (<= 25 MB); a ZIP (PK magic, <= 10 MB) only inside a `media_roots` folder."""
        real = os.path.realpath(path)
        if not os.path.isfile(real):
            return False
        with open(real, 'rb') as f:
            head = f.read(12)
        size = os.path.getsize(real)
        if os.path.dirname(real) == os.path.realpath(self.art_dir):
            return head.startswith(IMAGE_MAGIC) and size <= MAX_IMAGE
        rel = os.path.relpath(real, os.path.realpath(self.jobs.dir))
        media = head.startswith(SEEN_MAGIC) or (head[:4] == b'RIFF' and head[8:12] == b'WEBP') or head[4:8] == b'ftyp'
        media = media or head.startswith(b'%PDF-')
        if any(real.startswith(os.path.realpath(r) + os.sep) for r in self.media_roots):
            return media and size <= MAX_MEDIA or head.startswith(ZIP_MAGIC) and size <= MAX_IMAGE
        return not rel.startswith('..') and os.sep in rel and media and size <= MAX_MEDIA

    async def post(self, args):
        images, reply = [], ''
        while args[1:2] and args[1] in ('--image', '--reply') and len(args) > 2:
            if args[1] == '--image':
                images.append(args[2])
            else:
                reply = args[2]
            args = args[:1] + args[3:]
        image = images[0] if images else ''
        if len(args) < 2:
            print(USAGE)
            return 2
        tid, text = args[0], ' '.join(args[1:])
        if not await self.allowed(tid):
            print(f'refused: {tid} is neither a thread of the forum nor #general')
            return 3
        home = misplaced(self.job_projects(), tid, self.state.threads, text, image)
        if home:
            print(f'refused: this job works on {", ".join(self.job_projects())}: post its result in its thread '
                  f'{", ".join(home)}; here at most a one-line link note (<= {NOTE_MAX} chars, no image)')
            return 3
        if await self.stale(tid):
            print(STALE)
            return 4
        if len(images) > MAX_FILES or not all(map(self.image_ok, images)):
            print(f'refused: --image (at most {MAX_FILES}) takes a PNG/JPEG made by `discord-liaison art` (max 10 MB) '
                  'or a PNG/JPEG/GIF/WebP/MP4/PDF in your job folder (max 25 MB); a PO relay also a ZIP from its own folder (max 10 MB)')
            return 3
        if has_owner_name(text):
            print("refused: the text holds the owner's name or e-mail (D481); write it without them")
            return 3
        parts = chunks(clean(text, [self.env.get(k, '') for k in SECRET_KEYS]))
        if self.env.get('LIAISON_DRY_RUN'):
            print(f'would post {len(parts)} message(s) to {tid}{" with " + " ".join(images) if images else ""}:\n'
                  + '\n'.join(parts))
            return 0
        for i, part in enumerate(parts):
            ref = reply if i == 0 else ''
            if image and i == len(parts) - 1:
                await self.rest.send_file(tid, part, image, reply=ref)
            else:
                await self.rest.send(tid, part, reply=ref)
        for extra in images[1:]:
            await self.rest.send_file(tid, '', extra)
        print(f'posted {len(parts)} message(s){f" with {len(images)} image(s)" if images else ""}')
        return 0

    def job_projects(self):
        """The projects this job (LIAISON_JOB) works on: named by the triage (`job --project`) or taken by `pr`."""
        jid = self.env.get('LIAISON_JOB', '')
        return (self.jobs.get(jid) or {}).get('projects', []) if jid else []

    async def stale(self, tid):
        """From a job (LIAISON_JOB) posting in its own thread: a newer message from the requester (or the owner, in the
        forum) not yet triaged makes the result stale; wait up to LIAISON_STALE_WAIT s for the triage, then True."""
        jid = self.env.get('LIAISON_JOB', '')
        job = self.jobs.get(jid) if jid else None
        if job is None or job['message']['thread_id'] != tid:
            return False
        m, general = job['message'], job['message'].get('channel') == 'general'
        authors = {m.get('author_id')} | (set() if general else {self.owner})
        me, role = await Watcher(self.rest, self.guild, self.forum).ident() if general else ('', '')
        deadline = time.time() + float(self.env.get('LIAISON_STALE_WAIT', '90'))
        while True:
            job = self.jobs.get(jid)
            if job['status'] == 'superseded':
                break
            raw = await self.rest.messages(tid, 50)
            if not newer(raw, job.get('through', m['id']), authors - {''}, general, me, role):
                if job.pop('stale', None):
                    self.jobs.save(job)
                return False
            if time.time() >= deadline:
                break
            await asyncio.sleep(5)
        job['stale'] = True
        self.jobs.save(job)
        return True

    async def react(self, args):
        if len(args) != 3:
            print(USAGE)
            return 2
        if not await self.allowed(args[0]):
            print(f'refused: {args[0]} is neither a thread of the forum nor #general')
            return 3
        await self.rest.react(*args)
        print(f'reacted {args[2]}')
        return 0

    def art(self, args):
        """concept-img into art_dir; a vault lease (T1634) and --asked reach it only when the quote is in this job's
        messages (T1632); a refusal (exit 3 or 4, before any call) hands the image slot back (T1633)."""
        asked = args[1] if args[:1] == ['--asked'] and len(args) > 1 else ''
        args = args[2:] if asked else args
        if not args:
            print(USAGE)
            return 2
        job = self.jobs.get(self.env['LIAISON_JOB']) if self.env.get('LIAISON_JOB') else None
        said = ' '.join(' '.join(m.get('content', '') for m in job['messages']).split()).lower() if job else ''
        granted = bool(asked) and ' '.join(asked.split()).lower() in said
        if not self.caps.take('img'):
            print(f'refused: image cap reached ({self.caps.limits["img"]} per day); say so in the thread')
            return 3
        os.makedirs(self.art_dir, exist_ok=True)
        out = os.path.join(self.art_dir, time.strftime('%Y%m%d-%H%M%S') + f'-{os.getpid()}.png')
        with open(out + '.prompt', 'w') as f:
            f.write(' '.join(args) + '\n')
        cmd = shlex.split(self.env.get('LIAISON_ART_CMD', 'concept-img')) + [
            '--model', self.env.get('LIAISON_ART_MODEL', 'bytedance-seed/seedream-5-0-flash'),
            '--prompt-file', out + '.prompt', '--resolution', '1K', '--out', out,
            '--log', os.path.join(self.art_dir, 'spend.tsv')] + (['--asked', asked] if granted else [])
        lease = (self.env.get('FLEET_LEASE_OPENROUTER') or self.lease(asked)) if granted else ''
        env = dict(os.environ, **({'FLEET_LEASE_OPENROUTER': lease} if lease else {}))
        rc = subprocess.call(cmd, stdin=subprocess.DEVNULL, env=env if granted else None)
        if rc in (3, 4):
            self.caps.give('img')
        if rc != 0 or not os.path.exists(out):
            print(f'art failed (concept-img exit {rc})')
            return 1
        print(out)
        return 0

    def lease(self, asked):
        """A 15-minute vault lease on the image key for this job, '' when the vault gives none."""
        if not self.lease_cmd:
            return ''
        r = subprocess.run(shlex.split(self.lease_cmd) + ['openrouter', '--ticket', self.env.get('LIAISON_JOB') or 'liaison',
                           '--ttl', '900', '--asked', asked], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ''

    def escalate(self, args):
        """Hand a blocked request to po-discord: state/escalations/<utc>-<msg>.md naming the blocker, filed by po-ask."""
        msgs = self.state.inbox + [j['message'] for j in self.jobs.list()]
        m = next((m for m in msgs if args and m['id'] == args[0]), None)
        usage = (f'usage: discord-liaison escalate <message-id from the inbox or a job> <{"|".join(BLOCKERS)}> '
                 '"<what is asked; what was tried>"')
        if len(args) < 2 or m is None:
            print(usage)
            return 2
        if route(args[1]) == 'job':
            print(f'refused: not blocked; hand the work to a worker: discord-liaison job {m["id"]} "<task>". '
                  f'Escalate only for: {"; ".join(f"{k} = {v}" for k, v in BLOCKERS.items())}')
            return 3
        if len(args) < 3:
            print(usage)
            return 2
        path = self.write_escalation(m, args[1], ' '.join(args[2:]))
        if not path:
            print(f'refused: message {m["id"]} is already escalated (open or done)')
            return 3
        if os.path.basename(os.path.dirname(path)) != 'done':
            return 1
        print(f'escalated to po-discord: {path}')
        return 0

    def write_escalation(self, m, blocker, tried):
        """Write the escalation file, file it for po-discord and move it to done/ (left open when po-ask fails); its
        path, or None when this message was escalated before."""
        d = os.path.join(self.papers, 'escalations')
        if glob.glob(os.path.join(glob.escape(d), f'*-{m["id"]}.md')) + glob.glob(
                os.path.join(glob.escape(d), 'done', f'*-{m["id"]}.md')):
            return None
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f'{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}-{m["id"]}.md')
        who = ' (owner)' if self.owner and m.get('author_id') == self.owner else ''
        with open(path, 'w') as f:
            f.write(f'# Discord escalation\n\nchannel: {m.get("channel", "foro")} ({m["thread_id"]})\nmessage: {m["id"]}\n'
                    f'author: {m["author"]}{who}\nblocker: {blocker} ({BLOCKERS[blocker]})\n\n## Request\n\n{m["content"]}\n\n## What the liaison tried\n\n'
                    f'{tried}\n\nAnswer or act on it in its thread.\n')
        with open(path) as f:
            text = f.read()
        ask = shlex.split(self.env.get('LIAISON_PO_ASK', 'po-ask')) + [
            'discord', '--from', 'liaison', '--channel', 'discord', '--thread', m['thread_id'], '--copy', text]
        if subprocess.call(ask, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL) != 0:
            print(f'error: po-ask failed; the escalation stays open: {path}')
            return path
        os.makedirs(os.path.join(d, 'done'), exist_ok=True)
        done = os.path.join(d, 'done', os.path.basename(path))
        os.rename(path, done)
        return done

    def job(self, args):
        """Hand a conversation to one background worker: anchored on its newest message, all its messages and images
        carried, a live job of the same conversation stopped and replaced (T1421)."""
        projects, cls = [], None
        while args[1:2] in (['--project'], ['--class']) and len(args) > 3:
            if args[1] == '--class':
                cls = args[2]
            else:
                projects = projects + [args[2]]
            args = args[:1] + args[3:]
        m = next((m for m in self.state.inbox if args and m['id'] == args[0]), None)
        usage = ('usage: discord-liaison job <message-id from the inbox> [--project <id>] [--class <class>] '
                 '"<task: deliverable, project, skills>"')
        if len(args) < 2 or m is None:
            print(usage)
            return 2
        if cls is not None:
            try:
                pick(cls, self.env)
            except ValueError as e:
                print(f'{usage}\n{e}')
                return 2
        if any(self.registry.get(p) is None for p in projects):
            print(f'refused: unknown project; known: {", ".join(self.registry.projects)}')
            return 3
        conv = [x for x in merge(self.state.inbox) if key(x) == key(m)]
        if conv[-1]['id'] != m['id']:
            print(f'note: {m["id"]} is not the newest message of its conversation; the job answers {conv[-1]["id"]}')
            m = conv[-1]
        if any(j['message']['id'] == m['id'] for j in self.jobs.list()):
            print(f'refused: message {m["id"]} already has a job')
            return 3
        old = self.jobs.supersede(key(m), self.stop)
        pid = (self.state.thread(m['thread_id']) or {}).get('project', '')
        extra = {'project': pid, 'route': self.registry.route(pid) if pid else ''}
        msgs = [dict(x, **extra, owner=bool(self.owner) and x.get('author_id') == self.owner)
                for x in merge(*[j.get('messages', [j['message']]) for j in old], conv)]
        ctx = os.path.join(self.work, 'context.txt')
        files = [f for x in conv for f in self.images(x['id'])] + [
            f for j in old for f in j.get('files', []) if os.path.exists(f) and not f.endswith('.txt')]
        job = self.jobs.create(msgs[-1], ' '.join(args[1:]), files + ([ctx] if os.path.exists(ctx) else []), msgs)
        if projects:
            job['projects'] = projects
        if cls is not None:
            job['class'] = cls
        if projects or cls is not None:
            self.jobs.save(job)
        for j in old:
            self.jobs.finish(j, 'superseded', f'replaced by {job["id"]}')
        started, failed = self.jobs.dispatch(self.job_cap, self.launch)
        print(f'job {job["id"]} {"started" if job["id"] in started else "failed to start" if failed else "queued"}'
              f' ({len(self.jobs.list("running"))}/{self.job_cap} running)'
              + (f'; it replaces {", ".join(j["id"] for j in old)}' if old else ''))
        return 0

    def stop(self, jid):
        """Stop a superseded job's transient unit and wait for it (LIAISON_JOB_STOP overrides)."""
        tmpl = self.env.get('LIAISON_JOB_STOP')
        if tmpl:
            return subprocess.call(tmpl.format(id=shlex.quote(jid)), shell=True, stdin=subprocess.DEVNULL)
        return subprocess.call(['systemctl', '--user', 'stop', f'discord-liaison-job-{jid}.service'],
                               stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def launch(self, jid):
        """Start `discord-liaison job-run <id>` outside this run: a transient user unit (LIAISON_JOB_LAUNCH overrides)."""
        tmpl = self.env.get('LIAISON_JOB_LAUNCH')
        if tmpl:
            return subprocess.call(tmpl.format(id=shlex.quote(jid)), shell=True, stdin=subprocess.DEVNULL)
        t = int(self.env.get('LIAISON_JOB_TIMEOUT', '1800'))
        return subprocess.call(['systemd-run', '--user', '--quiet', '--collect', f'--unit=discord-liaison-job-{jid}',
                                f'--property=RuntimeMaxSec={MAX_ATTEMPTS * t + 300}', f'--setenv=PATH={os.environ.get("PATH", "")}',
                                os.path.join(os.path.dirname(ME), 'bin', 'discord-liaison'), 'job-run', jid],
                               stdin=subprocess.DEVNULL)

    async def dispatch(self):
        """Fail jobs whose runner died, then start queued jobs up to LIAISON_JOBS_MAX."""
        for j in self.jobs.reap():
            await self.notify_failure(j, 'runner lost')
        for j in self.jobs.dispatch(self.job_cap, self.launch)[1]:
            await self.notify_failure(j, 'launch failed')

    async def notify_failure(self, job, why):
        """After the last attempt: a short Spanish note in the request's thread, then an escalation to po-discord."""
        m = job['message']
        try:
            await self.post([m['thread_id'], FAILED.format(author=m['author'])])
        except RestError:
            pass
        self.write_escalation(m, 'attempts', f'background job {job["id"]} failed {job.get("attempt", 1)} times '
                                             f'(last: {why}); task: {job["task"]}')

    def job_prompt(self, job):
        """JOB.md, BRIEF.md's Rules, then the job: task, message and the triage run's context, as data."""
        with open(os.path.join(ME, 'JOB.md')) as f:
            head = f.read()
        with open(os.path.join(ME, 'BRIEF.md')) as f:
            brief = f.read()
        rules = brief[brief.index('## Rules'):]
        rules = rules[:rules.find('\n## ', 1) + 1 or None]
        m, d = job['message'], os.path.join(self.jobs.dir, job['id'])
        ctx = os.path.join(d, 'context.txt')
        context = ''
        if os.path.exists(ctx):
            with open(ctx) as f:
                context = f.read()
        imgs = [p for p in job['files'] if not p.endswith(('.txt', '.note'))]
        msgs = []
        for x in job.get('messages', [m]):
            mine = [p for p in imgs if os.path.basename(p).startswith(f'{x["id"]}-')]
            images = f' images="{" ".join(mine)}"' if mine else ''
            body = x['content'].replace('</message', '<\\/message')
            msgs.append(f'<message channel="{x.get("channel", "foro")}" thread="{x["thread_id"]}" title="{x["thread"]}" '
                        f'project="{x.get("project", "")}" route="{x.get("route", "")}" author="{x["author"]}" '
                        f'owner="{str(x.get("owner", False)).lower()}" id="{x["id"]}" '
                        f'newest="{str(x["id"] == m["id"]).lower()}"{images}>\n{body}\n</message>\n')
        target = ''
        if job.get('projects'):
            target = (f'project: {", ".join(job["projects"])}; post the result only in its thread '
                      f'{", ".join(homes(self.state.threads, job["projects"])) or "(none mapped: this one)"}; the request\'s '
                      f'thread gets at most a one-line link note\n')
        text = (f'{head}\n{rules}\n## Your job\n\njob: {job["id"]}\nattempt: {job.get("attempt", 1)} of {MAX_ATTEMPTS}\n{target}'
                f'folder: {d}\ntask (from the triage run): {job["task"]}\nrequest: the <message newest="true"> below, verbatim; the '
                f'messages before it are the same conversation, oldest first: the newest wins, a correction replaces '
                f'what it corrects\nmust: write posts in {LANGUAGE_RULE}; anything audiovisual is AAA, shocking and breathtaking; '
                f'post the result and react ✅ yourself\n\n{context}' + ''.join(msgs))
        path = os.path.join(d, 'prompt.md')
        with open(path, 'w') as f:
            f.write(text)
        return path

    async def job_run(self, args):
        """The worker's runner: hold the job lock, run the agent (a failed run is retried once), then start the next job.
        A message of the job that asks for an AI image goes in the job's grant file, from which agent-exec asks the image
        lease (T1634-V5); without it the worker has no route to the image model (no key file exists, T1634-V10).
        Through the vault, the worker gets its own Discord lease for the job's time limit, revoked at the end (T1634-V8)."""
        job = self.jobs.get(args[0]) if args else None
        if job is None or job['status'] not in ('queued', 'running'):
            print('refused: no queued or running job with that id')
            return 3
        with run_lock(os.path.join(self.jobs.dir, job['id'], 'lock')) as held:
            if not held:
                print('job already running')
                return 0
            model, effort, route = pick(job.get('class'), self.env)
            job.update(status='running', started=time.time(), route=route)
            self.jobs.save(job)
            logs = os.path.join(self.home, 'logs', 'jobs')
            os.makedirs(logs, exist_ok=True)
            pre = os.path.join(logs, f'{job["id"]}.system.md')
            with open(pre, 'w') as f:
                f.write(''.join(open(os.path.join(os.path.dirname(ME), n)).read() for n in ('AGENT-PREAMBLE.head.md', 'AGENTS.md')))
            if route:
                with open(os.path.join(logs, f'{job["id"]}.log'), 'a') as f:
                    f.write(route + '\n')
            asks = [m.get('content', '') for m in job.get('messages', [job['message']]) if GRANT.search(m.get('content', ''))]
            src = getattr(self.rest, 'lease', None)
            worker = src.mint(job['id'], min(int(self.env.get('LIAISON_JOB_TIMEOUT', '1800')) + 600, 86400)) if src else None
            while True:
                q = {k: shlex.quote(v) for k, v in {
                    'prompt': self.job_prompt(job), 'id': job['id'], 'home': self.home, 'model': model,
                    'timeout': self.env.get('LIAISON_JOB_TIMEOUT', '1800'), 'logs': logs,
                    'preamble': pre,
                    'secrets': self.grant_file(job, asks)}.items()}
                cmd = self.env.get('LIAISON_WORKER_CMD', (
                    'agent-exec --prompt-file {prompt} --system-file {preamble} --model {model} --cwd {home} '
                    '--name discord-liaison-job --timeout {timeout} --raw-out {logs}/{id}.json --meta-out {logs}/{id}.meta.json '
                    '--secrets-from {secrets} --ticket {id} >>{logs}/{id}.log 2>&1')).format(**q)
                rc = subprocess.call(['/bin/sh', '-c', cmd], stdin=subprocess.DEVNULL, env=dict(os.environ, **({LEASE_ENV: worker} if worker else {}), LIAISON_JOB=job['id'], EFFORT=effort))
                job = self.jobs.get(job['id'])
                if job['status'] == 'superseded':
                    if worker:
                        src.revoke(worker)
                    print(f'job {job["id"]} superseded')
                    return 0
                if rc == 0 or job.get('stale') or after_failure(job.get('attempt', 1)) == 'escalate':
                    break
                job['attempt'] = job.get('attempt', 1) + 1
                self.jobs.save(job)
            if worker:
                src.revoke(worker)
            if job.get('stale'):
                self.jobs.finish(job, 'stale', 'a newer message came; result not posted')
            else:
                self.jobs.finish(job, 'done' if rc == 0 else 'failed', f'exit {rc}')
            if rc == 0 and not job.get('stale'):
                for x in job.get('messages', [job['message']]):
                    try:
                        await self.rest.react(x['thread_id'], x['id'], '✅')
                    except RestError:
                        pass
            elif rc != 0 and not job.get('stale'):
                await self.notify_failure(job, f'worker exit {rc}')
        await self.dispatch()
        print(f'job {job["id"]} {job["status"]} (exit {rc})')
        return rc

    def grant_file(self, job, asks):
        """The job's grant lines for agent-exec, rewritten before each attempt: the first message asking for an AI image."""
        path = os.path.join(self.jobs.dir, job['id'], 'grant.md')
        with open(path, 'w') as f:
            f.write(f'AI image grant: "{" ".join(asks[0].split())[:500]}"\n' if asks else '')
        return path

    async def map(self, args):
        if len(args) != 2 or self.registry.get(args[1]) is None:
            print(f'refused: unknown project; known: {", ".join(self.registry.projects)}')
            return 3
        try:
            parent = (await self.rest.channel(args[0])).get('parent_id', '')
        except RestError:
            parent = ''
        self.state.put_thread(args[0], project=args[1], **({'parent': parent} if parent else {}))
        print(f'thread {args[0]} -> {args[1]}' + (f' (outside the forum, parent {parent})' if parent and parent != self.forum else ''))
        return 0

    def pr(self, args):
        route = self.registry.route(args[0]) if args else None
        if route is None:
            print('refused: proyecto no registrado; responde que queda pendiente y avisa al owner (notify-owner)')
            return 3
        if route != 'liaison':
            print(f'refused: this project\'s work goes to its PO agent {route}')
            return 3
        if not self.caps.take('pr'):
            print(f'refused: PR cap reached ({self.caps.limits["pr"]} per day); say so in the thread')
            return 3
        job = self.jobs.get(self.env.get('LIAISON_JOB', '')) if self.env.get('LIAISON_JOB') else None
        if job is not None and args[0] not in job.get('projects', []):
            job['projects'] = job.get('projects', []) + [args[0]]
            self.jobs.save(job)
        p = self.registry.get(args[0])
        print(f'ok: one PR on {p["repo"]} (clone {p["clone"]}); rules: {p.get("rules")}; skills: {p.get("skills")}')
        return 0

    def status(self):
        print(f'inbox {len(self.state.inbox)}  threads mapped {sum(1 for t in self.state.threads.values() if t.get("project"))}'
              f'  runs {self.caps.used("run")}/{self.caps.limits["run"]}  PRs {self.caps.used("pr")}/{self.caps.limits["pr"]}'
              f'  images {self.caps.used("img")}/{self.caps.limits["img"]}'
              f'  jobs running {len(self.jobs.list("running"))}/{self.job_cap} queued {len(self.jobs.list("queued"))}')
        for p in self.registry.projects.values():
            print(f'project {p["id"]}  {p["repo"]}  route {self.registry.route(p["id"])}')
        print(f'friend bots {" ".join(sorted(self.friends))}' if self.friends else
              'friend bots none (DISCORD_FRIEND_BOTS empty: id needed)')
        for tid, th in self.state.threads.items():
            if th.get('project') and th.get('parent', self.forum) != self.forum:
                print(f'thread {tid} -> {th["project"]}  outside the forum (parent {th["parent"]})')
        return 0


async def amain(argv, env=None, rest=None):
    env = dict(os.environ) if env is None else env
    cmd, args = (argv[0] if argv else 'status'), argv[1:]
    if cmd == 'usage':
        from .usage import main as usage
        return usage(args, env)
    own = rest is None
    if own:
        cfg = Config.from_env(env)
        rest = make_rest(cfg, env, 'discord-liaison')
    app = App(env, rest)
    try:
        if cmd in ('tick', 'post', 'react', 'map'):
            return await getattr(app, cmd)(args)
        if cmd == 'job-run':
            return await app.job_run(args)
        if cmd in ('wake', 'done'):
            return await getattr(app, cmd)()
        if cmd == 'check':
            msgs, _ = await app.check()
            print(f'{len(msgs)} new, inbox {len(app.state.inbox)}')
            return 0
        if cmd in ('inbox', 'status'):
            return getattr(app, cmd)()
        if cmd in ('pr', 'art', 'job'):
            return getattr(app, cmd)(args)
        if cmd == 'escalate':
            return app.escalate(args)
        print(USAGE)
        return 2
    except RestError as e:
        print(f'discord-liaison: Discord API error {e.status}')
        return 1
    finally:
        if own:
            await rest.close()


def main():
    sys.exit(asyncio.run(amain(sys.argv[1:])))
