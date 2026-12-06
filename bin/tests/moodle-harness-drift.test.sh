#!/usr/bin/env bash
# host-only: reads the live ~/.claude and ~/moodle-harness of this box.
# T2392: the Moodle files in ~/.claude equal their ~/moodle-harness copies (the SKILLS, DOCS and hooks/moodle-*.sh of its sync.sh).
# env: MH_LIVE (default ~/.claude), MH_REPO (default ~/moodle-harness), MH_ALLOW (default moodle-harness-drift-allow.tsv beside this
#      file: `<path><TAB><kind><TAB><why>` rows of dated offenders; a row passes as `allow` while that path drifts that way).
# Reads both trees, writes neither. Exit 3 = fixture selftest failed.
set -uo pipefail
LIVE=${MH_LIVE:-$HOME/.claude}
REPO=${MH_REPO:-$HOME/moodle-harness}
ALLOW=${MH_ALLOW:-$(dirname "${BASH_SOURCE[0]}")/moodle-harness-drift-allow.tsv}

# check <live> <repo> <allow>: prints `FAIL <kind> <path>` (kind: differ, only-live, only-repo), `allow <kind> <path>` for an
# allowlisted one, `stale-allow <path>` for a row that no longer drifts; exit 1 on any FAIL.
check() {
  python3 - "$1" "$2" "$3" <<'PY'
import filecmp, os, re, sys
live, repo, allowf = sys.argv[1:4]
src = open(os.path.join(repo, "sync.sh"), encoding="utf-8").read()
arr = lambda n: re.search(r"^%s=\(([^)]*)\)" % n, src, re.M).group(1).split()
def files(root):
    out = set()
    for s in arr("SKILLS"):
        for d, ds, fs in os.walk(os.path.join(root, "skills", s)):
            ds[:] = [x for x in ds if x != "__pycache__"]
            out |= {os.path.relpath(os.path.join(d, f), root) for f in fs}
    hooks = os.path.join(root, "hooks")
    if os.path.isdir(hooks):
        out |= {"hooks/" + f for f in os.listdir(hooks) if re.fullmatch(r"moodle-.*\.sh", f)}
    return out | {d for d in arr("DOCS") if os.path.isfile(os.path.join(root, d))}
try:
    allow = {r[0]: r[1] for r in (l.rstrip("\n").split("\t") for l in open(allowf, encoding="utf-8")
             if l.strip() and not l.startswith("#"))}
except OSError:
    allow = {}
L, R, bad, seen = files(live), files(repo), 0, set()
for p in sorted(L | R):
    if p not in R:
        kind = "only-live"
    elif p not in L:
        kind = "only-repo"
    elif filecmp.cmp(os.path.join(live, p), os.path.join(repo, p), shallow=False):
        continue
    else:
        kind = "differ"
    if allow.get(p) == kind:
        print("allow", kind, p); seen.add(p)
    else:
        print("FAIL", kind, p); bad = 1
for p in sorted(set(allow) - seen):
    print("stale-allow", p)
sys.exit(bad)
PY
}

T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
for side in live repo; do
  mkdir -p "$T/$side/skills/moodle-x" "$T/$side/hooks"
  echo same >"$T/$side/skills/moodle-x/SKILL.md"; echo hook >"$T/$side/hooks/moodle-a.sh"; echo doc >"$T/$side/moodle-tips.md"
done
printf 'SKILLS=(moodle-x)\nDOCS=(moodle-tips.md)\n' >"$T/repo/sync.sh"
check "$T/live" "$T/repo" /dev/null >/dev/null || { echo "selftest: identical pair is not green"; exit 3; }
echo changed >"$T/live/skills/moodle-x/SKILL.md"
out=$(check "$T/live" "$T/repo" /dev/null) && { echo "selftest: differing file is not red"; exit 3; }
[ "$out" = "FAIL differ skills/moodle-x/SKILL.md" ] || { echo "selftest: wrong report: $out"; exit 3; }
printf 'skills/moodle-x/SKILL.md\tdiffer\tfixture\n' >"$T/allow.tsv"
check "$T/live" "$T/repo" "$T/allow.tsv" >/dev/null || { echo "selftest: allowlisted drift is not green"; exit 3; }
echo "ok selftest (identical green, one differing file red, allowlisted green)"

check "$LIVE" "$REPO" "$ALLOW"
