#!/usr/bin/python3 -IS
"""Claude Code PreToolUse hook (Edit/Write/MultiEdit/NotebookEdit): deny an edit under another ticket's live claim on ~/agents/FILE-CLAIMS.md (T2379).

Own ticket: the brief `briefs/T<n>-….md` named in the agent's first prompt. Live: pinned, or younger than CLAIMS_STALE_H (48 h).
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
from datetime import datetime, timedelta

BRIEF = re.compile(r'briefs/(?:[^\s`]+/)?([Tt]\d+)[^\s/`]*\.md')
PIN = re.compile(r'\b(pin|pinned|do not move)\b', re.I)
WORD = re.compile(r'(?:\{[^}]*\}|[^,\s{])+')


def log(msg):
    try:
        with open(os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', 'claims-guard.log'), 'a') as f:
            f.write(f'{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n')
    except OSError:
        pass


def paths_of(field, base):
    """Absolute paths of a board paths field (same rules as bin/claims: `{a,b}` expanded, globs cut to their dir)."""
    words, out = WORD.findall(field), []
    while words:
        w = words.pop()
        m = re.search(r'\{([^}]*)\}', w)
        if m:
            words += [w[:m.start()] + a + w[m.end():] for a in m.group(1).split(',')]
            continue
        g = re.search(r'[*?\[]', w)
        if g:
            w = w[:g.start()].rpartition('/')[0] or '.'
        out.append(os.path.normpath(os.path.join(base, os.path.expanduser(w))))
    return out


def since(field):
    """The youngest moment a `since` field can mean (a bare date is the end of that day), or None; no strptime: it costs 2 ms."""
    m = re.fullmatch(r'(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d))?', field.strip())
    if not m:
        return None
    y, mo, d, h, mi = (int(x) if x else None for x in m.groups())
    return datetime(y, mo, d, h, mi) if h is not None else datetime(y, mo, d) + timedelta(days=1)


def own_ticket(d):
    """The ticket of the brief in this agent's first prompt, or ''."""
    tp, aid = d.get('transcript_path') or '', d.get('agent_id') or ''
    if aid:
        import glob
        found = glob.glob(os.path.join(glob.escape(tp[:-6] if tp.endswith('.jsonl') else tp), 'subagents', '**', f'agent-{aid}.jsonl'), recursive=True)
        tp = found[0] if found else ''
    try:
        with open(tp, encoding='utf-8', errors='replace') as f:
            for line in f:
                if '"type":"user"' not in line.replace(' ', ''):
                    continue
                c = json.loads(line).get('message', {}).get('content', '')
                c = c if isinstance(c, str) else ' '.join(b.get('text', '') for b in c if isinstance(b, dict))
                m = BRIEF.search(c)
                return m.group(1).upper() if m else ''
    except (OSError, ValueError):
        pass
    return ''


def holders(path, board):
    """Tickets whose live claim covers PATH."""
    stale_h = max(24, int(os.environ.get('CLAIMS_STALE_H', '48')))
    now, base, out = datetime.now(), os.path.dirname(os.path.abspath(board)), []
    for line in open(board, encoding='utf-8', errors='replace').read().splitlines():
        if not line.startswith('- '):
            continue
        parts = [p.strip() for p in line[2:].split(' · ')]
        if len(parts) < 3:
            continue
        t = since(parts[-1])
        if not PIN.search(line) and t is not None and (now - t).total_seconds() / 3600 > stale_h:
            continue
        if any(path == c or path.startswith(c + '/') for c in paths_of(parts[1], base)):
            out.append(parts[0].upper())
    return out


try:
    d = json.loads(RAW)
    ti = d.get('tool_input') or {}
    target = ti.get('file_path') or ti.get('notebook_path') or ''
    board = os.environ.get('CLAIMS_FILE') or os.path.expanduser('~/agents/FILE-CLAIMS.md')
    if target and d.get('tool_name') in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit'):
        if not os.path.isfile(board):
            log(f'allow: no board {board}')
            sys.exit(0)
        path = os.path.normpath(os.path.join(d.get('cwd') or os.getcwd(), os.path.expanduser(target)))
        held = holders(path, board)
        mine = own_ticket(d) if held else ''
        held = [t for t in held if t != mine]
        if held:
            why = (f"claims-guard: {path} is claimed by {', '.join(held)} on {board}. Leave it to {held[0]}, or ask the "
                   f"orchestrator; your own work needs `claims add {mine or 'T<n>'} <paths>` first (kill switch CLAIMS_GUARD_OFF=1).")
            print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                     'permissionDecisionReason': why}}))
except SystemExit:
    raise
except Exception as e:
    log(f'allow: error {type(e).__name__}: {e}')
sys.exit(0)
