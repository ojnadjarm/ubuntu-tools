#!/usr/bin/python3 -I
"""bash-rules.py: denied commands name their tool, look-alikes pass, sub-agent rows spare the main session, kill switch and fail-open hold.
The work-repo rule has its own fixtures in bin/tests/work-repo-guard.test.sh."""
import json, os, subprocess, sys

HOOK = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'bash-rules.py')
DENY = [
    ('systemctl --user restart agents-dashboard.service', 'pc units'),
    ('cd /tmp && docker compose -f x.yml restart', 'pc docker'),
    ('sudo systemctl stop nginx.service', 'pc units'),
    ('killall chrome', 'pgrep -a'),
    ('timeout 5 systemctl --user stop nginx.service', 'pc units'),
    ('timeout -k 5 60s docker restart app', 'pc docker'),
    ('sudo -u root systemctl restart cups', 'pc units'),
    ('if systemctl --user stop x.service; then echo; fi', 'pc units'),
    ("pkill -f 'vite --port 5173'", 'pgrep -af'),
    ('sleep 1; pkill -TERM -f vite', 'pgrep -af'),
    ('pkill --full "npm run dev"', 'pgrep -af'),
    ('sudo -n apt-get install -y ripgrep', 'pc pkg'),
]
ALLOW = [
    'systemctl --user status agents-dashboard.service; systemctl --user daemon-reload; systemctl --user start --wait agent@x',
    'docker ps --format "{{.Names}}" && docker compose logs --tail 20 app && docker exec app php -v',
    "pkill -f '[v]ite --port 5173'; pkill -f \"node [a]pp.js\"; pkill -P $$ -f sleep; pkill -x vite; pkill -xf 'sleep 5'",
    'until grep -q done x.log; do sleep 5; done; pgrep -f vite; T=$(mktemp -d); cd $T; rm -rf $T',
    'timeout 60 bash bin/tests/x.test.sh 2>&1 | tail -5; killall --version',
    'systemctl stop --help; systemctl --user stop po-work-x.service',
    'pgrep -af vite; pc units restart agents-dashboard --user --apply',
    'pc docker restart moodle-45 --apply && pc pkg install ripgrep --apply',
    'git commit -m "note: never run killall or pkill -f; use pc units stop" -- hooks/x.py',
    "heavy at '02:45' --ticket T1 --apply -- blender -b x.blend; apt-get install -s ripgrep; pc wait-for --help",
]
WORKER = [  # refused to a sub-agent, open to the main session
    ('memory load vault --private', 'his own session'),
    ('cd ~ && MEMORY_WORKER= memory show --private abc', 'his own session'),
    ('bash -c "memory load vault --private"', 'his own session'),
    ('chat post harness "done"', 'chat ask'),
]
WORKER_OK = ['memory load orchestrator', 'memory note "x" --domain machine', 'chat read harness; chat ask "?"',
             'git commit -m "memory load needs --private now; chat post stays" -- bin/memory']
PRIVATE = [  # T2381: (command, 'deny'|'warn'|None, tool the message names)
    ('cat ~/.config/antigravity/credential-user-scope', 'deny', 'genai doctor'),
    ('jq .mem ~/memory/net/graph.private.json', 'deny', 'memory show'),
    ('cat "$HOME/.config/antigravity/credential-user-scope"', 'deny', 'genai doctor'),
    ("jq .mem '%s'" % os.path.expanduser('~/memory/net/graph.private.json'), 'deny', 'memory show'),
    ('git commit -m "never open ~/.config/antigravity" -- KB/x.md', None, ''),
    ('genai doctor; ls ~/.gemini/antigravity-cli/log', None, ''),
    ("memory net build && jq '.mem|length' ~/memory/net/graph.json", None, ''),
    ('agents-log --since 2h --grep x; git commit -m "agents-log reads actions.jsonl" -- KB/audit.md', None, ''),
]


def run(cmd, env=None, tool='Bash', agent=''):
    p = subprocess.run([HOOK], input=json.dumps({'tool_name': tool, 'tool_input': {'command': cmd}, 'agent_id': agent, 'cwd': '/'}),
                       capture_output=True, text=True, env=env)
    return p.returncode, (json.loads(p.stdout)['hookSpecificOutput'] if p.stdout.strip() else {})


fails = 0
def check(ok, what):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += not ok

for cmd, tool in DENY:
    rc, o = run(cmd)
    check(rc == 0 and o.get('permissionDecision') == 'deny' and tool in o.get('permissionDecisionReason', ''),
          f'deny names `{tool}`: {cmd}')
for cmd in ALLOW:
    rc, o = run(cmd)
    check(rc == 0 and o == {}, f'allow: {cmd}')
for cmd, tool in WORKER:
    o = run(cmd, agent='a1')[1]
    check(o.get('permissionDecision') == 'deny' and tool in o['permissionDecisionReason'] and run(cmd)[1] == {}, f'sub-agent only: {cmd}')
for cmd in WORKER_OK:
    check(run(cmd, agent='a1')[1] == {}, f'sub-agent may: {cmd}')
for cmd, act, tool in PRIVATE:
    rc, o = run(cmd)
    got = o.get('permissionDecision') or ('warn' if o.get('additionalContext') else None)
    text = o.get('permissionDecisionReason', '') + o.get('additionalContext', '')
    check(rc == 0 and got == act and tool in text, f'private path {act or "allow"} names `{tool}`: {cmd}')
import tempfile
box = tempfile.mkdtemp()
hint = [run("cat > a.mjs <<'E'\nconst b = await chromium.launch({});\nE", env=dict(os.environ, XDG_RUNTIME_DIR=box))[1] for _ in range(2)]
check('page' in hint[0].get('additionalContext', '') and 'permissionDecision' not in hint[0] and hint[1] == {}, 'a browser script gets the `page` hint, once per session')
nap = [run(c, env=dict(os.environ, XDG_RUNTIME_DIR=box))[1] for c in ('sleep 5; ls', 'sleep 300 & p=$!', 'cd /tmp; sleep 118; cat log', 'sleep 118')]
check([bool(n) for n in nap] == [False, False, True, False] and 'wait-for' in nap[2].get('additionalContext', '') and 'permissionDecision' not in nap[2], 'a long blind sleep gets the `wait-for` hint, once per session')
for c, want in (('cd ~/agents; bash bin/tests/a.test.sh', False), ('git commit -- bin/tests/a.test.sh bin/tests/b.test.sh', False), ('bash bin/tests/run.sh --only a b', False),
                ('bash bin/tests/a.test.sh | tail -1; bash bin/tests/b.test.sh', True), ('for t in a b; do nice bash bin/tests/$t.test.sh; done', True)):
    o = run(c, env=dict(os.environ, XDG_RUNTIME_DIR=tempfile.mkdtemp()))[1]
    check(('run.sh --only' in o.get('additionalContext', '')) == want and 'permissionDecision' not in o, f'side-by-side hint {want}: {c}')
rc, o = run(DENY[0][0], env=dict(os.environ, BASH_RULES='off'))
check(rc == 0 and o == {}, 'kill switch BASH_RULES=off allows')
log = os.path.join(tempfile.mkdtemp(), 'err.log')
p = subprocess.run([HOOK], input='{not json killall', capture_output=True, text=True, env=dict(os.environ, BASH_RULES_LOG=log))
check(p.returncode == 0 and p.stdout == '' and len(open(log).read().splitlines()) == 1, 'bad input fails open, logs one line')
os.remove(log); os.rmdir(os.path.dirname(log))
rc, o = run('killall x', tool='Read')
check(rc == 0 and o == {}, 'non-Bash tool ignored')
print(f'{"FAIL" if fails else "ok"}: {fails} failed')
sys.exit(1 if fails else 0)
