"""Read-only polls: new messages in the forum's active threads and mapped threads, and #general messages that mention the bot."""
import json
import os
import re

from discordbot.rest import RestError

CDN = ('https://cdn.discordapp.com/', 'https://media.discordapp.net/')
IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp', '.gif')
VIDEO_EXT = ('.mp4', '.mov', '.webm')
AUDIO_EXT = ('.mp3', '.wav', '.flac', '.ogg', '.m4a')
TEXT_EXT, FILE_EXT, PATCH_EXT = ('.md', '.txt', '.patch', '.diff', '.csv', '.tsv', '.json'), ('.zip', '.md', '.txt'), ('.patch', '.diff', '.csv', '.tsv', '.json')
PAYLOAD = 'payload.json'
MAX_ZIP, MAX_DOC = 10 * 1024 * 1024, 1024 * 1024
MAX_ATTACHMENT, MAX_VIDEO, MAX_ATTACHMENTS, MAX_TEXT = 8 * 1024 * 1024, 25 * 1024 * 1024, 4, 6000
TYPED = re.compile(r'(?<![\w@./:`>-])@agents?\b(?![@.]\w)', re.IGNORECASE)


def addressed(m, me, role):
    """True when a #general message is for the bot: a mention of it or its role, a reply to it, or a typed @agent(s) outside quotes."""
    return (me in {u.get('id') for u in m.get('mentions', [])}
            or bool(role) and role in m.get('mention_roles', [])
            or ((m.get('referenced_message') or {}).get('author') or {}).get('id') == me
            or any(TYPED.search(line) for line in m.get('content', '').splitlines() if not line.startswith('>')))


def cap(name):
    """The download cap for an attachment's extension (image, video, audio, .zip, .md/.txt/.patch/.diff/.csv/.tsv/.json) or payload.json; 0 for any other."""
    ext = os.path.splitext(name)[1].lower()
    return (MAX_DOC if name == PAYLOAD else MAX_ATTACHMENT if ext in IMAGE_EXT else MAX_VIDEO if ext in VIDEO_EXT + AUDIO_EXT else MAX_ZIP if ext == '.zip'
            else MAX_DOC if ext in TEXT_EXT else 0)


def images(m, cdn=CDN):
    """The message's image, video, audio, .zip, .md/.txt/.patch/.diff/.csv/.tsv/.json and (text empty) payload.json attachments worth downloading:
    Discord CDN, images <= 8 MB, videos and audio <= 25 MB, .zip <= 10 MB, .md/.txt/.patch/.diff/.csv/.tsv/.json/payload.json <= 1 MB, at most 4."""
    out = [{'filename': a['filename'], 'url': a['url'], 'size': a.get('size', 0)} for a in m.get('attachments', [])
           if a.get('url', '').startswith(tuple(cdn)) and 0 < cap(a.get('filename', '')) >= a.get('size', 0)
           and not (a['filename'] == PAYLOAD and m.get('content', '').strip())]
    return out[:MAX_ATTACHMENTS]


def entry(m, text, cdn=CDN):
    """The message's text (cut to MAX_TEXT, 6000: Discord's largest message) and images, plus `skipped` attachments
    (not a payload.json beside own text) and the `cut` full length when any."""
    kept = images(m, cdn)
    out = {'content': text[:MAX_TEXT], 'attachments': kept}
    urls = {a['url'] for a in kept}
    skipped = [{'filename': a.get('filename', '?'), 'size': a.get('size', 0)}
               for a in m.get('attachments', []) if a.get('url') not in urls
               and not (a.get('filename') == PAYLOAD and m.get('content', '').strip())]
    if skipped:
        out['skipped'] = skipped
    if len(text) > MAX_TEXT:
        out['cut'] = len(text)
    return out


def payload_text(data):
    """The text a payload_json upload carries: its `content`, then each embed's title and description, one per line;
    '' for invalid UTF-8 or JSON, a non-object or no text. Parsed as data only."""
    try:
        d = json.loads(data.decode('utf-8'))
    except (ValueError, RecursionError):
        return ''
    if not isinstance(d, dict):
        return ''
    embeds = d.get('embeds') if isinstance(d.get('embeds'), list) else []
    parts = [d.get('content')] + [e.get(k) for e in embeds if isinstance(e, dict) for k in ('title', 'description')]
    return '\n'.join(p.strip() for p in parts if isinstance(p, str) and p.strip())


def unpack(m, paths):
    """`m` with its downloaded payload.json's text appended to its content (cut to MAX_TEXT, 6000), or the payload.json as
    skipped when none was downloaded; and `paths` without the payload file."""
    i = next((i for i, a in enumerate(m.get('attachments', [])) if a['filename'] == PAYLOAD), None)
    if i is None:
        return m, paths
    path = next((p for p in paths if os.path.basename(p).startswith(f'{m["id"]}-{i}.')), None)
    if path is None:
        a = m['attachments'][i]
        return dict(m, skipped=m.get('skipped', []) + [{'filename': PAYLOAD, 'size': a.get('size', 0)}]), paths
    with open(path, 'rb') as f:
        full = m['content'] + payload_text(f.read())
    out = dict(m, content=full[:MAX_TEXT])
    if len(full) > MAX_TEXT:
        out['cut'] = len(full)
    return out, [p for p in paths if p != path]


def lost(m):
    """Note lines for what the manager did not get: skipped attachments and a text over MAX_TEXT."""
    notes = [f'\n[attachment not delivered: {a["filename"]}, {a["size"] / 1024 / 1024:.1f} MB]' for a in m.get('skipped', [])]
    if m.get('cut'):
        notes.append(f'\n[message cut at {MAX_TEXT} of {m["cut"]} characters]')
    return ''.join(notes)


class Watcher:
    def __init__(self, rest, guild_id, forum_id, cdn=CDN, bound=(), channels=()):
        self.rest, self.guild_id, self.forum_id, self.cdn, self.bound, self.channels = rest, guild_id, forum_id, cdn, bound, channels
        self.me, self.role = '', None

    async def ident(self):
        """The bot's user id and its managed role id."""
        if not self.me:
            self.me = (await self.rest.me())['id']
        if self.role is None:
            roles = await self.rest.call('GET', f'/guilds/{self.guild_id}/roles')
            self.role = next((r['id'] for r in roles if (r.get('tags') or {}).get('bot_id') == self.me), '')
        return self.me, self.role

    async def threads(self):
        act = await self.rest.call('GET', f'/guilds/{self.guild_id}/threads/active')
        return [t for t in act.get('threads', []) if t.get('parent_id') == self.forum_id]

    async def outside(self, seen):
        """The `bound` (mapped) threads (T2135) and listed text channels (T3135) of the guild outside the forum; a 403/404 one is skipped."""
        out = []
        for tid in self.bound:
            if tid in seen:
                continue
            try:
                t = await self.rest.channel(tid)
            except RestError as e:
                if e.status in (403, 404):
                    continue
                raise
            if (t.get('type') in (11, 12) or tid in self.channels) and t.get('guild_id') == self.guild_id and t.get('parent_id') != self.forum_id:
                out.append(t)
        return out

    async def poll(self, cursor):
        """Return (messages, cursor); an empty cursor only seeds it, so old history never wakes the LLM."""
        if not self.me:
            self.me = (await self.rest.me())['id']
        names = {t['id']: t['name'] for t in (await self.rest.channel(self.forum_id)).get('available_tags', [])}
        seed, cur, out = not cursor, dict(cursor, _seeded='1'), []
        forum = await self.threads()
        bound = await self.outside({t['id'] for t in forum})
        for t in forum + bound:
            tid, last = t['id'], cursor.get(t['id'], '0')
            # A mapped thread seen for the first time only seeds: its history predates the map.
            quiet = seed or (t in bound and tid not in cursor)
            if tid in cursor and int(t.get('last_message_id') or int(last) + 1) <= int(last):
                continue
            params = {'limit': '50'} if last == '0' else {'limit': '50', 'after': last}
            try:
                msgs = await self.rest.call('GET', f'/channels/{tid}/messages', params=params)
            except RestError as e:
                if t not in bound or e.status not in (403, 404):
                    raise
                continue
            for m in sorted((m for m in msgs if int(m['id']) > int(last)), key=lambda m: int(m['id'])):
                cur[tid] = m['id']
                a = m.get('author', {})
                if quiet or a.get('id') == self.me:
                    continue
                out.append({'id': m['id'], 'thread_id': tid, 'thread': t.get('name', ''),
                            'tags': [names[i] for i in t.get('applied_tags', []) if i in names],
                            'author': a.get('global_name') or a.get('username', '?'), 'author_id': a.get('id', ''),
                            'bot': bool(a.get('bot')), **entry(m, m.get('content', ''), self.cdn)})
            cur.setdefault(tid, '0')
        return out, cur

    async def general(self, channel_id, last):
        """Return (mentions, cursor): messages after `last` addressed to the bot (`addressed`); no `last` only seeds."""
        await self.ident()
        if not last:
            latest = await self.rest.call('GET', f'/channels/{channel_id}/messages', params={'limit': '1'})
            return [], latest[0]['id'] if latest else '0'
        msgs = await self.rest.call('GET', f'/channels/{channel_id}/messages', params={'limit': '50', 'after': last})
        out = []
        for m in sorted((m for m in msgs if int(m['id']) > int(last)), key=lambda m: int(m['id'])):
            last, a = m['id'], m.get('author', {})
            if a.get('id') == self.me or not addressed(m, self.me, self.role):
                continue
            text = m.get('content', '').replace(f'<@{self.me}>', '@agents').replace(f'<@!{self.me}>', '@agents')
            if self.role:
                text = text.replace(f'<@&{self.role}>', '@agents')
            out.append({'id': m['id'], 'channel': 'general', 'thread_id': channel_id, 'thread': '#general', 'tags': [],
                        'author': a.get('global_name') or a.get('username', '?'), 'author_id': a.get('id', ''),
                        'bot': bool(a.get('bot')), **entry(m, text, self.cdn)})
        return out, last
