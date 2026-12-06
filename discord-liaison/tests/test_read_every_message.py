"""T2360: no forum message is dropped unread; a manager's emoji-only reply is a reaction, not a post."""
import io
import os
from contextlib import redirect_stdout

from liaison import po
from liaison.friendbots import HELD

from .test_liaison import Base


class TestHeldGoesToRouter(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.env.update(DISCORD_OWNER_ID='1', DISCORD_FRIEND_BOTS='77')
        self.fake.channels['420'] = {'id': '420', 'type': 11, 'guild_id': '100', 'parent_id': '300', 'owner_id': '2',
                                     'name': 'Sin proyecto', 'applied_tags': []}
        await self.run_cli('tick')

    def log(self):
        with open(os.path.join(self.tmp.name, 'logs', 'friend-bots.log')) as f:
            return f.read().splitlines()

    def asks(self):
        with open(self.po_log) as f:
            return [line.split('|') for line in f.read().splitlines() if line]

    async def test_held_message_in_a_thread_with_no_manager_goes_to_the_router(self):
        ids = [self.fake.say('420', '77', f'pregunta {i}', bot=True) for i in range(7)]
        await self.run_cli('check')
        (ask,) = self.asks()
        self.assertEqual(ask[0], 'discord')
        self.assertIn(f'message {ids[6]}): {HELD.format(why="rate: 6 per 10 min")}', ask[-2])
        self.assertIn(f'message {ids[6]}: held (rate: 6 per 10 min) → po-discord', self.log()[-1])
        self.assertFalse([x for x in self.log() if 'dropped' in x])

    async def test_a_failed_handoff_keeps_the_held_message_in_the_inbox(self):
        ids = [self.fake.say('420', '77', f'pregunta {i}', bot=True) for i in range(7)]
        await self.run_cli('check', env={'LIAISON_PO_ASK': 'false'})
        inbox = {m['id']: m for m in self.state().inbox}
        self.assertIn(HELD.format(why='rate: 6 per 10 min'), inbox[ids[6]]['content'])
        self.assertIn(f'message {ids[6]}: held (rate: 6 per 10 min) → inbox', self.log()[-1])
        self.assertFalse([x for x in self.log() if 'dropped' in x])


class TestEmojiAck(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.env['LIAISON_PO_HOME'] = os.path.join(self.tmp.name, 'agents')
        self.env['LIAISON_PO_ASK'] = 'true'
        self.outbox = os.path.join(self.tmp.name, 'agents', 'po-other', 'outbox', 'discord')
        os.makedirs(self.outbox)
        await self.run_cli('map', '400', 'other')
        await self.run_cli('map', '450', 'ten')
        await self.run_cli('tick')

    async def relay(self, **files):
        for name, body in files.items():
            with open(os.path.join(self.outbox, name + '.md'), 'w') as f:
                f.write(body)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(await po.amain(['relay'], self.env, self.rest), 0)

    async def test_emoji_only_reply_reacts_on_the_newest_foreign_message_and_posts_nothing(self):
        old = self.fake.say('400', '2', 'gracias!')
        new = self.fake.say('400', '2', 'todo bien')
        self.fake.say('400', '900', 'nuestra respuesta')
        await self.relay(a='thread: 400\n✅\n', b='thread: 400\n 👍 ')
        self.assertEqual(self.fake.sent('400'), ['nuestra respuesta'])
        self.assertEqual((self.fake.acks('400', new), self.fake.acks('400', old)), (['✅', '👍'], []))
        self.assertEqual(sorted(os.listdir(os.path.join(self.outbox, 'sent'))), ['a.md', 'b.md'])

    async def test_emoji_ack_in_a_foreign_thread_is_refused_with_its_why(self):
        m = self.fake.say('450', '2', 'hola')
        await self.relay(a='thread: 450\n🙌')
        self.assertEqual(self.fake.acks('450', m), [])
        with open(os.path.join(self.outbox, 'refused', 'a.md.why')) as f:
            self.assertEqual(f.read(), 'thread 450 is not a thread of a project po-other manages\n')

    async def test_emoji_ack_outside_the_forum_is_refused(self):
        self.fake.channels['460'] = {'id': '460', 'type': 0, 'guild_id': '100', 'name': 'otro'}
        self.fake.say('460', '2', 'hola')
        await self.run_cli('map', '460', 'other')
        m = self.fake.messages['460'][-1]['id']
        await self.relay(a='thread: 460\n👀')
        self.assertEqual(self.fake.acks('460', m), [])
        self.assertTrue(os.path.exists(os.path.join(self.outbox, 'refused', 'a.md.why')))

    async def test_text_with_an_emoji_or_an_image_line_is_still_a_post(self):
        self.fake.say('400', '2', 'hola')
        img = os.path.join(self.tmp.name, 'agents', 'po-other', 'x.png')
        with open(img, 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n' + b'0' * 64)
        await self.relay(a='thread: 400\nListo ✅', b=f'thread: 400\nimage: {img}\n✅')
        self.assertEqual(sorted(self.fake.sent('400')), ['Listo ✅', '✅'])
