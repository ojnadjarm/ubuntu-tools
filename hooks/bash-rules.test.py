#!/usr/bin/python3 -I
"""bash-rules.py: 6 denied commands each name their tool, 6 look-alikes pass, warn rows name theirs, kill switch and fail-open hold."""
import json, os, subprocess, sys

HOOK = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'bash-rules.py')
DENY = [
    ('systemctl --user restart agents-dashboard.service', 'pc units'),
    ('cd /tmp && docker compose -f x.yml restart', 'pc docker'),
    ('sudo systemctl stop nginx.service', 'pc units'),
    ('killall chrome', 'pgrep -a'),
    ('systemd-run --user --on-calendar="02:45" -- blender -b x.blend', 'heavy at'),
    ('sudo -n apt-get install -y ripgrep', 'pc pkg'),
]
ALLOW = [
    'systemctl --user status agents-dashboard.service; systemctl --user daemon-reload; systemctl --user start --wait agent@x',
    'docker ps --format "{{.Names}}" && docker compose logs --tail 20 app && docker exec app php -v',
    'pgrep -af vite; pc units restart agents-dashboard --user --apply',
    'pc docker restart moodle-45 --apply && pc pkg install ripgrep --apply',
    'git commit -m "note: never run killall or pkill -f; use pc units stop" -- hooks/x.py',
    "heavy at '02:45' --ticket T1 --apply -- blender -b x.blend; apt-get install -s ripgrep; pc wait-for --help",
]
WARN = [('timeout 60 bash bin/tests/x.test.sh 2>&1 | tail -5', 'PIPESTATUS'), ("pkill -f '[v]ite --port 5173'", 'pgrep -af')]
PRIVATE = [  # T2381: (command, 'deny'|'warn'|None, tool the message names)
    ('cat ~/.config/antigravity/credential-user-scope', 'deny', 'genai doctor'),
    ('jq .mem ~/memory/net/graph.private.json', 'deny', 'memory show'),
    ('tail -n 50 ~/agents/log/actions.jsonl | jq .kind', 'warn', 'agents-log'),
    ('genai doctor; ls ~/.gemini/antigravity-cli/log', None, ''),
    ("memory net build && jq '.mem|length' ~/memory/net/graph.json", None, ''),
    ('agents-log --since 2h --grep x; git commit -m "agents-log reads actions.jsonl" -- KB/audit.md', None, ''),
]


def run(cmd, env=None, tool='Bash'):
    p = subprocess.run([HOOK], input=json.dumps({'tool_name': tool, 'tool_input': {'command': cmd}}),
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
for cmd, tool in WARN:
    rc, o = run(cmd)
    check(rc == 0 and 'permissionDecision' not in o and tool in o.get('additionalContext', ''), f'warn names `{tool}`: {cmd}')
for cmd, act, tool in PRIVATE:
    rc, o = run(cmd)
    got = o.get('permissionDecision') or ('warn' if o.get('additionalContext') else None)
    text = o.get('permissionDecisionReason', '') + o.get('additionalContext', '')
    check(rc == 0 and got == act and tool in text, f'private path {act or "allow"} names `{tool}`: {cmd}')
rc, o = run(DENY[0][0], env=dict(os.environ, BASH_RULES='off'))
check(rc == 0 and o == {}, 'kill switch BASH_RULES=off allows')
import tempfile
log = os.path.join(tempfile.mkdtemp(), 'err.log')
p = subprocess.run([HOOK], input='{not json killall', capture_output=True, text=True, env=dict(os.environ, BASH_RULES_LOG=log))
check(p.returncode == 0 and p.stdout == '' and len(open(log).read().splitlines()) == 1, 'bad input fails open, logs one line')
os.remove(log); os.rmdir(os.path.dirname(log))
rc, o = run('killall x', tool='Read')
check(rc == 0 and o == {}, 'non-Bash tool ignored')
print(f'{"FAIL" if fails else "ok"}: {fails} failed')
sys.exit(1 if fails else 0)
