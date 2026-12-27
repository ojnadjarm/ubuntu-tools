"""T2135: a thread mapped to a project outside the forum (a text channel's thread) is read and posted like a forum one."""
import json

from liaison.watch import Watcher

from tests.test_liaison import Base


class BoundThread(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.fake.channels['998'] = {'id': '998', 'type': 0, 'guild_id': '100', 'name': 'juegos'}
        for tid in ('700', '701'):
            self.fake.channels[tid] = {'id': tid, 'type': 11, 'guild_id': '100', 'parent_id': '998', 'name': f'hilo {tid}'}
        self.fake.channels['702'] = {'id': '702', 'type': 11, 'guild_id': '555', 'parent_id': '998', 'name': 'otro server'}
        self.fake.say('700', '2', 'historia vieja')


class TestAllowed(BoundThread):
    async def test_mapped_text_channel_thread_allowed_unmapped_refused(self):
        self.assertEqual((await self.run_cli('map', '700', 'ten'))[0], 0)
        self.assertEqual((await self.run_cli('map', '702', 'ten'))[0], 0)
        rc, _ = await self.run_cli('post', '700', 'hola')
        self.assertEqual((rc, len(self.fake.sent('700'))), (0, 1))
        for tid in ('701', '702', '998'):
            rc, _ = await self.run_cli('post', tid, 'hola')
            self.assertEqual((rc, self.fake.sent(tid)), (3, []), tid)

    async def test_map_and_status_show_it_outside_the_forum(self):
        _, out = await self.run_cli('map', '700', 'ten')
        self.assertIn('outside the forum', out)
        _, out = await self.run_cli('map', '400', 'other')
        self.assertNotIn('outside the forum', out)
        _, out = await self.run_cli('status')
        self.assertIn('thread 700 -> ten  outside the forum (parent 998)', out)
        self.assertNotIn('thread 400', out)


class TestPoll(BoundThread):
    async def test_bound_thread_seeds_then_yields_new_messages(self):
        w = Watcher(self.rest, '100', '300', bound=['700', '701', '702', '404', '400'])
        msgs, cur = await w.poll({})
        self.assertEqual(msgs, [])
        self.assertEqual((cur['700'], cur['701']), (self.fake.messages['700'][-1]['id'], '0'))
        self.assertNotIn('702', cur)
        mid = self.fake.say('700', '2', 'sigue la historia')
        self.fake.say('701', '900', 'mine')
        msgs, cur = await w.poll(cur)
        self.assertEqual([(m['id'], m['thread_id'], m['thread'], m['tags'], m['content']) for m in msgs],
                         [(mid, '700', 'hilo 700', [], 'sigue la historia')])
        self.assertEqual((await w.poll(cur))[0], [])

    async def test_unseen_bound_thread_after_seed_only_seeds(self):
        w = Watcher(self.rest, '100', '300')
        _, cur = await w.poll({})
        w = Watcher(self.rest, '100', '300', bound=['700'])
        msgs, cur = await w.poll(cur)
        self.assertEqual((msgs, cur['700']), ([], self.fake.messages['700'][-1]['id']))

    async def test_tick_polls_threads_from_the_map(self):
        await self.run_cli('tick')
        await self.run_cli('map', '700', 'ten')
        await self.run_cli('tick')
        mid = self.fake.say('700', '2', 'otra parte')
        await self.run_cli('check')
        self.assertEqual([m['id'] for m in self.state().inbox], [mid])
        self.assertEqual(self.fake.acks('700', mid), ['👀'])


class TestBoundChannel(BoundThread):
    async def test_listed_and_mapped_text_channel_is_read_and_posted_to(self):
        with open(self.env['LIAISON_REGISTRY']) as f:
            reg = json.load(f)
        reg['projects'][0]['channels'] = ['998']
        with open(self.env['LIAISON_REGISTRY'], 'w') as f:
            json.dump(reg, f)
        await self.run_cli('map', '998', 'ten')
        await self.run_cli('tick')
        mid = self.fake.say('998', '2', 'abro la puerta')
        await self.run_cli('check')
        self.assertEqual([(m['id'], m['thread'], m['content']) for m in self.state().inbox], [(mid, 'juegos', 'abro la puerta')])
        self.assertEqual((await self.run_cli('post', '998', 'hola'))[0], 0)
        self.assertEqual(len(self.fake.sent('998')), 1)
