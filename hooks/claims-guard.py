#!/usr/bin/python3 -IS
"""Claude Code PreToolUse hook (Edit/Write/MultiEdit/NotebookEdit): deny an edit under another ticket's live claim on ~/agents/FILE-CLAIMS.md (T2379).

Mine: the ticket of the brief `briefs/T<n>-….md` in the agent's first prompt, and every id this session gave to `claims add`.
A session with neither is told who holds the file, not refused. Live: younger than CLAIMS_STALE_H (48 h), or no readable date.
A sub-agent's first edit of a free file in a git repo claims it for its ticket; subagent-stop-gate.py releases the ticket.
Fails open: an internal error or a missing board allows the edit and logs one line to $XDG_RUNTIME_DIR/claims-guard.log.
Kill switch: CLAIMS_GUARD_OFF=1. Board: $CLAIMS_FILE, else ~/agents/FILE-CLAIMS.md.
"""
import sys

if sys.argv[1:2] in (['-h'], ['--help']):
    print(__doc__.strip())
    sys.exit(0)

import os

RAW = sys.stdin.buffer.read()
if os.environ.get('CLAIMS_GUARD_OFF') == '1' or not any(t in RAW for t in (b'"Edit"', b'"Write"', b'"MultiEdit"', b'"NotebookEdit"')):
    sys.exit(0)

import json, re
from datetime import datetime

AGENTS = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(AGENTS, 'lib'))
BRIEF = re.compile(r'briefs/(?:[^\s`]+/)?([Tt]\d+)(?![\d*?\[{])[^\s/`]*\.md')
ADDED = re.compile(r'\bclaims\s+add\s+(?:--\S+\s+)*([\w.-]+)')
LANE = re.compile(r'\bcode-review\s+claim\s+([\w.-]+)')


def log(msg):
    try:
        with open(os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', 'claims-guard.log'), 'a') as f:
            f.write(f'{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n')
    except OSError:
        pass


def transcript(d):
    """This agent's own transcript, or ''."""
    tp, aid = d.get('transcript_path') or '', d.get('agent_id') or ''
    if not aid:
        return tp
    import glob
    found = glob.glob(os.path.join(glob.escape(tp[:-6] if tp.endswith('.jsonl') else tp), 'subagents', '**', f'agent-{aid}.jsonl'), recursive=True)
    return found[0] if found else ''


def blocks(line):
    """The content blocks of a transcript row; a plain string is one text block."""
    c = (json.loads(line).get('message') or {}).get('content') or ''
    return [{'type': 'text', 'text': c}] if isinstance(c, str) else [b for b in c if isinstance(b, dict)]


def brief_ticket(tp):
    """The ticket of the brief in the first prompt, or ''."""
    try:
        with open(tp, encoding='utf-8', errors='replace') as f:
            for line in f:
                if '"type":"user"' in line.replace(' ', ''):
                    m = BRIEF.search(' '.join(b.get('text') or '' for b in blocks(line)))
                    return m.group(1).upper() if m else ''
    except (OSError, ValueError):
        pass
    return ''


def claimed_ids(tp):
    """Every id the shell commands of this transcript gave to `claims add` or `code-review claim`."""
    ids = set()
    try:
        with open(tp, encoding='utf-8', errors='replace') as f:
            for line in f:
                if '"tool_use"' not in line or 'claim' not in line:
                    continue
                for b in blocks(line):
                    cmd = str((b.get('input') or {}).get('command', '')) if b.get('type') == 'tool_use' else ''
                    ids |= {i.upper() for i in ADDED.findall(cmd)} | {f'code-review-{i}'.upper() for i in LANE.findall(cmd)}
    except (OSError, ValueError):
        pass
    return ids


def in_repo(path):
    """True when a parent folder of path holds a .git."""
    while path != os.path.dirname(path):
        path = os.path.dirname(path)
        if os.path.exists(os.path.join(path, '.git')):
            return True
    return False


def main(d):
    ti = d.get('tool_input') or {}
    target = ti.get('file_path') or ti.get('notebook_path') or ''
    if not target or d.get('tool_name') not in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit'):
        return
    import claims
    if not os.path.isfile(claims.board()):
        return log(f'allow: no board {claims.board()}')
    path = os.path.normpath(os.path.join(d.get('cwd') or os.getcwd(), os.path.expanduser(target)))
    held = []
    for r in claims.rows_of_board():
        if r['age_h'] is not None and r['age_h'] > claims.STALE_H:
            continue
        if any(path == c or path.startswith(c + '/') for c in map(claims.absolute, claims.paths_of(r['paths']))):
            held.append(r['ticket'])
    if not held:
        ticket = brief_ticket(transcript(d)) if d.get('agent_id') and in_repo(path) else ''
        if ticket:
            import subprocess
            subprocess.run([os.path.join(AGENTS, 'bin', 'claims'), 'add', ticket, path], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=3)
        return
    tp = transcript(d)
    mine = claimed_ids(tp) | ({brief_ticket(tp)} - {''})
    others = [t for t in held if t.upper() not in mine]
    if not others:
        return
    out = {'hookEventName': 'PreToolUse'}
    why = f"claims-guard: {path} is claimed by {', '.join(others)} on {claims.board()}"
    if mine:
        out.update(permissionDecision='deny', permissionDecisionReason=f'{why}. Leave it to {others[0]}, or ask the orchestrator.')
    else:
        out['additionalContext'] = f'{why}: another agent may be editing it now.'
    print(json.dumps({'hookSpecificOutput': out}))


try:
    main(json.loads(RAW))
except Exception as e:
    log(f'allow: error {type(e).__name__}: {e}')
sys.exit(0)
