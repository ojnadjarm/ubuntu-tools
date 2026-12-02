"""T2243: .zip (PK magic, <= 10 MB) and .md/.txt (UTF-8, no NUL, <= 1 MB) attachments reach the PO as po-ask --file."""
import os
import shlex
import unittest

from liaison import cli, po
from liaison.cli import App
from liaison.watch import Watcher, cap, lost

from .test_liaison import Base

MB = 1024 * 1024
ZIP = b'PK\x03\x04\x14\x00' + b'0' * 64


class TestFileCap(unittest.TestCase):
    def test_zip_ten_mb_text_one_mb(self):
        self.assertEqual([cap(n) for n in ('a.zip', 'b.ZIP', 'c.md', 'd.txt')], [10 * MB, 10 * MB, MB, MB])
        self.assertEqual(cap('e.rar'), 0)


class FileBase(Base):
    def att(self, name, size=None):
        return {'filename': name, 'size': size or len(self.fake.files.get(name, b'0')), 'url': f'{self.cdn}/{name}'}

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.cdn = str(self.server.make_url('/cdn'))
        self.env['LIAISON_CDN_PREFIXES'] = self.cdn + '/'
        self.fake.files = {'pack.zip': ZIP, 'notes.md': '# Plan\nañadir sprites\n'.encode(), 'todo.txt': b'uno\ndos\n',
                           'fake.zip': b'TOKEN=abc' * 8, 'nul.txt': b'abc\0def', 'latin.txt': 'año'.encode('latin-1'),
                           'big.zip': ZIP + b'0' * (10 * MB), 'big.txt': b'a' * (MB + 1),
                           'a.png': b'\x89PNG\r\n\x1a\n' + b'0' * 64}


class TestFileWatch(FileBase):
    async def test_watcher_keeps_zip_and_text_and_skips_oversize(self):
        w = Watcher(self.rest, '100', '300', cdn=(self.cdn + '/',))
        _, cur = await w.poll({})
        self.fake.say('400', '2', 'los zips', attachments=[
            self.att('pack.zip', size=7 * MB), self.att('notes.md'), self.att('big.zip', size=10 * MB + 1),
            self.att('big.txt', size=MB + 1)])
        msgs, _ = await w.poll(cur)
        self.assertEqual([a['filename'] for a in msgs[0]['attachments']], ['pack.zip', 'notes.md'])
        self.assertIn('[attachment not delivered: big.zip, 10.0 MB]', lost(msgs[0]))
        self.assertIn('[attachment not delivered: big.txt, 1.0 MB]', lost(msgs[0]))


class TestFileFetch(FileBase):
    async def test_good_files_kept_as_is_and_bad_ones_dropped(self):
        names = ['pack.zip', 'notes.md', 'todo.txt', 'fake.zip', 'nul.txt', 'latin.txt', 'big.zip', 'big.txt']
        m = {'id': '77', 'attachments': [self.att(n) for n in names]}
        app = cli.App(self.env, self.rest)
        await app.fetch_images([m])
        exts = ['.zip', '.md', '.txt']
        self.assertEqual(app.images('77'), [os.path.join(app.work, f'77-{i}{e}') for i, e in enumerate(exts)])
        for i, n in enumerate(names[:3]):
            with open(os.path.join(app.work, f'77-{i}{exts[i]}'), 'rb') as f:
                self.assertEqual(f.read(), self.fake.files[n], n)
        self.assertEqual([app.note(p) for p in app.images('77')], ['', '', ''])


class TestFileHandoff(FileBase):
    async def handoff(self, refuse):
        log = os.path.join(self.tmp.name, 'ask.log')
        script = (f'printf "%s|" "$@" >> {log}; echo "#END" >> {log}; '
                  + ('for a; do case "$a" in *.zip) exit 2 ;; esac; done; ' if refuse else '') + 'exit 0')
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(script)} fake'
        await self.run_cli('tick')
        self.fake.say('400', '2', 'mi paquete', attachments=[self.att('a.png'), self.att('pack.zip'),
                                                             self.att('notes.md'), self.att('todo.txt')])
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        with open(log) as f:
            return f.read().split('#END\n')[:-1]

    async def test_accepted_files_ride_file(self):
        lines = await self.handoff(refuse=False)
        self.assertEqual(len(lines), 1)
        args = lines[0].split('|')
        for ext, flag in (('-0.png', '--image'), ('-1.zip', '--file'), ('-2.md', '--file'), ('-3.txt', '--file')):
            i = next(i for i, a in enumerate(args) if a.endswith(ext))
            self.assertEqual(args[i - 1], flag, ext)
        self.assertNotIn('not passed', lines[0])

    async def test_refused_file_is_filed_again_without_files(self):
        first, second = await self.handoff(refuse=True)
        self.assertIn('-1.zip|', first)
        self.assertIn('-0.png|', second)
        self.assertNotIn('--file', second)
        self.assertIn('[file pack.zip not passed: po-ask refused it]', second)
        self.assertIn('[file notes.md not passed: po-ask refused it]', second)
        self.assertIn('[file todo.txt not passed: po-ask refused it]', second)
