#!/usr/bin/python3 -IS
"""Claude Code SubagentStop hook: block a ticket agent's handback (exit 2) until agent-verify left a green check.json (T419), and name once what `changed-lines` sees in the lines it changed (T2860); a hand-back that passes releases its claims."""
import glob, json, os, re, subprocess, sys

BRIEF = re.compile(r'([^\s`\'"(]*briefs/(?:[^\s`]+/)?([Tt]\d+)[^\s/`]*\.md)')
BIN = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'bin')
TOLD = re.compile(r'"content": ?"Stop hook feedback|because a SubagentStop hook blocked it')
LINES = 'Your changed lines, asked once: fix each, or say in your report why it stays.'
CHECK = re.compile(r'^\s*(?:[-*]\s*)?CHECK:\s*\S', re.M)


def transcript(hook):
    """The subagent's own transcript: the hook's path, else `<session>/subagents/**/agent-<id>.jsonl`."""
    p = hook.get('agent_transcript_path')
    if p:
        return p
    tp, aid = hook.get('transcript_path') or '', hook.get('agent_id') or ''
    found = glob.glob(os.path.join(glob.escape(tp[:-6] if tp.endswith('.jsonl') else tp), 'subagents', '**',
                                   f'agent-{aid}.jsonl'), recursive=True) if aid else []
    return found[0] if found else ''


def first_prompt(path):
    """Text of the first user message in a transcript."""
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            row = json.loads(line)
            if row.get('type') == 'user':
                c = row.get('message', {}).get('content', '')
                return c if isinstance(c, str) else ' '.join(b.get('text', '') for b in c if isinstance(b, dict))
    return ''


def verdict(hook, agent_work):
    """(exit code, reason) for one SubagentStop event."""
    if hook.get('stop_hook_active'):
        return 0, ''
    m = BRIEF.search(first_prompt(transcript(hook)))
    if not m:
        return 0, ''
    brief, ticket = os.path.expanduser(m.group(1)), m.group(2).upper()
    try:
        if not CHECK.search(open(brief, encoding='utf-8', errors='replace').read()):
            return 0, ''
    except OSError:
        return 0, ''
    path = os.path.join(agent_work, 'evidence', ticket, 'check.json')
    try:
        rec = json.load(open(path))
    except FileNotFoundError:
        return 2, f'{ticket}: no {path}. Run `agent-verify {brief}` before handback; report red as red.'
    except ValueError:
        return 2, f'{ticket}: {path} is not JSON. Re-run `agent-verify {brief}`.'
    if rec.get('ok') is not True:
        return 2, (f"{ticket}: CHECK is red (rc={rec.get('rc')}). Fix it and re-run `agent-verify {brief}`, "
                   'or hand back and report it red.')
    return 0, ''


def changed_lines(hook):
    """What `changed-lines` sees in this agent's work, '' when it was already told or there is nothing."""
    path = transcript(hook)
    if hook.get('stop_hook_active') or not path:
        return ''
    with open(path, encoding='utf-8', errors='replace') as f:
        if any(LINES in row and '"tool_use"' not in row and TOLD.search(row) for row in f):
            return ''
    p = subprocess.run([os.path.join(BIN, 'changed-lines'), '--agent', path], capture_output=True, text=True, timeout=4)
    return f'{LINES}\n{p.stdout}' if p.stdout else ''


def release(hook):
    """Drop the claim rows of this agent's ticket when it edited or claimed; its next edit claims again."""
    path = transcript(hook)
    m = BRIEF.search(first_prompt(path))
    with open(path, encoding='utf-8', errors='replace') as f:
        wrote = m and re.search(r'"name": ?"(?:Edit|Write|MultiEdit|NotebookEdit)"|claims add', f.read())
    if wrote:
        subprocess.run([os.path.join(BIN, 'claims'), 'done', m.group(2).upper()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)


def main():
    rc, why = 0, ''
    try:
        hook = json.load(sys.stdin)
        rc, why = verdict(hook, os.environ.get('AGENT_WORK') or os.path.expanduser('~/agent-work'))
        try:
            lines = changed_lines(hook)
        except Exception:
            lines = ''
        if lines:
            rc, why = 2, '\n'.join(filter(None, (why, lines)))
        if not rc:
            release(hook)
    except Exception:
        pass
    if why:
        print(why, file=sys.stderr)
    sys.exit(rc)


if __name__ == '__main__':
    main()
