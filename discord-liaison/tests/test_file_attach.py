"""T2529: a PO reply's `file:` lines go out as .md/.txt attachments from its own folder or clone, within the caps."""
import io
import json
import os
import shlex
from contextlib import redirect_stdout

from .test_liaison import Base
from liaison import po  # noqa: E402

PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64


class TestFileAttach(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.env['HOME'] = self.tmp.name
        self.env['LIAISON_PO_HOME'] = os.path.join(self.tmp.name, 'agents')
        self.env['LIAISON_PO_ASK'] = f"sh -c {shlex.quote('true')} fake"
        self.own = os.path.join(self.tmp.name, 'agents', 'po-other')
        self.outbox = os.path.join(self.own, 'outbox', 'discord')
        os.makedirs(self.outbox)
        await self.run_cli('map', '400', 'other')

    def file(self, path, data=b'# Plan\n\n1. paso\n'):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
        return path

    async def relay(self, body):
        with open(os.path.join(self.outbox, 'a.md'), 'w') as f:
            f.write(body)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(await po.amain(['relay'], self.env, self.rest), 0)

    def sent(self):
        return [(m['content'], m['attachments']) for m in self.fake.messages.get('400', []) if m['author']['id'] == '900']

    def why(self):
        with open(os.path.join(self.outbox, 'refused', 'a.md.why')) as f:
            return f.read()

    async def test_image_then_file_lines_post_each_file_and_keep_paths_out_of_the_text(self):
        shot = self.file(os.path.join(self.own, 'state', 'shot.png'), PNG)
        plan = self.file(os.path.join(self.own, 'state', 'work', 'T1', 'PLAN.md'))
        notes = self.file(os.path.join(self.tmp.name, 'y', 'notes.txt'), b'notas\n')
        await self.relay(f'thread: 400\nimage: {shot}\nfile: {plan}\nfile: ~/y/notes.txt\nAqui el plan')
        self.assertEqual(self.sent(), [
            ('Aqui el plan', [{'filename': 'shot.png', 'size': os.path.getsize(shot)}]),
            ('', [{'filename': 'PLAN.md', 'size': os.path.getsize(plan)}]),
            ('', [{'filename': 'notes.txt', 'size': os.path.getsize(notes)}])])
        self.assertEqual(os.listdir(os.path.join(self.outbox, 'sent')), ['a.md'])

    async def test_file_lines_alone_attach_to_the_text(self):
        plan = self.file(os.path.join(self.own, 'PLAN.md'))
        await self.relay(f'thread: 400\nfile: {plan}\nEl plan')
        self.assertEqual(self.sent(), [('El plan', []), ('', [{'filename': 'PLAN.md', 'size': os.path.getsize(plan)}])])

    async def test_html_goes_out_only_for_a_project_that_lists_it(self):
        page = self.file(os.path.join(self.own, 'partida.html'), b'<!doctype html><p>ficha</p>')
        await self.relay(f'thread: 400\nfile: {page}\nLa ficha')
        self.assertEqual(self.sent(), [])
        self.assertIn('not a .md/.txt', self.why())
        with open(self.env['LIAISON_REGISTRY']) as f:
            reg = json.load(f)
        next(p for p in reg['projects'] if p['id'] == 'other')['files'] = ['.html']
        with open(self.env['LIAISON_REGISTRY'], 'w') as f:
            json.dump(reg, f)
        await self.relay(f'thread: 400\nfile: {page}\nLa ficha')
        self.assertEqual(self.sent(), [('La ficha', []), ('', [{'filename': 'partida.html', 'size': os.path.getsize(page)}])])

    async def test_each_breach_is_refused_with_its_why_and_nothing_posted(self):
        ok = self.file(os.path.join(self.own, 'PLAN.md'))
        loose = self.file(os.path.join(self.tmp.name, 'PLAN.md'))
        link = os.path.join(self.own, 'link.md')
        os.symlink(loose, link)
        cases = {
            f'file: {self.file(os.path.join(self.own, "x.py"))}': 'not a .md/.txt',
            f'file: {self.own}/missing.md': 'missing',
            f'file: {loose}': 'outside your folder or clone',
            f'file: {link}': 'outside your folder or clone',
            f'file: {self.own}/../../PLAN.md': 'outside your folder or clone',
            f'file: {self.file(os.path.join(self.own, "big.md"), b"x" * (1024 * 1024 + 1))}': 'over 1 MB',
            '\n'.join([f'file: {ok}'] * 6): 'more than 5 files',
            f'file: {self.file(os.path.join(self.own, "home.md"), b"ver /home/alguien/x")}': 'file refused (',
        }
        for lines, why in cases.items():
            with self.subTest(why=why):
                await self.relay(f'thread: 400\n{lines}\nno')
                self.assertEqual(self.sent(), [])
                self.assertIn(why, self.why())
