"""A finding's claim on FILE-CLAIMS.md, written by the one `claims` program; and who else holds a path."""
import os
import subprocess

import claims as board

from .common import AW_REL, CLAIMS, FIXTURE, HOME, absp, die, rel

PROGRAM = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', 'bin', 'claims')
os.environ['CLAIMS_FILE'] = CLAIMS
if FIXTURE:
    os.environ['CLAIMS_SNAP'] = os.path.join(HOME, AW_REL, 'claims-snap')


def run(*args):
    return subprocess.run([PROGRAM, *args], capture_output=True, text=True)


def claimed_by_others(me):
    return [(r['ticket'], board.absolute(p)) for r in board.rows_of_board() if r['ticket'] != me for p in board.paths_of(r['paths'])]


def covers(claim, t):
    """A claim on x covers x, everything under x/, and x.<ext> (a row may name a file without its extension)."""
    return t == claim or t.startswith(claim + '/') or claim.startswith(t + '/') or \
        (t.startswith(claim + '.') and '/' not in t[len(claim):])


def cmd_claim(a):
    who = f'code-review-{a.id}'
    targets = [absp(p) for p in a.paths]
    for owner, p in claimed_by_others(who):
        for t in targets:
            if covers(p, t):
                die(f'{rel(t)} is claimed by {owner}', 3)
    r = run('add', who, *targets)
    if r.returncode:
        die(r.stderr.strip(), r.returncode)
    print(f'claimed {len(targets)} path(s) as {who}')


def drop_rows(match):
    """Release every ticket with a row that matches; the number of rows released."""
    hit = [r['ticket'] for r in board.rows_of_board() if match(r['line'])]
    for ticket in set(hit):
        run('done', ticket)
    return len(hit)


def cmd_unclaim(a):
    who = f'code-review-{a.id}'
    print(f'unclaimed {drop_rows(lambda l: l.startswith(f"- {who} ·"))} row(s)')
