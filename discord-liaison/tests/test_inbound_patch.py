"""T2348: .patch/.diff attachments (UTF-8, no NUL, <= 1 MB) reach the PO as po-ask --file, stored as <name>.patch.txt."""
import os
import shlex
import unittest

from liaison import cli, po
from liaison.cli import App
from liaison.watch import Watcher, cap, images, lost

from .test_liaison import Base

MB = 1024 * 1024
ZIP = b'PK\x03\x04\x14\x00' + b'0' * 64
PATCH = b'--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a\n+\xc3\xb1\n'


class TestPatchCap(unittest.TestCase):
    def test_patch_and_diff_one_mb_others_unchanged(self):
        self.assertEqual([cap(n) for n in ('a.patch', 'b.DIFF', 'c.zip', 'd.md', 'e.txt', 'f.png', 'g.mp4', 'h.mp3')],
                         [MB, MB, 10 * MB, MB, MB, 8 * MB, 25 * MB, 25 * MB])
        self.assertEqual(cap('i.rar'), 0)

    def test_images_keeps_patch_and_diff_under_cap(self):
        cdn = 'https://cdn.discordapp.com/'
        m = {'content': 'x', 'attachments': [{'filename': n, 'url': cdn + n, 'size': s} for n, s in
                                             (('a.patch', MB), ('b.diff', 10), ('c.patch', MB + 1))]}
        self.assertEqual([a['filename'] for a in images(m)], ['a.patch', 'b.diff'])


class PatchBase(Base):
    def att(self, name, size=None):
        return {'filename': name, 'size': size or len(self.fake.files.get(name, b'0')), 'url': f'{self.cdn}/{name}'}

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.cdn = str(self.server.make_url('/cdn'))
        self.env['LIAISON_CDN_PREFIXES'] = self.cdn + '/'
        self.fake.files = {'fix.patch': PATCH, 'fix.diff': PATCH, 'nul.patch': b'abc\0def',
                           'latin.patch': 'año'.encode('latin-1'), 'big.patch': b'a' * (MB + 1), 'pack.zip': ZIP,
                           'notes.md': b'# Plan\n', 'todo.txt': b'uno\n', 'a.png': b'\x89PNG\r\n\x1a\n' + b'0' * 64}


class TestPatchWatch(PatchBase):
    async def test_watcher_keeps_patch_and_skips_oversize(self):
        w = Watcher(self.rest, '100', '300', cdn=(self.cdn + '/',))
        _, cur = await w.poll({})
        self.fake.say('400', '2', 'un parche', attachments=[self.att('fix.patch'), self.att('big.patch', size=MB + 1)])
        msgs, _ = await w.poll(cur)
        self.assertEqual([a['filename'] for a in msgs[0]['attachments']], ['fix.patch'])
        self.assertIn('[attachment not delivered: big.patch, 1.0 MB]', lost(msgs[0]))


class TestPatchFetch(PatchBase):
    async def test_good_patch_stored_as_txt_bad_ones_dropped_others_as_before(self):
        names = ['fix.patch', 'fix.diff', 'nul.patch', 'latin.patch', 'big.patch', 'pack.zip', 'notes.md', 'todo.txt',
                 'a.png']
        m = {'id': '77', 'attachments': [self.att(n) for n in names]}
        app = cli.App(self.env, self.rest)
        await app.fetch_images([m])
        kept = {0: '.patch.txt', 1: '.diff.txt', 5: '.zip', 6: '.md', 7: '.txt', 8: '.png'}
        self.assertEqual(app.images('77'), [os.path.join(app.work, f'77-{i}{e}') for i, e in kept.items()])
        for i, e in kept.items():
            with open(os.path.join(app.work, f'77-{i}{e}'), 'rb') as f:
                self.assertEqual(f.read(), self.fake.files[names[i]], names[i])


class TestPatchHandoff(PatchBase):
    async def handoff(self, refuse):
        log = os.path.join(self.tmp.name, 'ask.log')
        script = (f'printf "%s|" "$@" >> {log}; echo "#END" >> {log}; '
                  + ('for a; do case "$a" in *.patch.txt) exit 2 ;; esac; done; ' if refuse else '') + 'exit 0')
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(script)} fake'
        await self.run_cli('tick')
        self.fake.say('400', '2', 'mi parche', attachments=[self.att('a.png'), self.att('fix.patch'),
                                                            self.att('fix.diff'), self.att('todo.txt')])
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        with open(log) as f:
            return f.read().split('#END\n')[:-1]

    async def test_patch_and_diff_ride_file(self):
        lines = await self.handoff(refuse=False)
        self.assertEqual(len(lines), 1)
        args = lines[0].split('|')
        for ext, flag in (('-0.png', '--image'), ('-1.patch.txt', '--file'), ('-2.diff.txt', '--file'),
                          ('-3.txt', '--file')):
            i = next(i for i, a in enumerate(args) if a.endswith(ext))
            self.assertEqual(args[i - 1], flag, ext)
        self.assertNotIn('not passed', lines[0])

    async def test_refused_patch_is_filed_again_with_a_note(self):
        first, second = await self.handoff(refuse=True)
        self.assertIn('-1.patch.txt|', first)
        self.assertIn('-0.png|', second)
        self.assertNotIn('--file', second)
        self.assertIn('[file fix.patch not passed: po-ask refused it]', second)
        self.assertIn('[file fix.diff not passed: po-ask refused it]', second)
