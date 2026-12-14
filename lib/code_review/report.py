"""After the swarm: enforce verified fixes, record seen verdicts, write findings.md and REPORT.md, then deliver once."""
import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import time

from .backups import manifest, restore
from .common import (AGENTS, BACKUPS, DATE, FIXTURE, HOME, ME, STATE, TOOLSMITH, TS_REL, absp, current_run, die, rel,
                     run_dir)

_core = importlib.util.spec_from_file_location(
    'audit_log', os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', 'hooks', 'audit-log.py'))
audit_log = importlib.util.module_from_spec(_core)
_core.loader.exec_module(audit_log)
redact = audit_log.redact

# Verdicts that keep a finding out of later weeks; deferred (skipped, capped, reverted, failed, unverified) comes back.
SKIP_VERDICTS = ('refuted', 'queued', 'staged', 'reported', 'retired', 'kept')
MIN_SESSION = 300  # a session shorter than this cannot have run the swarm
SEEN_VERDICT = {'fixed': 'fixed', 'retired': 'retired', 'queued': 'queued', 'staged': 'staged', 'kept': 'kept',
                'left': 'reported'}


def read_or_none(p):
    try:
        return open(p, errors='replace').read()
    except OSError:
        return None


def toolsmith_tamper(tid, run):
    """Why a toolsmith lane broke append-only ('' if not): the proposal keeps its earlier lines, BACKLOG.md only status words."""
    old_dir = os.path.join(BACKUPS, run, tid, 'files', TS_REL)
    live_dir = TOOLSMITH
    old, new = (read_or_none(os.path.join(d, 'proposals', tid + '.md')) for d in (old_dir, live_dir))
    if old is None or new is None or not new.startswith(old):
        return 'earlier lines of the proposal changed (or it was not backed up)'
    old, new = (read_or_none(os.path.join(d, 'BACKLOG.md')) for d in (old_dir, live_dir))
    cells = lambda line: [c for k, c in enumerate(line.split('|')) if k != 5]
    if old is None or new is None or len(old.splitlines()) != len(new.splitlines()) or \
            any(cells(a) != cells(b) for a, b in zip(old.splitlines(), new.splitlines())):
        return 'BACKLOG.md changed beyond a status word (or it was not backed up)'
    return ''


def enforce(items, run):
    """A 'fixed' item counts only with a VERIFIED backup (and, for a toolsmith item, append-only edits); else restored."""
    for i in items:
        if i.get('merged_into') or i.get('verdict') != 'confirmed':
            continue
        base = os.path.join(BACKUPS, run, str(i.get('id')))
        why = ''
        if i.get('status') == 'fixed':
            if not os.path.exists(os.path.join(base, 'VERIFIED')):
                why = f'no verified test record (code-review tests {i.get("id")} after)'
            elif i.get('kind') == 'toolsmith':
                why = toolsmith_tamper(str(i.get('id')), run)
        if why:
            restored = ''
            if os.path.isfile(os.path.join(base, 'MANIFEST.tsv')) and not os.path.exists(os.path.join(base, 'RESTORED')):
                restore(run, str(i.get('id')), auto=True)
                restored = '; its backup was restored'
            i['status'] = 'unverified'
            i['note'] = f'finish: {why}{restored}. ' + str(i.get('note') or '')
        if i.get('status') == 'already-fixed' and i.get('file') and not os.path.lexists(absp(i['file'])):
            i['status'] = 'deferred'
            i['note'] = 'the item was retired or moved before this fix ran; restoring it brings the defect back. ' + \
                str(i.get('note') or '')
    keeper = {i.get('id'): i for i in items if not i.get('merged_into')}
    for i in items:
        k = keeper.get(i.get('merged_into'))
        if k:
            i['status'], i['verdict'] = k.get('status'), k.get('verdict')


def kept_fixes(run):
    """One 'fixed' item per verified, unrestored backup of the run: what a session killed before the swarm returned kept."""
    items = []
    for base in sorted(glob.glob(os.path.join(BACKUPS, run, '*', 'VERIFIED'))):
        base = os.path.dirname(base)
        if os.path.exists(os.path.join(base, 'RESTORED')) or not os.path.isfile(os.path.join(base, 'MANIFEST.tsv')):
            continue
        paths = [r for _, r in manifest(base)]
        items.append({'id': os.path.basename(base), 'file': paths[0] if paths else '?', 'kind': 'recovered',
                      'title': f'verified fix {os.path.basename(base)} kept from its backup', 'verdict': 'confirmed',
                      'status': 'fixed', 'note': 'files: ' + ', '.join(paths)})
    return items


def cmd_finish(a):
    run = current_run() if not a.run else a.run
    rdir = run_dir(run)
    try:
        res = json.load(open(os.path.join(rdir, 'result.json')))
        items = res['items']
    except (OSError, ValueError, KeyError, TypeError) as e:
        die(f'result.json unreadable in {rel(rdir)}: {e}', 2)
    if res.get('error') and not items:
        items = res['items'] = kept_fixes(run)
        if items:
            json.dump(res, open(os.path.join(rdir, 'result.json'), 'w'))
    kept = [i for i in items if i.get('kind') == 'recovered']
    killed = f'killed before the swarm returned: {len(kept)} fixes kept, files: ' + \
        ', '.join(i['file'] for i in kept) if kept else ''
    enforce(items, run)
    main = [i for i in items if not i.get('merged_into')]
    found = int(res.get('found', len(main)))
    confirmed = [i for i in main if i.get('verdict') == 'confirmed']
    fixed = [i for i in confirmed if i.get('status') in ('fixed', 'already-fixed')]
    retired = [i for i in confirmed if i.get('status') == 'retired']
    left = [i for i in confirmed if i not in fixed and i not in retired]
    with open(os.path.join(STATE, 'seen.jsonl'), 'a') as fh:
        for i in items:
            st = i.get('status')
            v = 'unverified' if i.get('verdict') == 'unverified' else 'refuted' if i.get('verdict') != 'confirmed' else \
                'fixed' if st == 'already-fixed' else SEEN_VERDICT.get(st, 'deferred')
            fh.write(json.dumps({'key': i.get('key'), 'date': DATE, 'run': run, 'verdict': v,
                                 'title': i.get('title'), 'file': i.get('file')}) + '\n')
    by = {}
    for i in left:
        by[i.get('status') or 'left'] = by.get(i.get('status') or 'left', 0) + 1
    md = [f'# Code review — {run}', '',
          f'Found {found} · confirmed {len(confirmed)} · fixed {len(fixed)} · retired {len(retired)} · left {len(left)}', '']
    if res.get('error'):
        md += [f'**Run error:** {res["error"]}', '']
    if killed:
        md += [killed, '']

    def section(title, rows):
        if not rows:
            return
        md.extend([f'## {title}', ''])
        for i in rows:
            md.append(f'- **{i.get("title")}** — `{rel(absp(i.get("file", "?")))}` · {i.get("kind")} · '
                      f'votes {i.get("votes", "?")}' + (f' · {i.get("status")}' if i.get('status') else ''))
            for k in ('note', 'test', 'restore', 'queue'):
                if i.get(k):
                    md.append(f'  - {k}: {i[k]}')
        md.append('')
    section('Fixed', fixed)
    section('Retired', retired)
    section('Left for the owner or next week', left)
    section('Unverified (refuters gave no answer; back next week)', [i for i in main if i.get('verdict') == 'unverified'])
    section('Refuted', [i for i in main if i.get('verdict') not in ('confirmed', 'unverified')])
    section('Duplicate reports merged into the findings above', [i for i in items if i.get('merged_into')])
    doc = os.path.join(rdir, 'findings.md')
    open(doc, 'w').write(redact('\n'.join(md) + '\n'))
    lines = [f'found {found}', f'confirmed {len(confirmed)}', f'fixed {len(fixed)}', f'retired {len(retired)}',
             f'left {len(left)}' + (' (' + ', '.join(f'{k} {v}' for k, v in sorted(by.items())) + ')' if by else '')]
    unver = sum(i.get('verdict') == 'unverified' for i in main)
    if unver:
        lines.append(f'unverified {unver} (refuters gave no answer; back next week)')
    ran = []
    for i in fixed:
        try:
            ran.append(f'{i.get("id")} {json.load(open(os.path.join(BACKUPS, run, str(i.get("id")), "tests.after.json")))["files"]}')
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if ran:
        lines.append('test files per fix: ' + ', '.join(ran))
    ambient = (read_or_none(os.path.join(rdir, 'ambient.txt')) or '').split()
    if ambient:
        lines.append('red in the tree (red without the fix too): ' + ', '.join(ambient))
    if killed:
        lines.append(killed)
    with open(os.path.join(ME, 'REPORT.md'), 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    msg = (f'code-review: found {found}, confirmed {len(confirmed)}, fixed {len(fixed)}, retired {len(retired)}, '
           f'left {len(left)}' + (' (run error)' if res.get('error') else '') +
           (f' · killed: {len(kept)} fixes kept' if kept else ''))
    json.dump({'doc': doc, 'msg': msg, 'at': time.time()}, open(os.path.join(rdir, 'outbox.json'), 'w'))
    print('\n'.join(lines + ['publish and push: code-review deliver (run by the sandbox wrapper after the session)']))


def git(*args, text=True):
    return subprocess.run(['git', '-C', AGENTS, *args], capture_output=True, text=text)


def repo_kind():
    """'personal' for the real ~/agents repo, 'fixture' for a fixture repo whose remotes all live in the fixture, else ''."""
    top = git('rev-parse', '--show-toplevel').stdout.strip()
    if not top or os.path.realpath(top) != os.path.realpath(AGENTS):
        return ''
    if not FIXTURE:
        return 'personal'
    urls = git('remote', '-v').stdout.split()[1::3]
    return 'fixture' if all(os.path.realpath(u).startswith(os.path.realpath(HOME) + '/') for u in urls) else ''


def commit_fixes(run):
    """One commit per verified fix in ~/agents, then one push; a path another fix, an earlier or a later edit also changed is skipped."""
    if os.environ.get('CR_SANDBOX') or not repo_kind():
        return ''
    try:
        items = json.load(open(os.path.join(run_dir(run), 'result.json')))['items']
    except (OSError, ValueError, KeyError, TypeError):
        return ''
    bases = {os.path.dirname(m): manifest(os.path.dirname(m)) for m in glob.glob(os.path.join(BACKUPS, run, '*', 'MANIFEST.tsv'))
             if not os.path.exists(os.path.join(os.path.dirname(m), 'RESTORED'))}
    uses = {}
    for rows in bases.values():
        for _, r in rows:
            uses[r] = uses.get(r, 0) + 1
    root = os.path.realpath(AGENTS) + '/'
    done, skipped, failed = 0, [], []
    for i in items:
        base = os.path.join(BACKUPS, run, str(i.get('id')))
        if i.get('merged_into') or i.get('verdict') != 'confirmed' or i.get('status') != 'fixed' or base not in bases or \
                not os.path.exists(os.path.join(base, 'VERIFIED')):
            continue
        verified = os.path.getmtime(os.path.join(base, 'VERIFIED'))
        paths, new = [], []
        for kind, r in bases[base]:
            live = os.path.join(HOME, r)
            g = os.path.realpath(live)[len(root):]
            was = git('show', f'HEAD:{g}', text=False)
            ok = os.path.realpath(live).startswith(root) and uses[r] == 1 and kind != 'dir' and \
                not (os.path.lexists(live) and os.lstat(live).st_mtime > verified) and \
                (was.returncode != 0 if kind == 'absent' else
                 was.returncode == 0 and was.stdout == open(os.path.join(base, 'files', r), 'rb').read())
            if not ok:
                skipped.append(r)
            elif git('status', '--porcelain', '--', g).stdout.strip():
                paths.append(g)
                new += [g] if kind == 'absent' else []
        if not paths:
            continue
        title = re.sub(r'\s+', ' ', str(i.get('title') or ''))[:100]
        msg = f'{i["id"]}: {title}' if i.get('kind') == 'toolsmith' else f'code-review {run} {i["id"]}: {title}'
        if new:
            git('add', '--', *new)
        if git('commit', '-q', '-m', msg, '--', *paths).returncode:
            failed.append(str(i['id']))
        else:
            done += 1
    line = f'committed {done} · skipped {len(skipped)}' + (f' ({", ".join(skipped)})' if skipped else '')
    if failed:
        line += ' · commit failed: ' + ', '.join(failed)
    if done:
        p = git('push', '-q')
        if p.returncode:
            line += ' · push failed: ' + (p.stderr.strip().splitlines() or ['?'])[-1][:120]
    return line


def cmd_deliver(a):
    """Publish the findings doc and send the one weekly push; runs outside the sandbox, after the session."""
    rdir = run_dir()
    try:
        box = json.load(open(os.path.join(rdir, 'outbox.json')))
    except (OSError, ValueError):
        print(f'deliver: nothing to deliver in {rel(rdir)}')
        return
    mark = os.path.join(rdir, 'delivered')
    if os.path.exists(mark) and os.path.getmtime(mark) >= box.get('at', 0):
        print('deliver: already delivered')
        return
    done = os.path.join(rdir, 'committed')
    if not os.path.exists(done):
        open(done, 'w').write(commit_fixes(current_run()) + '\n')
    line = open(done).read().strip()
    if line:
        for p in (box['doc'], os.path.join(ME, 'REPORT.md')):
            open(p, 'a').write(line + '\n')
        box['msg'] += ' · ' + line.split(' (')[0].replace(' ·', ',')
    link = publish(box['doc'])
    sent = os.path.join(rdir, 'pushed')
    why = not_run(rdir, a.since) if a.since else ''
    if os.path.exists(sent):
        print(f'deliver: doc republished at {link}; push already sent for this run')
    else:
        notify(f'{box["msg"]} {link}'[:200], high=bool(why))
        open(sent, 'w').write(box['msg'] + '\n')
        print(f'deliver: published {link} · one push sent')
    open(mark, 'w').write(link + '\n')
    if why:
        die(f'the swarm did not run: {why}')


def not_run(rdir, since):
    """Why the session that began at since did not run the swarm, or '': an error result with nothing found, or under MIN_SESSION."""
    try:
        res = json.load(open(os.path.join(rdir, 'result.json')))
    except (OSError, ValueError):
        res = {}
    if isinstance(res, dict) and res.get('error') and not res.get('found'):
        return str(res['error'])[:120]
    if since and time.time() - since < MIN_SESSION:
        return f'the session ended after {int(time.time() - since)} s'
    return ''


def publish(doc):
    if FIXTURE:
        out = os.path.join(STATE, 'outbox')
        os.makedirs(out, exist_ok=True)
        shutil.copy(doc, os.path.join(out, 'published.md'))
        return f'https://fixture.invalid:8498/plans/code-review-{DATE}/'
    r = subprocess.run(['plan-publish', '--kind', 'report', '--slug', 'code-review', doc],
                       capture_output=True, text=True)
    url = (r.stdout.strip().splitlines() or [''])[-1]
    return re.sub(r'^http://([^/:]+):19998', r'https://\1:8498', url)


def notify(msg, high=False):
    if FIXTURE:
        os.makedirs(os.path.join(STATE, 'outbox'), exist_ok=True)
        with open(os.path.join(STATE, 'outbox', 'notify.log'), 'a') as fh:
            fh.write(('[high] ' if high else '') + msg + '\n')
        return
    subprocess.run(['notify-owner', '-t', 'code-review'] + (['-p', 'high'] if high else []) + [msg], check=False)
