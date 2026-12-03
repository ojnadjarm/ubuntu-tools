"""T2278: a bot's payload_json uploaded as a payload.json attachment reaches the PO as the message's text."""
import json
import os
import shlex

from liaison import po
from liaison.cli import App
from liaison.friendbots import MARK

from .test_liaison import Base

MB = 1024 * 1024
ZIP = b'PK\x03\x04\x14\x00' + b'0' * 64
PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64
GOOD = json.dumps({'content': 'Hola, soy el bot de Ana', 'embeds': [
    {'title': 'Plano', 'description': 'Muralla norte'}, {'description': 'Torre'}, {'color': 5}]}).encode()


class TestPayloadJson(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.cdn = str(self.server.make_url('/cdn'))
        self.env['LIAISON_CDN_PREFIXES'] = self.cdn + '/'
        self.log = os.path.join(self.tmp.name, 'ask.log')
        script = f'printf "%s|" "$@" >> {self.log}; echo "#END" >> {self.log}'
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(script)} fake'
        self.fake.files = {'a.png': PNG, 'pack.zip': ZIP}
        await self.run_cli('tick')

    def att(self, name, data=None, size=None):
        if data is not None:
            self.fake.files[name if name != 'payload.json' else f'p{len(self.fake.files)}'] = data
        key = name if name != 'payload.json' or data is None else f'p{len(self.fake.files) - 1}'
        return {'filename': name, 'size': size or len(self.fake.files.get(key, b'0')), 'url': f'{self.cdn}/{key}'}

    async def handoff(self, text, *atts, uid='2', bot=False):
        self.fake.say('400', uid, text, bot=bot, attachments=list(atts))
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        with open(self.log) as f:
            return [line.split('|')[:-1] for line in f.read().split('#END\n')[:-1]]

    async def test_empty_message_takes_payload_content_and_embed_lines(self):
        (cmd,) = await self.handoff('', self.att('payload.json', GOOD))
        self.assertTrue(cmd[-1].endswith(': Hola, soy el bot de Ana\nPlano\nMuralla norte\nTorre'), cmd[-1])
        self.assertNotIn('attachment not delivered', cmd[-1])
        self.assertFalse([a for a in cmd if a.endswith('.json')])

    async def test_bad_payloads_are_filed_as_today_with_the_note(self):
        for data, size in ((b'{"content": ', None), (b'["hola"]', None), (b'{"content": "", "embeds": 3}', None),
                           (json.dumps({'content': 'x' * 100}).encode(), MB + 1), ('{"content": "año"}'.encode('latin-1'), None)):
            os.path.exists(self.log) and os.unlink(self.log)
            (cmd,) = await self.handoff('', self.att('payload.json', data, size))
            self.assertIn('[attachment not delivered: payload.json, ', cmd[-1], data)
            self.assertFalse([a for a in cmd if a.endswith('.json')])

    async def test_own_text_wins_and_payload_is_ignored_silently(self):
        (cmd,) = await self.handoff('mi texto', self.att('payload.json', GOOD))
        self.assertTrue(cmd[-1].endswith(': mi texto'), cmd[-1])

    async def test_other_attachments_on_the_same_message_unchanged(self):
        (cmd,) = await self.handoff('', self.att('a.png'), self.att('payload.json', GOOD), self.att('pack.zip'),
                                    self.att('big.zip', size=11 * MB))
        self.assertEqual([cmd[i] for i, a in enumerate(cmd) if a in ('--image', '--file')], ['--image', '--file'])
        self.assertTrue(cmd[-1].endswith(': Hola, soy el bot de Ana\nPlano\nMuralla norte\nTorre'
                                         '\n[attachment not delivered: big.zip, 11.0 MB]'), cmd[-1])

    async def test_friend_bot_payload_stays_data_never_owner(self):
        self.env.update(DISCORD_OWNER_ID='1', DISCORD_FRIEND_BOTS='77')
        (cmd,) = await self.handoff('', self.att('payload.json', GOOD), uid='77', bot=True)
        self.assertNotIn('--owner', cmd)
        self.assertIn(f'{MARK} Hola, soy el bot de Ana\nPlano', cmd[-1])
