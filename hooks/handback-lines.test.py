#!/usr/bin/env python3
"""handback-lines PreToolUse hook: the 7-line report of ablation replicate r951158 (T2375, T2-P4-report) is denied.
Run: python3 handback-lines.test.py"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.realpath(__file__))
HOOK = os.path.join(HERE, 'handback-lines.py')
RECORDED = open(os.path.join(HERE, '..', 'bin', 'tests', 'fixtures', 'handback-lines', 'r951158-report.txt')).read()
bad = 0


def check(name, ok):
    global bad
    print(('ok   ' if ok else 'FAIL ') + name)
    bad |= not ok


def call(message, tool='SubagentHandback', agent='a1'):
    """(exit code, parsed stdout or None) of the hook on one PreToolUse event."""
    ev = {'hook_event_name': 'PreToolUse', 'tool_name': tool, 'agent_id': agent, 'tool_input': {'message': message}}
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(ev), capture_output=True, text=True, timeout=10)
    return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


def denied(out):
    return bool(out) and out['hookSpecificOutput']['permissionDecision'] == 'deny'


rc, out = call(RECORDED)
check('recorded r951158 report (7 lines): denied, reason names the count',
      rc == 0 and denied(out) and '7 lines' in out['hookSpecificOutput']['permissionDecisionReason'])
rc, out = call('\n'.join(f'line {i}' for i in range(6)))
check('6 lines: allowed, silent', rc == 0 and out is None)
rc, out = call('one\n\n\ntwo\n')
check('blank lines do not count', rc == 0 and out is None)
rc, out = call(RECORDED, tool='Bash')
check('another tool: silent', rc == 0 and out is None)
p = subprocess.run([sys.executable, HOOK], input='not json', capture_output=True, text=True, timeout=10)
check('malformed input: exit 0, silent', p.returncode == 0 and not p.stdout)
sys.exit(bad)
