#!/usr/bin/python3 -IS
"""Claude Code PreToolUse Bash hook: deny or warn per row of bash-rules.tsv (T2380); fails open, kill switch BASH_RULES=off."""
import os, sys

RAW = sys.stdin.buffer.read()
if os.environ.get('BASH_RULES') == 'off' or not any(
        k in RAW for k in (b'systemctl', b'docker', b'pkill', b'killall', b'systemd-run', b'apt', b'timeout',
                           b'antigravity', b'graph.private', b'actions.jsonl')):
    sys.exit(0)

import json, re

HERE = os.path.dirname(os.path.realpath(__file__))
C = (r'(?:^|[;&|({`\n]|\$\(|\b(?:then|do|else)\s)\s*'
     r'(?:(?:sudo|nice|ionice|env|time|exec|command|nohup|stdbuf)(?:\s+-\S+(?:\s+\d+)?)*\s+|\w+=\S*\s+)*')


def mask(cmd):
    """cmd with heredoc bodies dropped and quoted strings emptied."""
    out, tag = [], None
    for line in cmd.split('\n'):
        if tag is not None:
            if line.strip() == tag:
                tag = None
            continue
        m = re.search(r'<<-?\s*([\'"]?)(\w+)\1', line)
        tag = m.group(2) if m else None
        out.append(line)
    return re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", "''", '\n'.join(out))


def rules():
    """(id, action, compiled regex, message) per table row."""
    with open(os.path.join(HERE, 'bash-rules.tsv'), encoding='utf-8') as f:
        rows = [l.rstrip('\n').split('\t') for l in f if l.strip() and not l.startswith('#')]
    return [(i, a, re.compile(r.replace('{C}', C)), m) for i, a, r, m in rows]


def decide(cmd):
    """('deny'|'warn', [messages]) for cmd, or (None, [])."""
    text = mask(cmd)
    hits = [(a, f'bash-rules {i} (T2380): {m}') for i, a, rx, m in rules() if rx.search(text)]
    deny = [m for a, m in hits if a == 'deny']
    if deny:
        return 'deny', deny
    return ('warn', [m for _, m in hits]) if hits else (None, [])


try:
    d = json.loads(RAW)
    cmd = str((d.get('tool_input') or {}).get('command', '')) if d.get('tool_name') == 'Bash' else ''
    act, msgs = decide(cmd) if cmd else (None, [])
    if act == 'deny':
        out = {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
               'permissionDecisionReason': '\n'.join(msgs) + '\nKill switch: BASH_RULES=off.'}
    elif act == 'warn':
        out = {'hookEventName': 'PreToolUse', 'additionalContext': '\n'.join(msgs)}
    if act:
        print(json.dumps({'hookSpecificOutput': out}))
except Exception as e:
    try:
        import time
        with open(os.environ.get('BASH_RULES_LOG') or os.path.join(HERE, '..', 'log', 'bash-rules.log'), 'a', encoding='utf-8') as f:
            f.write(f'{time.strftime("%Y-%m-%dT%H:%M:%S%z")} {type(e).__name__}: {e}\n')
    except Exception:
        pass
sys.exit(0)
