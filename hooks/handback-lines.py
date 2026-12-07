#!/usr/bin/python3 -IS
"""PreToolUse hook on SubagentHandback (T2426): deny a report of more than 6 non-empty lines and say how many it has."""
import json, sys

LIMIT = 6

try:
    ev = json.load(sys.stdin)
    if ev.get('tool_name') == 'SubagentHandback':
        n = sum(1 for l in str((ev.get('tool_input') or {}).get('message', '')).splitlines() if l.strip())
        if n > LIMIT:
            print(json.dumps({'hookSpecificOutput': {
                'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                'permissionDecisionReason': f'handback-lines: the report has {n} lines; send it again in at most '
                                            f'{LIMIT} non-empty lines (result first, numbers).'}}))
except Exception:
    pass
