#!/usr/bin/env bash
# host-only: reads the live ~/.claude/skills of this box.
# T2439: every skill of ours the session lists has a description of at most 200 chars with a `Use for` clause.
# Ours = each SKILL.md under SKILL_CAP_DIRS (default ~/.claude/skills ~/agents/skills, symlinks resolved, once each) without
# `disable-model-invocation: true`. SKILL_CAP_ALLOW (default skill-description-cap-allow.tsv beside this file): `<skill><TAB><chars>
# <TAB><why>` rows of dated offenders; one passes as `allow` while it is no longer than <chars>. Exit 3 = fixture selftest failed.
set -uo pipefail
HERE=$(dirname "${BASH_SOURCE[0]}")
MAX=200
ALLOW=${SKILL_CAP_ALLOW:-$HERE/skill-description-cap-allow.tsv}

# check <allow> <dir>...: prints `FAIL <skill> <chars>` (over the cap), `FAIL <skill> no-use-for`, `allow <skill> <chars>/<cap>`,
# `ok <skill> <chars>`; exit 1 on any FAIL.
check() {
  python3 - "$MAX" "$@" <<'PY'
import glob, os, sys
mx, allowf, dirs = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
try:
    allow = {r[0]: int(r[1]) for r in (l.rstrip("\n").split("\t") for l in open(allowf, encoding="utf-8"))
             if r[0] and not r[0].startswith("#")}
except OSError:
    allow = {}
seen, bad = {}, 0
for d in dirs:
    for p in sorted(glob.glob(os.path.join(d, "*", "SKILL.md"))):
        seen.setdefault(os.path.realpath(p), os.path.basename(os.path.dirname(os.path.realpath(p))))
for real, name in sorted(seen.items(), key=lambda kv: kv[1]):
    lines = open(real, encoding="utf-8").read().split("\n")
    desc, hidden = "", False
    if lines[0] == "---":
        for l in lines[1:]:
            if l == "---":
                break
            if l.startswith("description:"):
                desc = l[len("description:"):].strip()
                if len(desc) > 1 and desc[0] == desc[-1] and desc[0] in "\"'":
                    desc = desc[1:-1]
            hidden |= l.replace(" ", "") == "disable-model-invocation:true"
    if hidden:
        continue
    n = len(desc)
    if n > mx and name in allow and n <= allow[name]:
        print(f"allow {name} {n}/{allow[name]}")
    elif n > mx or not n:
        bad = 1
        print(f"FAIL {name} {n}")
    elif "Use for" not in desc:
        bad = 1
        print(f"FAIL {name} no-use-for")
    else:
        print(f"ok {name} {n}")
sys.exit(bad)
PY
}

selftest() {
  local T out
  T=$(mktemp -d); trap 'rm -rf "$T"' RETURN
  mkdir -p "$T"/a/{fits,long,nouse,hidden,known,quoted} "$T/b"
  sk() { printf -- '---\nname: %s\ndescription: %s\n%s---\n' "$1" "$2" "${3:-}" >"$T/a/$1/SKILL.md"; }
  sk fits "Makes x. Use for $(printf 'a%.0s' $(seq $((MAX - 17))))"
  sk long "Makes x. Use for $(printf 'é%.0s' $(seq $((MAX - 16))))"
  sk nouse "Use when a thing happens"
  sk hidden "$(printf 'h%.0s' $(seq 300))" $'disable-model-invocation: true\n'
  sk known "Makes x. Use for $(printf 'k%.0s' $(seq $((MAX - 6))))"
  sk quoted "\"Makes x. Use for $(printf 'q%.0s' $(seq $((MAX - 17))))\""
  ln -s "$T/a/fits" "$T/b/fits-link"
  printf '# fixture\nknown\t%s\tfixture offender\n' "$((MAX + 11))" >"$T/allow.tsv"
  out=$(check "$T/allow.tsv" "$T/a" "$T/b")
  [[ $? == 1 && $out == "ok fits $MAX"$'\n'"allow known $((MAX + 11))/$((MAX + 11))"$'\n'"FAIL long $((MAX + 1))"$'\n'"FAIL nouse no-use-for"$'\n'"ok quoted $MAX" ]] || {
    echo "FAIL selftest:"; echo "$out"; return 1; }
}

selftest || exit 3
# shellcheck disable=SC2086
out=$(check "$ALLOW" ${SKILL_CAP_DIRS:-$HOME/.claude/skills $HOME/agents/skills}); rc=$?
grep -E '^(FAIL|allow)' <<<"$out"
echo "skill-description-cap: $(grep -c '^ok' <<<"$out") of $(grep -c . <<<"$out") descriptions <= $MAX chars with Use for"
exit $rc
