"""Discord REST adapter: the few endpoints the bot and runner use, with 429 retry."""
import asyncio
import json as jsonlib
import os
from urllib.parse import quote

import aiohttp


class RestError(Exception):
    def __init__(self, status, body):
        super().__init__(f'discord rest {status}')
        self.status, self.body = status, body


class Rest:
    def __init__(self, base, token, proxy='', lease=None):
        self.base, self.proxy, self.lease = base.rstrip('/'), proxy or None, lease
        self._headers = {'User-Agent': 'DiscordBot (agents, 1.0)'}
        if token:
            self._headers['Authorization'] = f'Bot {token}'
        self._session = None

    def url(self, path):
        """The full URL for an API path: Discord itself, or the vault broker when a lease source is set."""
        return (self.lease.base(self.base) if self.lease else self.base) + path

    async def close(self):
        if self._session:
            await self._session.close()

    async def call(self, method, path, json=None, params=None, form=None):
        """One request with 429 retry; `form` is a callable that builds a fresh FormData per attempt."""
        if self._session is None:
            self._session = aiohttp.ClientSession(headers=self._headers)
        for _ in range(5):
            async with self._session.request(method, self.url(path), json=json, params=params,
                                             data=form() if form else None, proxy=self.proxy) as r:
                try:
                    body = await r.json(content_type=None) if r.status != 204 else None
                except ValueError:
                    raise RestError(r.status, None)
                if r.status == 429:
                    await asyncio.sleep(float(body.get('retry_after', 1)))
                    continue
                if r.status >= 400:
                    raise RestError(r.status, body)
                return body
        raise RestError(429, None)

    async def my_guilds(self):
        return await self.call('GET', '/users/@me/guilds')

    async def me(self):
        return await self.call('GET', '/users/@me')

    async def set_avatar(self, data_uri):
        return await self.call('PATCH', '/users/@me', json={'avatar': data_uri})

    async def guild(self, gid):
        return await self.call('GET', f'/guilds/{gid}')

    async def guild_channels(self, gid):
        return await self.call('GET', f'/guilds/{gid}/channels')

    async def channel(self, cid):
        return await self.call('GET', f'/channels/{cid}')

    async def edit_channel(self, cid, **fields):
        return await self.call('PATCH', f'/channels/{cid}', json=fields)

    async def messages(self, cid, limit=20):
        return await self.call('GET', f'/channels/{cid}/messages', params={'limit': str(limit)})

    @staticmethod
    def _body(content, reply, users=()):
        body = {'content': content, 'allowed_mentions': {'parse': []}}
        if users:
            body['allowed_mentions']['users'] = list(users)[:100]
        if reply:
            body['message_reference'] = {'message_id': reply, 'fail_if_not_exists': False}
        return body

    async def send(self, cid, content, reply='', users=()):
        return await self.call('POST', f'/channels/{cid}/messages', json=self._body(content, reply, users))

    async def send_file(self, cid, content, path, reply='', users=()):
        """One message with one file attachment (multipart upload), mentions disabled but `users`; `reply` = message id to answer."""
        def form():
            f = aiohttp.FormData()
            f.add_field('payload_json', jsonlib.dumps(self._body(content, reply, users)),
                        content_type='application/json')
            f.add_field('files[0]', open(path, 'rb').read(), filename=os.path.basename(path))
            return f
        return await self.call('POST', f'/channels/{cid}/messages', form=form)

    async def react(self, cid, mid, emoji):
        return await self.call('PUT', f'/channels/{cid}/messages/{mid}/reactions/{quote(emoji)}/@me')

    async def create_post(self, forum_id, name, content, tag_ids):
        return await self.call('POST', f'/channels/{forum_id}/threads', json={
            'name': name, 'applied_tags': list(tag_ids),
            'message': {'content': content, 'allowed_mentions': {'parse': []}}})

    async def audit_log(self, gid, action_type, limit=50):
        return await self.call('GET', f'/guilds/{gid}/audit-logs',
                               params={'action_type': str(action_type), 'limit': str(limit)})

    async def reactors(self, cid, mid, emoji):
        return await self.call('GET', f'/channels/{cid}/messages/{mid}/reactions/{quote(emoji)}',
                               params={'limit': '100'})

    async def leave_guild(self, gid):
        return await self.call('DELETE', f'/users/@me/guilds/{gid}')
