"""Which test files name a changed file. CLI: covering.py ROOT, test paths on stdin: the changed files of ROOT's git tree, the tests that name each."""
import os
import re
import subprocess
import sys


def read(root, tests):
    """{path: text} of the test files that exist under ROOT."""
    return {t: open(os.path.join(root, t), errors='replace').read() for t in tests if os.path.isfile(os.path.join(root, t))}


def covering(p, suite):
    """Files of SUITE for repo path P: itself when it is one, those named after its stem, those naming it."""
    if p in suite:
        return [p]
    b = os.path.basename(p)
    stem = b.split('.')[0]
    name = b if os.path.dirname(p) in ('bin', 'hooks') else '/'.join(p.split('/')[-2:])  # a bare `run` or `state.py` names too much
    rx = re.compile(r'(?<![\w.-])' + re.escape(name) + r'(?![\w-])')
    own = re.compile(re.escape(stem) + r'[._-]')
    return [t for t, text in suite.items()
            if name in text and rx.search(text) or len(stem) >= 4 and own.match(re.sub(r'^test_', '', os.path.basename(t)))]


def split(files, suite):
    """(the tests that name FILES, the files no test names)."""
    got = {f: covering(f, suite) for f in files}
    return sorted({t for ts in got.values() for t in ts}), [f for f in files if not got[f]]


def main(root):
    git = subprocess.run(['git', '-C', root, 'status', '--porcelain', '-z', '--no-renames'], capture_output=True, text=True)
    if git.returncode:
        print('run.sh: not a git repo, so no changed files; --only <test>... runs tests, --all every one')
        return
    paths = [e[3:] for e in git.stdout.split('\0') if e]
    files, dirs = [p for p in paths if not p.endswith('/')], [p for p in paths if p.endswith('/')]
    suite = read(root, sys.stdin.read().split('\n'))
    bare = split(files, suite)[1]
    for f in files:
        if f not in bare:
            print(f'{f}: {" ".join(covering(f, suite))}')
    if bare:
        print(f'no test names: {" ".join(bare)}')
    if dirs:
        print(f'new folders, not looked into: {" ".join(dirs)}')
    print('nothing was run. Yours: bash bin/tests/run.sh --only <test>... (side by side); the night runs --all')


if __name__ == '__main__':
    main(sys.argv[1])
