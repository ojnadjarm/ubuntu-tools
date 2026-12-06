#!/usr/bin/env python3
"""claims-guard PreToolUse hook on a fixture board in a temp dir.
Run: python3 claims-guard.test.py"""
import json, os, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta

HOOK = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'claims-guard.py')
WORK = tempfile.mkdtemp(prefix='cg-')
RUN = os.path.join(WORK, 'run')
BOARD = os.path.join(WORK, 'agents', 'FILE-CLAIMS.md')
os.makedirs(RUN)
os.makedirs(os.path.dirname(BOARD))
ENV = dict(os.environ, HOME=WORK, XDG_RUNTIME_DIR=RUN, CLAIMS_FILE=BOARD)
ENV.pop('CLAIMS_GUARD_OFF', None)
NOW = datetime.now()
OLD = (NOW - timedelta(hours=100)).strftime('%Y-%m-%d %H:%M')
bad = 0


def check(name, ok, info=''):
    global bad
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  [{info}]'))
    bad |= not ok


def transcript(name, prompt):
    p = os.path.join(WORK, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        f.write(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': prompt}}) + '\n')
    return p


def call(tool='Edit', path=None, tp='', aid='', env=ENV, raw=None, args=()):
    d = {'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': {'file_path': path}, 'cwd': WORK,
         'transcript_path': tp, **({'agent_id': aid} if aid else {})}
    p = subprocess.run([HOOK, *args], input=raw if raw is not None else json.dumps(d), capture_output=True, text=True, env=env, timeout=10)
    reason = json.loads(p.stdout)['hookSpecificOutput']['permissionDecisionReason'] if p.stdout.strip() else ''
    return p.returncode, reason


with open(BOARD, 'w') as f:
    f.write('# board\n'
            f'- T900 · bin/foo, KB/{{a,b}}.md · {NOW:%Y-%m-%d %H:%M}\n'
            f'- T901 · {WORK}/old/ · {OLD}\n'
            f'- T902 · ~/pinned/ · do not move · {OLD}\n'
            f'- T903 · {WORK}/agents/kits/*.py · {NOW:%Y-%m-%d %H:%M}\n')
A = os.path.join(WORK, 'agents')
mine = transcript('main.jsonl', 'Your brief: /x/agent-work/briefs/T900-foo.md — read it')
other = transcript('other.jsonl', 'Your brief: /x/agent-work/briefs/T950-bar.md')
sub = transcript('sess/subagents/agent-abc.jsonl', 'Your brief: ~/agent-work/briefs/T900-foo.md')

rc, why = call(path=f'{A}/bin/foo', tp=other)
check('foreign live claim: edit denied, message names the ticket', rc == 0 and 'claimed by T900' in why, why)
rc, why = call(tool='Write', path=f'{A}/KB/b.md')
check('brace claim, unknown own ticket: Write denied', 'T900' in why, why)
check('own claim: allowed', call(path=f'{A}/bin/foo', tp=mine)[1] == '')
check('own claim via the subagent transcript: allowed', call(path=f'{A}/bin/foo', tp=os.path.join(WORK, 'sess.jsonl'), aid='abc')[1] == '')
check('stale foreign claim: allowed', call(path=f'{WORK}/old/x', tp=other)[1] == '')
check('pinned old claim: denied', 'T902' in call(path=f'{WORK}/pinned/x', tp=other)[1])
check('glob claim cut to its dir: denied', 'T903' in call(tool='MultiEdit', path=f'{A}/kits/y.txt', tp=other)[1])
check('unclaimed file: allowed', call(path=f'{A}/bin/bar', tp=other)[1] == '')
check('sibling with a shared prefix: allowed', call(path=f'{A}/bin/foobar', tp=other)[1] == '')
check('Read: ignored', call(tool='Read', path=f'{A}/bin/foo', tp=other)[1] == '')
check('kill switch CLAIMS_GUARD_OFF=1: allowed', call(path=f'{A}/bin/foo', env={**ENV, 'CLAIMS_GUARD_OFF': '1'})[1] == '')
rc, why = call(path=f'{A}/bin/foo', env={**ENV, 'CLAIMS_FILE': f'{WORK}/none.md'})
log = open(os.path.join(RUN, 'claims-guard.log')).read()
check('missing board: allowed, one line logged', rc == 0 and why == '' and log.count('\n') == 1 and 'no board' in log, log)
rc, why = call(raw='{"tool_name": "Edit", "tool_input": [')
log = open(os.path.join(RUN, 'claims-guard.log')).read()
check('internal error: allowed, one line logged', rc == 0 and why == '' and log.count('\n') == 2 and 'error' in log, log)
p = subprocess.run([HOOK, '--help'], capture_output=True, text=True)
check('--help names the kill switch', p.returncode == 0 and 'CLAIMS_GUARD_OFF=1' in p.stdout)

shutil.rmtree(WORK)
sys.exit(1 if bad else 0)
