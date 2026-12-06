"""T2355: a friend bot's message held by the loop guard or the rate limit reaches its thread's manager, not the void."""
import json
import os

from liaison.friendbots import HELD, MARK

from .test_liaison import Base


class TestLoopGuardHandoff(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.env.update(DISCORD_OWNER_ID='1', DISCORD_FRIEND_BOTS='77')
        for tid, name in (('410', 'El otro proyecto'), ('420', 'Sin proyecto')):
            self.fake.channels[tid] = {'id': tid, 'type': 11, 'guild_id': '100', 'parent_id': '300', 'owner_id': '2',
                                       'name': name, 'applied_tags': []}
        await self.run_cli('tick')

    def log(self):
        with open(os.path.join(self.tmp.name, 'logs', 'friend-bots.log')) as f:
            return f.read().splitlines()

    def asks(self):
        if not os.path.exists(self.po_log):
            return []
        with open(self.po_log) as f:
            return [line.split('|') for line in f.read().splitlines() if line]

    def stamps(self):
        with open(os.path.join(self.tmp.name, 'state', 'friend-bots.json')) as f:
            return len(json.load(f)['77'])

    def loop(self, tid):
        self.fake.say(tid, '2', 'pregunta de una persona')
        turns = []
        for _ in range(4):
            self.fake.say(tid, '900', 'respuesta nuestra')
            turns.append(self.fake.say(tid, '77', 'réplica del bot', bot=True))
        return turns

    async def test_fourth_loop_turn_is_filed_to_the_manager_with_a_held_note(self):
        turns = self.loop('410')
        await self.run_cli('check')
        self.assertEqual([t in {m['id'] for m in self.state().inbox} for t in turns], [True, True, True, False])
        (ask,) = self.asks()
        self.assertEqual(ask[0], 'other')
        self.assertIn(f'message {turns[3]}): ', ask[-2])
        text = ask[-2].split('): ', 1)[1]
        self.assertTrue(text.startswith(HELD.format(why='loop: 4 turns on our replies with no human between (max 3)')), text)
        self.assertIn(f'{MARK} réplica del bot', text)
        self.assertIn(f'friend-bot 77 message {turns[3]}: held (loop: 4 turns', self.log()[-1])
        self.assertTrue(self.log()[-1].endswith('→ po-other'), self.log()[-1])
        self.assertEqual(self.stamps(), 3)
        self.assertEqual((len(self.fake.sent('410')), self.fake.acks('410', turns[3])), (4, []))

    async def test_over_the_rate_limit_is_filed_to_the_manager_with_a_held_note(self):
        ids = [self.fake.say('410', '77', f'pregunta {i}', bot=True) for i in range(7)]
        await self.run_cli('check')
        self.assertEqual([m['id'] for m in self.state().inbox], ids[:6])
        (ask,) = self.asks()
        self.assertEqual(ask[0], 'other')
        self.assertIn(f'message {ids[6]}): {HELD.format(why="rate: 6 per 10 min")}', ask[-2])
        self.assertEqual([x for x in self.log() if 'held' in x or 'dropped' in x],
                         [f'{self.log()[-1]}'])
        self.assertIn(f'message {ids[6]}: held (rate: 6 per 10 min) → po-other', self.log()[-1])
        self.assertEqual(self.stamps(), 6)

    async def test_no_project_thread_goes_to_the_router_and_logs(self):
        turns = self.loop('420')
        await self.run_cli('check')
        self.assertNotIn(turns[3], {m['id'] for m in self.state().inbox})
        self.assertEqual([a[0] for a in self.asks()], ['discord'])
        self.assertIn(f'message {turns[3]}: held (loop: 4 turns', self.log()[-1])

    async def test_under_limit_friend_bot_and_human_messages_unchanged(self):
        a = self.fake.say('410', '77', 'hola', bot=True)
        h = self.fake.say('410', '2', 'una persona')
        await self.run_cli('check')
        inbox = {m['id']: m for m in self.state().inbox}
        self.assertEqual((inbox[a]['content'], inbox[a]['bot'], inbox[h]['content']), (f'{MARK} hola', False, 'una persona'))
        self.assertEqual(self.asks(), [])
        self.assertEqual(self.log(), [self.log()[0]])
        self.assertIn(f'message {a}: friend (1 in 24 h)', self.log()[0])
