"""T2555: .csv/.tsv attachments (UTF-8, no NUL, <= 1 MB) reach the PO as po-ask --file, stored as <name>.csv.txt."""
import os
import shlex
import unittest

from liaison import cli, po
from liaison.cli import App
from liaison.watch import Watcher, cap, images, lost

from .test_liaison import Base

MB = 1024 * 1024
ZIP = b'PK\x03\x04\x14\x00' + b'0' * 64
CSV = 'nombre,plato\nAna,turr\xc3\xb3n\n'.encode('latin-1')
TSV = b'nombre\tplato\nAna\tpavo\n'


class TestCsvCap(unittest.TestCase):
    def test_csv_and_tsv_one_mb_others_unchanged(self):
        self.assertEqual([cap(n) for n in ('a.csv', 'b.TSV', 'c.patch', 'd.diff', 'e.zip', 'f.md', 'g.txt', 'h.png',
                                           'i.mp4', 'j.mp3')],
                         [MB, MB, MB, MB, 10 * MB, MB, MB, 8 * MB, 25 * MB, 25 * MB])
        self.assertEqual(cap('k.xlsx'), 0)

    def test_images_keeps_csv_and_tsv_under_cap(self):
        cdn = 'https://cdn.discordapp.com/'
        m = {'content': 'x', 'attachments': [{'filename': n, 'url': cdn + n, 'size': s} for n, s in
                                             (('a.csv', MB), ('b.tsv', 10), ('c.csv', MB + 1))]}
        self.assertEqual([a['filename'] for a in images(m)], ['a.csv', 'b.tsv'])


class CsvBase(Base):
    def att(self, name, size=None):
        return {'filename': name, 'size': size or len(self.fake.files.get(name, b'0')), 'url': f'{self.cdn}/{name}'}

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.cdn = str(self.server.make_url('/cdn'))
        self.env['LIAISON_CDN_PREFIXES'] = self.cdn + '/'
        self.fake.files = {'menu.csv': CSV, 'menu.tsv': TSV, 'nul.csv': b'a,b\0c', 'latin.csv': 'año'.encode('latin-1'),
                           'big.csv': b'a' * (MB + 1), 'fix.patch': b'--- a\n+++ b\n', 'fix.diff': b'--- a\n+++ b\n',
                           'pack.zip': ZIP, 'notes.md': b'# Plan\n', 'todo.txt': b'uno\n',
                           'a.png': b'\x89PNG\r\n\x1a\n' + b'0' * 64}


class TestCsvWatch(CsvBase):
    async def test_watcher_keeps_csv_and_skips_oversize(self):
        w = Watcher(self.rest, '100', '300', cdn=(self.cdn + '/',))
        _, cur = await w.poll({})
        self.fake.say('400', '2', 'una hoja', attachments=[self.att('menu.csv'), self.att('big.csv', size=MB + 1)])
        msgs, _ = await w.poll(cur)
        self.assertEqual([a['filename'] for a in msgs[0]['attachments']], ['menu.csv'])
        self.assertIn('[attachment not delivered: big.csv, 1.0 MB]', lost(msgs[0]))


class TestCsvFetch(CsvBase):
    async def test_good_csv_stored_as_txt_bad_ones_dropped_others_as_before(self):
        names = ['menu.csv', 'menu.tsv', 'nul.csv', 'latin.csv', 'big.csv', 'fix.patch', 'fix.diff', 'pack.zip',
                 'notes.md', 'todo.txt', 'a.png']
        m = {'id': '77', 'attachments': [self.att(n) for n in names]}
        app = cli.App(self.env, self.rest)
        await app.fetch_images([m])
        kept = {0: '.csv.txt', 1: '.tsv.txt', 5: '.patch.txt', 6: '.diff.txt', 7: '.zip', 8: '.md', 9: '.txt',
                10: '.png'}
        self.assertEqual(app.images('77'), sorted(os.path.join(app.work, f'77-{i}{e}') for i, e in kept.items()))
        for i, e in kept.items():
            with open(os.path.join(app.work, f'77-{i}{e}'), 'rb') as f:
                self.assertEqual(f.read(), self.fake.files[names[i]], names[i])


class TestCsvHandoff(CsvBase):
    async def test_csv_and_tsv_ride_file(self):
        log = os.path.join(self.tmp.name, 'ask.log')
        script = f'printf "%s|" "$@" >> {log}; echo "#END" >> {log}; exit 0'
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(script)} fake'
        await self.run_cli('tick')
        self.fake.say('400', '2', 'mi hoja', attachments=[self.att('a.png'), self.att('menu.csv'),
                                                          self.att('menu.tsv'), self.att('todo.txt')])
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        with open(log) as f:
            lines = f.read().split('#END\n')[:-1]
        self.assertEqual(len(lines), 1)
        args = lines[0].split('|')
        for ext, flag in (('-0.png', '--image'), ('-1.csv.txt', '--file'), ('-2.tsv.txt', '--file'),
                          ('-3.txt', '--file')):
            i = next(i for i, a in enumerate(args) if a.endswith(ext))
            self.assertEqual(args[i - 1], flag, ext)
        self.assertNotIn('not passed', lines[0])
