"""T2091: audio attachments (.mp3/.wav/.flac/.ogg/.m4a <= 25 MB) are downloaded, noted, and handed to the PO."""
import os
import shlex
import subprocess
import tempfile
import unittest

from liaison import cli, po
from liaison.cli import App
from liaison.watch import MAX_VIDEO, Watcher, cap, lost

from .test_liaison import Base


def tone(ext, *args):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'a' + ext)
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=2', *args, p], check=True,
                       stdin=subprocess.DEVNULL)
        with open(p, 'rb') as f:
            return f.read()


class TestAudioCap(unittest.TestCase):
    def test_audio_gets_the_video_cap(self):
        for name in ('a.mp3', 'b.WAV', 'c.flac', 'd.ogg', 'e.m4a'):
            self.assertEqual(cap(name), MAX_VIDEO, name)
        self.assertEqual(cap('f.aiff'), 0)


class AudioBase(Base):
    def att(self, name, size=None):
        return {'filename': name, 'size': size or len(self.fake.files.get(name, b'0')), 'url': f'{self.cdn}/{name}'}

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.cdn = str(self.server.make_url('/cdn'))
        self.env['LIAISON_CDN_PREFIXES'] = self.cdn + '/'
        self.fake.files = {'song.mp3': tone('.mp3'), 'sync.mp3': tone('.mp3', '-id3v2_version', '0'),
                           'take.wav': tone('.wav'), 'take.flac': tone('.flac'), 'voice.ogg': tone('.ogg'),
                           'phone.m4a': tone('.m4a'), 'fake.mp3': b'#!/bin/sh\nrm -rf ~\n' + b'0' * 30,
                           'broken.mp3': b'ID3' + b'\0' * 64}


class TestAudioWatch(AudioBase):
    async def test_watcher_keeps_audio_up_to_25_mb(self):
        w = Watcher(self.rest, '100', '300', cdn=(self.cdn + '/',))
        _, cur = await w.poll({})
        self.fake.say('400', '2', 'mi toma', attachments=[self.att('song.mp3', size=20 * 1024 * 1024),
                                                          self.att('big.wav', size=26 * 1024 * 1024)])
        msgs, _ = await w.poll(cur)
        self.assertEqual([a['filename'] for a in msgs[0]['attachments']], ['song.mp3'])
        self.assertIn('[attachment not delivered: big.wav, 26.0 MB]', lost(msgs[0]))


class TestAudioFetch(AudioBase):
    async def test_audio_kept_as_is_with_a_note_and_bad_ones_dropped(self):
        names = ['song.mp3', 'sync.mp3', 'take.wav', 'take.flac', 'voice.ogg', 'phone.m4a', 'fake.mp3', 'broken.mp3']
        m = {'id': '77', 'attachments': [self.att(n) for n in names]}
        app = cli.App(self.env, self.rest)
        await app.fetch_images([m])
        exts = ['.mp3', '.mp3', '.wav', '.flac', '.ogg', '.m4a']
        self.assertEqual(app.images('77'), [os.path.join(app.work, f'77-{i}{e}') for i, e in enumerate(exts)])
        for i, n in enumerate(names[:6]):
            with open(os.path.join(app.work, f'77-{i}{exts[i]}'), 'rb') as f:
                self.assertEqual(f.read(), self.fake.files[n], n)
        self.assertEqual([app.note(p) for p in app.images('77')],
                         ['audio, 0:02, mp3', 'audio, 0:02, mp3', 'audio, 0:02, pcm_s16le', 'audio, 0:02, flac',
                          'audio, 0:02, vorbis', 'audio, 0:02, aac'])


class TestAudioHandoff(AudioBase):
    async def handoff(self, refuse):
        log = os.path.join(self.tmp.name, 'ask.log')
        script = (f'printf "%s|" "$@" >> {log}; echo "#END" >> {log}; '
                  + ('for a; do case "$a" in *.mp3) exit 2 ;; esac; done; ' if refuse else '') + 'exit 0')
        self.env['LIAISON_PO_ASK'] = f'sh -c {shlex.quote(script)} fake'
        await self.run_cli('tick')
        self.fake.files['a.png'] = b'\x89PNG\r\n\x1a\n' + b'0' * 64
        self.fake.say('400', '2', 'mi toma', attachments=[self.att('a.png'), self.att('song.mp3')])
        await self.run_cli('check')
        await self.run_cli('map', '400', 'other')
        self.assertEqual(await po.handoff(App(self.env, self.rest), self.env), 1)
        with open(log) as f:
            return f.read().split('#END\n')[:-1]

    async def test_refused_audio_is_filed_again_without_it(self):
        first, second = await self.handoff(refuse=True)
        self.assertIn('-1.mp3|', first)
        self.assertIn('-0.png|', second)
        self.assertNotIn('.mp3|', second)
        self.assertIn('[image 2: audio, 0:02, mp3]', second)
        self.assertIn('[audio song.mp3 not passed: po-ask refused it]', second)

    async def test_accepted_audio_rides_audio(self):
        lines = await self.handoff(refuse=False)
        self.assertEqual(len(lines), 1)
        args = lines[0].split('|')
        mp3 = next(i for i, a in enumerate(args) if a.endswith('-1.mp3'))
        png = next(i for i, a in enumerate(args) if a.endswith('-0.png'))
        self.assertEqual(args[mp3 - 1], '--audio')
        self.assertEqual(args[png - 1], '--image')
        self.assertNotIn('not passed', lines[0])
