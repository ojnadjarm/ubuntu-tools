"""A PO attaches a .zip (PK magic, <= the relay cap) from its own folder or clone, nowhere else."""
import io
import os
import shlex
from contextlib import redirect_stdout

from .test_liaison import Base
from liaison import po  # noqa: E402
from liaison.cli import App  # noqa: E402

ZIP = b'PK\x03\x04' + b'\x14\x00' + b'0' * 64


class TestZipAttach(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.env['HOME'] = self.tmp.name
        self.env['LIAISON_PO_HOME'] = os.path.join(self.tmp.name, 'agents')
        self.env['LIAISON_PO_ASK'] = f"sh -c {shlex.quote('true')} fake"
        self.outbox = os.path.join(self.tmp.name, 'agents', 'po-other', 'outbox', 'discord')
        os.makedirs(self.outbox)
        await self.run_cli('map', '400', 'other')

    def file(self, path, data=ZIP):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
        return path

    async def relay(self, body):
        with open(os.path.join(self.outbox, 'a.md'), 'w') as f:
            f.write(body)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(await po.amain(['relay'], self.env, self.rest), 0)

    def why(self):
        with open(os.path.join(self.outbox, 'refused', 'a.md.why')) as f:
            return f.read()

    async def test_zip_in_own_folder_passes_and_the_relay_posts_it_with_its_name(self):
        z = self.file(os.path.join(self.tmp.name, 'agents', 'po-other', 'state', 'work', 'T1', 'sprites.zip'))
        await self.relay(f'thread: 400\nimage: {z}\nLos sprites')
        sent = [m for m in self.fake.messages['400'] if m['author']['id'] == '900']
        self.assertEqual([(m['content'], m['attachments']) for m in sent],
                         [('Los sprites', [{'filename': 'sprites.zip', 'size': os.path.getsize(z)}])])

    async def test_zip_outside_media_roots_is_refused(self):
        app = App(self.env, self.rest)
        app.media_roots = [os.path.join(self.tmp.name, 'agents', 'po-other')]
        art = self.file(os.path.join(app.art_dir, 'pack.zip'))
        job = self.file(os.path.join(app.jobs.dir, 'j1', 'pack.zip'))
        loose = self.file(os.path.join(self.tmp.name, 'pack.zip'))
        foreign = self.file(os.path.join(self.tmp.name, 'agents', 'po-ten', 'pack.zip'))
        self.assertEqual([app.image_ok(p) for p in (art, job, loose, foreign)], [False] * 4)
        await self.relay(f'thread: 400\nimage: {foreign}\nno')
        self.assertEqual(self.fake.sent('400'), [])

    async def test_a_zip_name_without_the_pk_magic_is_refused(self):
        z = self.file(os.path.join(self.tmp.name, 'agents', 'po-other', 'state', 'fake.zip'), b'TOKEN=abc' * 8)
        await self.relay(f'thread: 400\nimage: {z}\nno')
        self.assertEqual(self.fake.sent('400'), [])
        self.assertIn('--image', self.why())

    async def test_a_zip_over_the_relay_cap_is_refused_with_its_why(self):
        z = self.file(os.path.join(self.tmp.name, 'agents', 'po-other', 'state', 'big.zip'),
                      ZIP + b'0' * (10 * 1024 * 1024))
        await self.relay(f'thread: 400\nimage: {z}\nno')
        self.assertEqual(self.fake.sent('400'), [])
        self.assertEqual(self.why(), f'image over LIAISON_UPLOAD_MAX ({10 * 1024 * 1024} bytes): {z}\n')

    def test_zip_over_ten_mb_in_own_folder_fails_image_ok(self):
        app = App(self.env, self.rest)
        app.media_roots = [os.path.join(self.tmp.name, 'agents', 'po-other')]
        z = self.file(os.path.join(self.tmp.name, 'agents', 'po-other', 'big.zip'), ZIP + b'0' * (10 * 1024 * 1024))
        self.assertFalse(app.image_ok(z))

    def test_real_mazmorra_sprites_head_and_size_pass(self):
        app = App(self.env, self.rest)
        app.media_roots = [os.path.join(self.tmp.name, 'agents', 'po-ai-building')]
        z = self.file(os.path.join(self.tmp.name, 'agents', 'po-ai-building', 'state', 'work', 'T2221',
                                   'mazmorra-sprites.zip'), b'PK\x03\x04' + b'\0' * (718906 - 4))
        self.assertTrue(app.image_ok(z))
