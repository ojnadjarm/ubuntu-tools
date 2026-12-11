"""T2075: the daily usage post: weekly plan %, the Discord projects' weighted share and split, on fixture transcripts."""
import datetime as dt
import io
import json
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stdout

from liaison import usage

NOW = dt.datetime(2026, 12, 4, 8, 0, tzinfo=dt.timezone.utc)
PLAN = {'week': {'pct': 40.0, 'resets_at': '2026-12-08T09:59:59.952537+00:00'}}
PROJECTS = [{'id': 'alpha', 'clone': '~/projects/collab/Alpha'}, {'id': 'beta', 'clone': '~/projects/collab/Alpha-qa'},
            {'id': 'gamma'}]


class TestUsage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        self.root = os.path.join(self.home, '.claude', 'projects')
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def session(self, cwd, turns, sub=False):
        """One transcript started in `cwd`; turns are (iso time, model, output tokens, message id or None)."""
        self.n += 1
        d = os.path.join(self.root, f'p{self.n}', *(['s', 'subagents'] if sub else []))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f'{self.n}.jsonl'), 'w') as f:
            f.write(json.dumps({'type': 'user', 'cwd': os.path.join(self.home, cwd)}) + '\n')
            for i, (when, model, out, mid) in enumerate(turns):
                f.write(json.dumps({'type': 'assistant', 'cwd': '/elsewhere', 'timestamp': when, 'requestId': f'r{mid}',
                                    'message': {'id': mid or f'm{self.n}-{i}', 'model': model,
                                                'usage': {'input_tokens': 0, 'output_tokens': out}}}) + '\n')

    def test_weight_uses_list_prices_and_1h_cache_writes(self):
        u = {'input_tokens': 1e6, 'output_tokens': 1e6, 'cache_read_input_tokens': 1e6,
             'cache_creation_input_tokens': 2e6, 'cache_creation': {'ephemeral_1h_input_tokens': 1e6}}
        self.assertAlmostEqual(usage.weight('claude-opus-5-5', u), 4 + 20 + 5 + 8 + 0.2)
        self.assertAlmostEqual(usage.weight('claude-fable-5-2[1m]', u), 8 + 40 + 10 + 16 + 0.2)
        self.assertEqual(usage.weight('<synthetic>', u), 0)

    def test_classifier_maps_discord_dirs_only(self):
        c = usage.Classifier(self.home, PROJECTS)
        h = self.home
        self.assertEqual(c.bucket(f'{h}/agents/po-discord'), usage.COORD)
        self.assertEqual(c.bucket(f'{h}/agents/discord-liaison/state/jobs/x-art'), usage.COORD)
        self.assertEqual(c.bucket(f'{h}/agents/po-gamma/state/work/T1'), 'gamma')
        self.assertEqual(c.bucket(f'{h}/projects/collab/Alpha-wt-jefes'), 'alpha')
        self.assertEqual(c.bucket(f'{h}/projects/collab/Alpha-qa'), 'beta')
        self.assertIsNone(c.bucket(f'{h}/agents/po-other'))
        self.assertIsNone(c.bucket(f'{h}/agents/po-discordx'))
        self.assertIsNone(c.bucket(f'{h}/projects/collab'))

    def test_report_window_dedupe_split(self):
        m = 'claude-opus-5-5'
        self.session('agents/po-alpha', [('2026-12-02T10:00:00Z', m, 300_000, 'dup'), ('2026-12-02T10:00:01Z', m, 300_000, 'dup')])
        self.session('agents/po-gamma', [('2026-12-03T10:00:00Z', m, 100_000, None)], sub=True)
        self.session('agents/po-discord', [('2026-12-03T10:00:00Z', m, 100_000, None)])
        self.session('agents/orchestrator', [('2026-12-03T10:00:00Z', m, 500_000, None),
                                             ('2026-11-30T10:00:00Z', m, 9_000_000, None)])
        text = usage.report(PLAN, self.root, self.home, PROJECTS, NOW)
        self.assertEqual(text, 'Plan semanal: 40% usado (reinicia mar 11:00). Proyectos Discord: 20% del plan '
                               '(50% de lo usado): alpha 12%, coordinación 4%, gamma 4%.')

    def test_top_five_then_otros_and_no_reading(self):
        t = usage.render(10.0, dt.datetime(2026, 12, 8, 10, tzinfo=dt.timezone.utc), 100.0,
                         {f'p{i}': float(10 - i) for i in range(7)})
        self.assertTrue(t.endswith('p0 1%, p1 0,9%, p2 0,8%, p3 0,7%, p4 0,6%, otros 0,9%.'), t)
        self.assertIsNone(usage.report({'week': {'pct': None}}, self.root, self.home, PROJECTS, NOW))

    def test_main_dry_run_prints_and_live_run_writes_outbox(self):
        os.makedirs(os.path.join(self.home, 'bin'))
        log = os.path.join(self.home, 'outbox.log')
        for name, body in (('plan-usage', f"echo '{json.dumps(PLAN)}'"), ('outbox-post', f'echo "$@" >{log}; cat >>{log}')):
            p = os.path.join(self.home, 'bin', name)
            with open(p, 'w') as f:
                f.write(f'#!/bin/sh\n{body}\n')
            os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
        self.session('agents/po-discord', [(dt.datetime.now(dt.timezone.utc).isoformat(), 'claude-opus-5-5', 1000, None)])
        env = {'HOME': self.home, 'PATH': os.path.join(self.home, 'bin') + ':/usr/bin:/bin', 'DISCORD_GENERAL_ID': '111',
               'LIAISON_PAPERS': os.path.join(self.home, 'papers'), 'LIAISON_USAGE_RENDER': '/bin/false'}
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(usage.main(['--dry-run'], env), 0)
        self.assertIn('Proyectos Discord: 40% del plan (100% de lo usado): coordinación 40%.', out.getvalue())
        self.assertFalse(os.path.exists(log))
        self.assertEqual(usage.main([], dict(env, DISCORD_USAGE_CHANNEL='222')), 0)
        self.assertEqual(open(log).read().splitlines()[0], 'discord 222 -')
        self.assertIn('Plan semanal: 40% usado', open(log).read())

    def fixture(self, render=None):
        """Fake plan-usage, outbox-post (logs its args, then stdin) and, when given, a fake renderer body; the env to run with."""
        os.makedirs(os.path.join(self.home, 'bin'))
        self.log = os.path.join(self.home, 'outbox.log')
        tools = [('plan-usage', f"echo '{json.dumps(PLAN)}'"), ('outbox-post', f'echo "$@" >{self.log}; cat >>{self.log}')]
        for name, body in tools + ([('render', render)] if render else []):
            p = os.path.join(self.home, 'bin', name)
            with open(p, 'w') as f:
                f.write(f'#!/bin/sh\n{body}\n')
            os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
        self.session('agents/po-discord', [(dt.datetime.now(dt.timezone.utc).isoformat(), 'claude-opus-5-5', 1000, None)])
        env = {'HOME': self.home, 'PATH': os.path.join(self.home, 'bin') + ':/usr/bin:/bin', 'DISCORD_GENERAL_ID': '111',
               'LIAISON_PAPERS': os.path.join(self.home, 'papers')}
        return dict(env, LIAISON_USAGE_RENDER=os.path.join(self.home, 'bin', 'render')) if render else env

    def test_help_and_unknown_flags_post_nothing(self):
        env = self.fixture()
        for argv, code in ((['--help'], 0), (['-h'], 0), (['--bogus'], 2), (['--dry-run', 'x'], 2)):
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(usage.main(argv, env), code, argv)
            self.assertIn('usage: discord-liaison usage [--dry-run]', out.getvalue())
        self.assertFalse(os.path.exists(self.log))

    def test_live_run_posts_the_video_with_a_one_line_caption(self):
        env = self.fixture(render='printf "\\0\\0\\0\\x18ftypmp42" >"$2"')
        self.assertEqual(usage.main([], env), 0)
        head, caption = open(self.log).read().splitlines()
        self.assertTrue(head.startswith('discord 111 --image ') and head.endswith(' -'), head)
        path = head.split()[3]
        self.assertTrue(path.startswith(os.path.join(self.home, 'papers', 'jobs', 'usage') + os.sep), path)
        self.assertTrue(path.endswith('.mp4') and os.path.isfile(path))
        self.assertTrue(caption.startswith('Plan semanal: 40% usado') and 'coordinación 40%' in caption, caption)

    def test_a_second_run_removes_the_earlier_video(self):
        env = self.fixture(render='printf "\\0\\0\\0\\x18ftypmp42" >"$2"')
        usage.main([], env)
        first = open(self.log).read().split()[3]
        usage.main([], env)
        second = open(self.log).read().split()[3]
        self.assertEqual(os.listdir(os.path.dirname(second)), [os.path.basename(second)])
        self.assertTrue(first == second or not os.path.exists(first))

    def test_render_failure_or_oversize_falls_back_to_text(self):
        for render, extra in (('exit 1', {}), ('head -c 2000 /dev/zero >"$2"', {'LIAISON_UPLOAD_MAX': '1000'})):
            env = dict(self.fixture(render=render), **extra)
            self.assertEqual(usage.main([], env), 0)
            lines = open(self.log).read().splitlines()
            self.assertEqual(lines[0], 'discord 111 -')
            self.assertIn('Plan semanal: 40% usado', lines[1])
            self.assertEqual(os.listdir(os.path.join(self.home, 'papers', 'jobs', 'usage')), [])
            self.tearDown()
            self.setUp()


if __name__ == '__main__':
    unittest.main()
