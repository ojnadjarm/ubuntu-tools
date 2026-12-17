"""T2710: the asker's `<@id>` rides in the po-ask copy line; a relayed reply pings only people who wrote in that thread."""
import io
import os
from contextlib import redirect_stdout

from .test_liaison import Base
from liaison import po  # noqa: E402


class TestAuthorMention(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.env['LIAISON_PO_HOME'] = os.path.join(self.tmp.name, 'agents')
        self.outbox = os.path.join(self.tmp.name, 'agents', 'po-other', 'outbox', 'discord')
        os.makedirs(self.outbox)
        await self.run_cli('map', '400', 'other')

    async def relay(self, body):
        with open(os.path.join(self.outbox, 'r.md'), 'w') as f:
            f.write(f'thread: 400\n{body}')
        with redirect_stdout(io.StringIO()):
            self.assertEqual(await po.amain(['relay'], self.env, self.rest), 0)
        return [m for m in self.fake.messages['400'] if m['author']['id'] == '900'][-1]

    def test_copy_line_carries_the_author_id(self):
        m = {'id': '7', 'thread_id': '400', 'thread': 'x', 'author': 'RyuuKatze', 'author_id': '123', 'content': 'hola'}
        self.assertTrue(po.ask(self.env, 'po-other', m, 'other')[-1].startswith('RyuuKatze (Discord <@123>, '))

    async def test_reply_pings_a_user_who_wrote_in_the_thread(self):
        self.fake.say('400', '123', 'etiquétame')
        m = await self.relay('Listo <@123>, ya está')
        self.assertEqual(m['allowed_mentions'], {'parse': [], 'users': ['123']})

    async def test_strangers_everyone_here_and_roles_never_ping(self):
        self.fake.say('400', '123', 'hola')
        m = await self.relay('<@555> <@!556> @everyone @here <@&951> <@123>')
        self.assertEqual(m['allowed_mentions'], {'parse': [], 'users': ['123']})
        m = await self.relay('<@555> @everyone @here <@&951>')
        self.assertEqual(m['allowed_mentions'], {'parse': []})

    async def test_reply_without_mention_keeps_todays_body(self):
        self.fake.say('400', '123', 'hola')
        m = await self.relay('Listo, ya está')
        self.assertEqual(m['allowed_mentions'], {'parse': []})
