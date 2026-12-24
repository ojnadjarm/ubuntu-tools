#!/usr/bin/python3 -IS
"""Claude Code PreToolUse Bash hook: deny or warn per row of bash-rules.tsv (T2380), and no git commit or push in a protected project (T1251); fails open, kill switch BASH_RULES=off."""
import os, sys

RAW = sys.stdin.buffer.read()
if os.environ.get('BASH_RULES') == 'off' or not any(
        k in RAW for k in (b'systemctl', b'docker', b'pkill', b'killall', b'apt', b'antigravity', b'graph.private',
                           b'--private', b'chat', b'commit', b'push', b'chromium', b'sleep', b'tests/')):
    sys.exit(0)

import json, re

HERE = os.path.dirname(os.path.realpath(__file__))
C = (r'(?:^|[;&|({`\n]|\$\(|\b(?:then|do|else|if|while|until)\s)\s*'
     r'(?:(?:sudo|nice|ionice|env|time|timeout|exec|command|nohup|stdbuf)(?:\s+-[ugsk]\s+\S+|\s+-\S+(?:\s+\d+)?)*'
     r'(?:\s+\d+(?:\.\d+)?[smhd]?)?\s+|\w+=\S*\s+)*')
QUOTED = r"'[^']*'|\"(?:\\.|[^\"\\])*\""


def script(cmd):
    """cmd with heredoc bodies dropped and the text of -m/--message emptied."""
    out, tag = [], None
    for line in cmd.split('\n'):
        if tag is not None:
            if line.strip() == tag:
                tag = None
            continue
        m = re.search(r'<<-?\s*([\'"]?)(\w+)\1', line)
        tag = m.group(2) if m else None
        out.append(line)
    return re.sub(r'(\s(?:-\w*m|--message)[\s=]*)(?:' + QUOTED + ')', r"\1''", '\n'.join(out))


def rules():
    """(id, who, quotes, action, compiled regex, message) per table row."""
    with open(os.path.join(HERE, 'bash-rules.tsv'), encoding='utf-8') as f:
        rows = [l.rstrip('\n').split('\t') for l in f if l.strip() and not l.startswith('#')]
    return [(i, w, q, a, re.compile(r.replace('{C}', C)), m) for i, w, q, a, r, m in rows]


def first(rule, who):
    """True once per rule and session or sub-agent: a hint is said once."""
    try:
        os.close(os.open(os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', f'bash-hint-{rule}-{who}'), os.O_CREAT | os.O_EXCL))
        return True
    except OSError:
        return False


def decide(cmd, worker, cwd, who=''):
    """('deny'|'warn', [messages]) for cmd, or (None, []); worker: a sub-agent runs it; who: the session or sub-agent id."""
    text = script(cmd)
    bare = re.sub(QUOTED, "''", text)
    hits = [(a, f'bash-rules {i} (T2380): {m}') for i, w, q, a, rx, m in rules()
            if (w == 'any' or worker) and rx.search(cmd if q == 'raw' else text if q == 'yes' else bare) and (a != 'hint' or first(i, who))]
    if 'git' in cmd and ('commit' in cmd or 'push' in cmd):
        sys.path.insert(0, HERE)
        from work_repo_git import work_repo_git
        why = work_repo_git(cmd, cwd)
        hits += [('deny', why)] if why else []
    deny = [m for a, m in hits if a == 'deny']
    if deny:
        return 'deny', deny
    return ('warn', [m for _, m in hits]) if hits else (None, [])


try:
    d = json.loads(RAW)
    cmd = str((d.get('tool_input') or {}).get('command', '')) if d.get('tool_name') == 'Bash' else ''
    act, msgs = decide(cmd, bool(d.get('agent_id')), d.get('cwd'), re.sub(r'\W', '', str(d.get('agent_id') or d.get('session_id') or ''))) if cmd else (None, [])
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
