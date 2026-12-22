"""The work-repo rule of bash-rules.py (T1251): which `git commit`/`git push` in a shell command targets a protected project."""
import os, re

PREFIX = re.compile(r'^(?:sudo|nice|nohup|timeout|env|exec|command|builtin|xargs|-\S*|\d+[smhd]?|\w+=.*)$', re.S)
PREFIX_ARG = {'-u', '-g', '--user', '--group', '-s', '--signal', '-k', '--kill-after', '-C', '--chdir', '-I'}
KEYWORD = {'do', 'then', 'else', 'elif', 'if', 'while', 'until', 'time', '{', '!'}
ASSIGN = re.compile(r'^\w+=.*$', re.S)
GIT_ENV = ('GIT_DIR', 'GIT_WORK_TREE')
GIT_OPT_ARG = {'-c', '--exec-path', '--namespace', '--config-env', '--super-prefix', '--list-cmds', '--attr-source'}
WORK_REASON = ('work-repo guard (T1251): protected project {}: `git {}` targets work repo {}; agents never commit or push '
               'there, the owner does it by hand. Read-only git (status, diff, log) is fine.')


def shell_words(cmd):
    """Words and operator tokens (; & | ( ) newline) of a shell command, quotes removed, heredoc bodies dropped."""
    toks, w, quoted, i, n, here = [], '', False, 0, len(cmd), []
    while i < n:
        c = cmd[i]
        if c in "'\"":
            j = cmd.find(c, i + 1)
            if j < 0:
                return None
            w, quoted, i = w + cmd[i + 1:j], True, j + 1
            continue
        if c == '\\' and i + 1 < n:
            w, i = w + cmd[i + 1], i + 2
            continue
        if c == '<' and cmd.startswith('<<', i) and not cmd.startswith('<<<', i):
            i += 2 + (cmd.startswith('-', i + 2))
            while i < n and cmd[i] in ' \t':
                i += 1
            j = i
            while j < n and cmd[j] not in ' \t\n;&|()<>':
                j += 1
            here.append(cmd[i:j].strip("'\""))
            i = j
            continue
        if c in ' \t\r;&|()\n':
            if w or quoted:
                toks.append(w)
            w, quoted = '', False
            if c not in ' \t\r':
                toks.append(c)
            if c == '\n':
                for d in here:
                    while i < n:
                        j = cmd.find('\n', i + 1)
                        j = n if j < 0 else j
                        line, i = cmd[i + 1:j].strip(), j
                        if line == d:
                            break
                here = []
            i += 1
            continue
        w, i = w + c, i + 1
    if w or quoted:
        toks.append(w)
    return toks


def at_command(toks, i):
    """True when toks[i] starts a command, past sudo, env, xargs and the like."""
    ops = set(';&|()\n')
    k = i - 1
    while k >= 0 and toks[k] not in ops and toks[k] not in KEYWORD and (
            PREFIX.match(toks[k]) or k > 0 and toks[k - 1] in PREFIX_ARG):
        k -= 1
    while k >= 0 and toks[k] in KEYWORD:
        k -= 1
    return k < 0 or toks[k] in ops


def args_of(toks, i):
    """Words after toks[i] up to the next operator token."""
    out = []
    for t in toks[i + 1:]:
        if t in ';&|()\n':
            break
        out.append(t)
    return out


def protected_repo(d):
    """The protected project (`protected match repo`, T1513) that dir d belongs to, else None."""
    import subprocess
    exe = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'bin', 'protected')
    r = subprocess.run([exe, 'match', 'repo', d], capture_output=True, text=True, timeout=5)
    return r.stdout.strip() if r.returncode == 0 else None


def resolve(base, p, env):
    """Absolute real path of p from dir base with $HOME and env's plain assignments expanded, None when unresolvable."""
    if p == '-':
        return None
    p = os.path.expanduser(re.sub(r'\$\{?(\w+)\}?', lambda m: env.get(m.group(1), m.group(0)), p))
    if '$' in p or '`' in p or base is None and not p.startswith('/'):
        return None
    return os.path.realpath(os.path.join(base or '/', p))


def git_writes(toks, cwd, env, depth=0):
    """(subcommand, target dir or None) of each git commit/push in toks, following cd, pushd, x=dir, export, declare -x, ( ) scopes, env -C, xargs, xargs -I, -C, --git-dir, GIT_DIR= and bash -c strings."""
    out, cur, scopes = [], cwd, []
    for i, t in enumerate(toks):
        if t == '(':
            scopes.append((dict(env), cur))
            continue
        if t == ')' and scopes:
            saved, cur = scopes.pop()
            env.clear()
            env.update(saved)
            continue
        if depth < 3 and 'git' in t and any(c in t for c in ' \n;&|'):
            out += git_writes(shell_words(t) or [], cur, env, depth + 1)
            continue
        if not at_command(toks, i):
            continue
        if ASSIGN.match(t):
            k, v = t.split('=', 1)
            env[k] = os.path.expanduser(v) if v.startswith('~') else v
            if 'export ' + k in env and all(ASSIGN.match(a) for a in args_of(toks, i)):
                env['export ' + k] = resolve(cur, env[k], env)
            continue
        args = args_of(toks, i)
        if t in ('export', 'unset', 'declare', 'typeset'):
            exported = t == 'export' or t != 'unset' and any(a.startswith('-') and 'x' in a for a in args)
            for a in args:
                if a.startswith('-'):
                    continue
                k, _, v = a.partition('=')
                if '=' in a:
                    env[k] = os.path.expanduser(v) if v.startswith('~') else v
                if k in GIT_ENV:
                    env.pop('export ' + k, None)
                    if exported and k in env:
                        env['export ' + k] = resolve(cur, env[k], env)
            continue
        if t in ('cd', 'pushd', 'popd'):
            args = [a for a in args if a == '-' or not a.startswith('-')]
            cur = None if t == 'popd' else resolve(cur, args[0], env) if args else os.path.expanduser('~')
            continue
        if os.path.basename(t) != 'git':
            continue
        k = i
        while k > 0 and toks[k - 1] not in ';&|()\n':
            k -= 1
        pre, base = toks[k:i], cur
        for n, a in enumerate(pre):
            if 'env' in pre[:n] and a in ('-C', '--chdir') and n + 1 < len(pre):
                base = resolve(base, pre[n + 1], env)
            elif 'env' in pre[:n] and a.startswith('--chdir='):
                base = resolve(base, a[8:], env)
        d = next((env['export ' + g] for g in GIT_ENV if 'export ' + g in env), base)
        for a in pre:
            if a.startswith(('GIT_DIR=', 'GIT_WORK_TREE=')):
                d = resolve(base, a.split('=', 1)[1], env)
        ph = next((a[2:] or ''.join(pre[n + 1:n + 2]) for n, a in enumerate(pre) if 'xargs' in pre[:n] and a.startswith('-I')), None)
        fed = args_of(toks[:k - 1][::-1], -1)[-2::-1] if ph and k > 1 and toks[k - 1] == '|' else []
        d0 = d
        for args in [[a.replace(ph, f) for a in args] for f in fed] or [args]:
            d, j = d0, 0
            while j < len(args) and args[j].startswith('-'):
                a = args[j]
                if a == '-C' and j + 1 < len(args):
                    d, j = resolve(d, args[j + 1], env), j + 2
                elif a in ('--git-dir', '--work-tree') and j + 1 < len(args):
                    d, j = resolve(base, args[j + 1], env), j + 2
                elif a.startswith(('--git-dir=', '--work-tree=')):
                    d, j = resolve(base, a.split('=', 1)[1], env), j + 1
                else:
                    j += 2 if a in GIT_OPT_ARG else 1
            if j < len(args) and args[j] in ('commit', 'push'):
                out.append((args[j], d))
    return out


def work_repo_git(cmd, cwd):
    """Deny reason when a git commit/push in cmd targets a dir in a protected repo, else None (unresolvable dirs are the git hooks' to judge)."""
    cwd = os.path.realpath(cwd if isinstance(cwd, str) and cwd else os.getcwd())
    for sub, d in git_writes(shell_words(cmd) or [], cwd, {'HOME': os.path.expanduser('~')}):
        p = protected_repo(d) if d else None
        if p:
            return WORK_REASON.format(p, sub, d)
    return None
