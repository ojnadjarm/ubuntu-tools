"""T2510: a downloaded video reaches the PO as its contact sheet (--image) and a <name>.frames.zip of JPEG frames (--file)."""
import os
import shlex
import subprocess
import zipfile
from unittest import mock

from liaison import cli, po
from liaison.cli import App

from .test_inbound_files import FileBase
from .test_liaison import mp4


class TestVideoFrames(FileBase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.fake.files['clip.mp4'] = mp4()

    async def fetch(self):
        m = {'id': '77', 'attachments': [self.att('clip.mp4')]}
        app = cli.App(self.env, self.rest)
        await app.fetch_images([m])
        return app

    async def test_video_leaves_sheet_and_frames_zip(self):
        app = await self.fetch()
        z = os.path.join(app.work, '77-0.frames.zip')
        self.assertEqual(app.images('77'), [z, os.path.join(app.work, '77-0.png')])
        with open(z, 'rb') as f:
            self.assertEqual(f.read(4), b'PK\x03\x04')
        with zipfile.ZipFile(z) as zf:
            names = zf.namelist()
            self.assertEqual(names, sorted(names))
            self.assertEqual(len(names), 2)
            self.assertTrue(all(zf.read(n).startswith(b'\xff\xd8\xff') for n in names))
        self.assertIn('frames .zip: 2 JPEG frames, 1 per 1 s', app.note(os.path.join(app.work, '77-0.png')))

    async def test_long_side_capped_and_zip_shrunk_to_fit(self):
        self.fake.files['clip.mp4'] = mp4(size='1600x900', secs=4)
        with mock.patch.object(cli, 'FRAMES_MAX', 60 * 1024):
            app = await self.fetch()
        z = os.path.join(app.work, '77-0.frames.zip')
        self.assertLessEqual(os.path.getsize(z), 60 * 1024)
        with zipfile.ZipFile(z) as zf:
            first = zf.read(zf.namelist()[0])
        self.assertEqual(max(jpeg_size(first)), 1280)

    async def test_ffmpeg_failure_means_no_zip_one_note_and_the_sheet(self):
        with mock.patch.object(cli, '_frames', return_value=False):
            app = await self.fetch()
        self.assertEqual(app.images('77'), [os.path.join(app.work, '77-0.png')])
        note = app.note(os.path.join(app.work, '77-0.png'))
        self.assertTrue(note.startswith('MP4 video, 20 frames'))
        self.assertIn('; no frames .zip: ffmpeg could not extract them', note)
        self.assertEqual(note.count('\n'), 0)

    async def test_handoff_files_sheet_as_image_and_zip_as_file(self):
        log = os.path.join(self.tmp.name, 'ask.log')
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(f"printf \"%s|\" \"$@\" >> {log}")} fake'
        await self.run_cli('tick')
        self.fake.say('400', '2', 'mira el vídeo', attachments=[self.att('clip.mp4')])
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        args = open(log).read().split('|')
        self.assertEqual(args[args.index(next(a for a in args if a.endswith('-0.png'))) - 1], '--image')
        self.assertEqual(args[args.index(next(a for a in args if a.endswith('-0.frames.zip'))) - 1], '--file')


def jpeg_size(data):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', '-i', 'pipe:0'],
                         input=data, capture_output=True, check=True).stdout
    return tuple(int(x) for x in out.decode().strip().split(','))
