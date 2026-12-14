"""Fix-lane gates: area tests before/after a fix, lint for areas without tests, and the post-session cleanup."""
import argparse
import datetime as dt
import fcntl
import fnmatch
import glob
import json
import os
import hashlib
import re
import shlex
import shutil
import subprocess
import sys
import time

from .backups import displace, manifest, restore, retired_now
from .claims import drop_rows
from .common import AGENTS, AREAS, BACKUPS, HOME, SKILLS, STATE, current_run, die, locked, rel, run_dir, test_exists
from .policy import skill_policy
from .report import cmd_finish


def areas_of(paths):
    keys = []
    for p in paths:
        for key, roots, _ in AREAS:
            if any(p == os.path.join(HOME, r) or p.startswith(os.path.join(HOME, r) + '/') for r in roots) \
                    and key not in keys:
                keys.append(key)
    return keys


def area_tests(keys):
    cmds = []
    for key, _, tests in AREAS:
        if key in keys:
            cmds += [t for t in tests if t not in cmds and test_exists(t)]
    return cmds


SUITE = 'bash agents/bin/tests/run.sh'
SELECTED = ('bin', 'plumbing', 'dashboard')  # areas whose files the fleet suite's homes test
HOMES = ('bin/tests/*.test.sh', 'bin/tests/*.test.py', 'hooks/*.test.py', 'adapters/*/hooks/*.test.py',
         'dashboard/tests/test_*.py', 'dashboard/tests/test_*.js')  # run.sh's list()


def covering(p, suite):
    """Suite files for agents-relative path P: itself if a suite file, those named after its stem, those naming it."""
    if any(fnmatch.fnmatchcase(p, h) and p.count('/') == h.count('/') for h in HOMES):
        return [p]
    b = os.path.basename(p)
    stem = b.split('.')[0]
    name = b if os.path.dirname(p) in ('bin', 'hooks') else '/'.join(p.split('/')[-2:])  # a bare `run` or `state.py` names too much
    rx = re.compile(r'(?<![\w.-])' + re.escape(name) + r'(?![\w-])')
    own = re.compile(re.escape(stem) + r'[._-]')
    return [t for t, text in suite.items()
            if rx.search(text) or len(stem) >= 4 and own.match(re.sub(r'^test_', '', os.path.basename(t)))]


def gate(rows):
    """Test commands for a fix: run.sh --only on the suite files covering its touched files; a file none covers adds its area's tests."""
    suite = {}
    for h in HOMES:
        for t in sorted(glob.glob(h, root_dir=AGENTS)):
            suite[t] = open(os.path.join(AGENTS, t), errors='replace').read()
    picked, keys = [], []
    for _, r in rows:
        k = areas_of([os.path.join(HOME, r)])
        if not k:
            continue
        got = covering(r[len('agents/'):], suite) if k[0] in SELECTED else []
        picked += [t for t in got if t not in picked]
        if not got and k[0] not in keys:
            keys.append(k[0])
    cmds = area_tests(keys)
    if picked and SUITE not in cmds and test_exists(SUITE):
        pat = picked[0] if len(picked) == 1 else '@(' + '|'.join(picked) + ')'
        cmds.insert(0, f'{SUITE} --only {shlex.quote(pat)}')
    return cmds


def files_run(out):
    """Test files the commands ran: each run.sh summary's total, 1 per other test command, 0 for a lint."""
    n = 0
    for block in re.split(r'^\$ ', out, flags=re.M)[1:]:
        cmd = block.split('\n', 1)[0]
        m = re.findall(r'^(?:PASS|FAIL) \d+/(\d+) files in', block, re.M)
        n += int(m[-1]) if m else 0 if 'run.sh' in cmd or 'code-review lint' in cmd else 1
    return n


def fail_lines(out):
    """Failing-test lines keyed `file: text`, with numbers, temp paths and hex runs masked so only the failure counts."""
    fails, cur = set(), None
    for l in out.splitlines():
        if l.startswith('$ '):
            cur = None
        m = re.match(r'--- (\S+) \(failure', l)
        if m:
            cur = m.group(1)
            continue
        if not re.search(r'\bFAIL|\bERROR\b|Error:|Traceback', l) or re.match(r'(ok|OK|PASS|pass)\b', l.strip()):
            continue
        m = re.match(r'FAIL (\S+\.(?:sh|py|js)) ', l) or re.match(r'FAILED (tests/\S+?\.py)', l)
        f = ('dashboard/' if m and l.startswith('FAILED') else '') + m.group(1) if m else cur
        t = l.strip()
        for pat, to in ((r'--user-data-dir \S+', '--user-data-dir #'), (r'/tmp/\S+', '/tmp/#'), (r'tmp\.[A-Za-z0-9]+', 'tmp.#'),
                        (r'\b[0-9a-f]{6,}\b', '#'), (r'\d+(\.\d+)?', '#')):
            t = re.sub(pat, to, t)
        fails.add((f + ': ' if f else '') + t[:160])
    return sorted(fails)


def file_of(fail):
    m = re.match(r'(\S+\.(?:sh|py|js)): ', fail)
    return m.group(1) if m else None


def run_tests(cmds, timeout=1200):
    me = f'{sys.executable} {os.path.abspath(sys.argv[0])} '
    out, rc = [], 0
    for c in cmds:
        c = me + c[len('code-review '):] if c.startswith('code-review ') else c
        try:
            r = subprocess.run(['bash', '-c', c], cwd=HOME, capture_output=True, text=True, timeout=timeout)
            out.append(f'$ {c}\n{r.stdout}{r.stderr}rc={r.returncode}\n')
            rc = rc or r.returncode
        except subprocess.TimeoutExpired:
            out.append(f'$ {c}\nFAIL timeout after {timeout} s\n')
            rc = rc or 124
    return rc, ''.join(out)


def digest(p):
    """sha256 of a file, a symlink target or a whole dir tree; None when absent."""
    if not os.path.lexists(p):
        return None
    h = hashlib.sha256()
    if os.path.islink(p):
        h.update(os.readlink(p).encode())
    elif os.path.isdir(p):
        for d, ds, fs in os.walk(p):
            ds.sort()
            for f in sorted(fs + [x for x in ds if os.path.islink(os.path.join(d, x))]):
                h.update(os.path.relpath(os.path.join(d, f), p).encode() + b'\0' + (digest(os.path.join(d, f)) or '').encode())
    else:
        h.update(open(p, 'rb').read())
    return h.hexdigest()


def without_fix(base, rows, files, budget=300):
    """Run each file once on the pre-fix tree, then put the fix back; red files, or None if the fix came back changed."""
    aside = os.path.join(base, 'without-fix')
    sums = {r: digest(os.path.join(HOME, r)) for _, r in rows}
    red, end, swapped = [], time.time() + budget, []
    try:
        for kind, r in rows:
            dst = os.path.join(HOME, r)
            swapped.append((kind, r))
            if os.path.lexists(dst):
                os.makedirs(os.path.dirname(os.path.join(aside, r)), exist_ok=True)
                shutil.move(dst, os.path.join(aside, r))
            src = os.path.join(base, 'files', r)
            if kind == 'dir':
                shutil.copytree(src, dst, symlinks=True)
            elif kind == 'file':
                shutil.copy2(src, dst, follow_symlinks=False)
        for f in files[:5]:
            left = int(end - time.time())
            if left <= 0:
                break
            r, o = run_tests([f'bash agents/bin/tests/run.sh --only {shlex.quote(f)}'], left)
            open(os.path.join(base, 'tests.after.log'), 'a').write('# without the fix\n' + o)
            if r:
                red.append(f)
    finally:
        for kind, r in swapped:
            dst, fix = os.path.join(HOME, r), os.path.join(aside, r)
            if sums[r] is not None and not os.path.lexists(fix):
                continue  # never moved aside: the live item is still the fix
            if kind == 'absent' and os.path.lexists(dst):
                displace(dst, base)
            elif os.path.isdir(dst) and not os.path.islink(dst):
                shutil.rmtree(dst)
            elif os.path.lexists(dst):
                os.unlink(dst)
            if os.path.lexists(fix):
                shutil.move(fix, dst)
    return red if all(digest(os.path.join(HOME, r)) == s for r, s in sums.items()) else None


def cmd_tests(a):
    """Run the area tests for a backed-up finding, serialized across lanes; `after` marks the backup VERIFIED or not."""
    base = os.path.join(BACKUPS, current_run(), a.id)
    if not os.path.isfile(os.path.join(base, 'MANIFEST.tsv')):
        die(f'no backup at {rel(base)}: run code-review backup {a.id} <paths> first', 2)
    rows = manifest(base)
    mine = open(os.path.join(base, f'tests.{a.phase}.lock'), 'w')
    try:
        fcntl.flock(mine, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        die(f'tests {a.id} {a.phase} is already running (an earlier call, maybe moved to the background): wait for that '
            f'call and read its output; a second call would run the whole suite again', 6)
    cmds = gate(rows)
    rc, out = locked(os.path.join(STATE, 'tests'), lambda: run_tests(cmds))
    open(os.path.join(base, f'tests.{a.phase}.log'), 'w').write(out)
    fails = fail_lines(out)
    files = files_run(out)
    json.dump({'rc': rc, 'fails': fails, 'cmds': cmds, 'files': files}, open(os.path.join(base, f'tests.{a.phase}.json'), 'w'))
    if a.phase == 'before':
        print(f'baseline: rc {rc}, {len(fails)} failing line(s) · {files} test file(s) · {len(cmds)} command(s)')
        return
    try:
        before = json.load(open(os.path.join(base, 'tests.before.json')))
    except (OSError, ValueError):
        die(f'no baseline: run code-review tests {a.id} before, before the fix', 2)
    new = [f for f in fails if f not in before['fails']]
    if rc and not before['rc'] and not new:
        new = [f'rc {rc} (baseline rc 0)']
    touched = {r for _, r in rows}
    stems = {os.path.basename(r).split('.')[0] for r in touched}

    def own(f):
        b = os.path.basename(f)
        return 'agents/' + f in touched or any((b[5:] if b.startswith('test_') else b).startswith(s) for s in stems)
    outside = sorted({file_of(f) for f in new if file_of(f) and not own(file_of(f))})

    def rerun():
        green, red, end = [], [], time.time() + 300
        for f in outside[:5]:
            left = int(end - time.time())
            if left <= 0:
                break
            r, o = run_tests([f'bash agents/bin/tests/run.sh --only {shlex.quote(f)}'], left)
            open(os.path.join(base, 'tests.after.log'), 'a').write(o)
            (red if r else green).append(f)
        return green, without_fix(base, rows, red) if red else []
    green, red_without = locked(os.path.join(STATE, 'tests'), rerun)
    flaky = [f for f in new if file_of(f) in green]
    ambient = [f for f in new if file_of(f) in (red_without or []) and f not in flaky]
    new_real = [f for f in new if f not in flaky and f not in ambient]
    masked = sum(1 for f in fails if '/tmp/#' in f or 'tmp.#' in f or '--user-data-dir #' in f)
    json.dump({'rc': rc, 'fails': fails, 'cmds': cmds, 'files': files, 'new_real': new_real, 'flaky': flaky,
               'ambient': ambient, 'masked': masked}, open(os.path.join(base, 'tests.after.json'), 'w'))
    amb_files = sorted({file_of(f) for f in ambient})
    note = ''.join(f'\nflaky (green on one re-run): {f}' for f in flaky[:10]) + \
        ''.join(f'\nambient (red without the fix too): {f}' for f in amb_files)
    if amb_files:
        os.makedirs(run_dir(), exist_ok=True)
        listed = os.path.join(run_dir(), 'ambient.txt')
        have = open(listed).read().split() if os.path.isfile(listed) else []
        open(listed, 'a').write(''.join(f + '\n' for f in amb_files if f not in have))
    gone = [r for k, r in rows if k in ('file', 'dir') and not os.path.lexists(os.path.join(HOME, r)) and not retired_now(r)]
    why = [f'new failure: {f}' for f in new_real] + [f'deleted {r}: removal goes through code-review retire' for r in gone] + \
        (['the without-fix run did not put the fix back byte-identical'] if red_without is None else [])
    mark = os.path.join(base, 'VERIFIED')
    if why:
        if os.path.exists(mark):
            os.unlink(mark)
        print('NOT verified\n' + '\n'.join(why[:10]) + note)
        sys.exit(5)
    open(mark, 'w').write(f'{dt.datetime.now().isoformat(timespec="seconds")}\n')
    print(f'verified: no new failures in {files} test file(s) ({len(fails)} failing line(s) after, {len(flaky)} flaky, '
          f'{len(amb_files)} ambient), '
          f'nothing deleted outside code-review retire' + note)


def cmd_lint(a):
    """Checks for areas without a test suite: skills need name+description frontmatter; guide INDEX slugs need a file."""
    bad = []
    if a.what == 'skills' and os.path.isdir(SKILLS):
        for d in sorted(os.listdir(SKILLS)):
            if skill_policy(d) != 'edit' or not os.path.isdir(os.path.join(SKILLS, d)):
                continue
            f = os.path.join(SKILLS, d, 'SKILL.md')
            try:
                m = re.match(r'---\n(.*?)\n---', open(f, errors='replace').read(), re.S)
            except OSError:
                bad.append(f'FAIL skill {d}: no SKILL.md')
                continue
            if not m or not re.search(r'^name:\s*\S', m.group(1), re.M) or \
                    not re.search(r'^description:\s*\S', m.group(1), re.M):
                bad.append(f'FAIL skill {d}: frontmatter needs name and description')
    elif a.what == 'guides':
        g = os.path.join(AGENTS, 'KB', 'guides')
        try:
            for line in open(os.path.join(g, 'INDEX.md')):
                m = re.match(r'- ([\w.-]+) — ', line)
                if m and not os.path.isfile(os.path.join(g, m.group(1) + '.md')):
                    bad.append(f'FAIL guide index: {m.group(1)}.md does not exist')
        except OSError:
            pass
    print('\n'.join(bad) if bad else f'lint {a.what}: ok')
    sys.exit(1 if bad else 0)


def cmd_cleanup(a):
    """Drop leftover code-review claim rows and restore every backup of this run that was never verified."""
    n = drop_rows(lambda l: l.startswith('- code-review-'))
    run = current_run()
    done = []
    for base in sorted(glob.glob(os.path.join(BACKUPS, run, '*'))):
        if not os.path.isfile(os.path.join(base, 'MANIFEST.tsv')):
            continue
        if os.path.exists(os.path.join(base, 'VERIFIED')) or os.path.exists(os.path.join(base, 'RESTORED')):
            continue
        mine = {r for _, r in manifest(base)}
        later = [o for o in glob.glob(os.path.join(BACKUPS, run, '*', 'VERIFIED'))
                 if os.path.getmtime(os.path.dirname(o)) > os.path.getmtime(base)
                 and mine & {r for _, r in manifest(os.path.dirname(o))}]
        if later:
            print(f'cleanup: kept {os.path.basename(base)}: a later verified fix covers the same path(s)')
            continue
        restore(run, os.path.basename(base), auto=True)
        done.append(os.path.basename(base))
    print(f'cleanup: {n} stale claim row(s) dropped · {len(done)} unverified backup(s) restored'
          + (f' ({", ".join(done)})' if done else ''))
    rdir = run_dir(run)
    if os.path.isfile(os.path.join(rdir, 'args.json')) and not os.path.isfile(os.path.join(rdir, 'result.json')):
        kept = len(glob.glob(os.path.join(BACKUPS, run, '*', 'VERIFIED')))
        json.dump({'found': 0, 'items': [], 'error': f'the session ended before the swarm returned (timeout or crash); '
                   f'{len(done)} unverified edit(s) restored, {kept} verified fix(es) kept'},
                  open(os.path.join(rdir, 'result.json'), 'w'))
        cmd_finish(argparse.Namespace(run=run))
