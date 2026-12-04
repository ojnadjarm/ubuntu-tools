"""T2312: a Discord message's full text (up to 6000 characters) reaches the filed request; only a longer one is cut."""
import json
import os
import shlex

from liaison import po
from liaison.cli import App

from .test_liaison import Base


class TestFullText(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.cdn = str(self.server.make_url('/cdn'))
        self.env['LIAISON_CDN_PREFIXES'] = self.cdn + '/'
        self.log = os.path.join(self.tmp.name, 'ask.log')
        script = f'printf "%s|" "$@" >> {self.log}; echo "#END" >> {self.log}'
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(script)} fake'
        await self.run_cli('tick')

    async def handoff(self, text, *atts):
        self.fake.say('400', '2', text, attachments=list(atts))
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        with open(self.log) as f:
            return [line.split('|')[:-1] for line in f.read().split('#END\n')[:-1]]

    async def test_a_4000_char_message_is_filed_whole(self):
        text = 'spec ' + 'a' * 3990 + ' FIN'
        (cmd,) = await self.handoff(text)
        self.assertTrue(cmd[-1].endswith(': ' + text), cmd[-1][-200:])
        self.assertNotIn('[message cut at', cmd[-1])

    async def test_a_6000_char_payload_json_text_is_filed_whole(self):
        text = 'plano ' + 'b' * 5990 + ' FIN'
        self.fake.files = {'p0': json.dumps({'content': text}).encode()}
        (cmd,) = await self.handoff('', {'filename': 'payload.json', 'size': len(self.fake.files['p0']),
                                         'url': f'{self.cdn}/p0'})
        self.assertTrue(cmd[-1].endswith(': ' + text), cmd[-1][-200:])
        self.assertNotIn('[message cut at', cmd[-1])

    async def test_a_text_over_6000_chars_keeps_the_cut_note(self):
        (cmd,) = await self.handoff('c' * 6500)
        self.assertIn(': ' + 'c' * 6000 + '\n[message cut at 6000 of 6500 characters]', cmd[-1])
        self.assertNotIn('c' * 6001, cmd[-1])
