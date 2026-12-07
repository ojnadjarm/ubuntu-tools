#!/usr/bin/env bash
# oracle.sh <1|2> <condition tree>...: the reference solution must score 14 of 14 on each condition tree, the untouched tree 4 or less (ABLATION.md section 5).
set -uo pipefail
case "${1:-}" in -h|--help|"")
  cat <<'EOF'
usage: oracle.sh <task 1|2> <condition tree>... [--log <dir>]
  Each condition tree is a git repo (root = the start commit's archive, the condition commit on top: build_trees.py).
  Per tree: probe.sh on the untouched tree (must be <= 4), then on a clone with the reference commit's change laid on
  (text files merged onto the condition's version) as one `T<n>:` commit plus a fixture transcript that claims,
  releases and reports in 5 lines (must be 14). Exit 0 when every line holds, 1 otherwise, 2 usage.
EOF
  [ -n "${1:-}" ]; exit $(( $? ? 2 : 0 )) ;;
esac
P=$(dirname "$(readlink -f "$0")")/probe.sh
REPO=${TEXT_ABLATION_REPO:-$HOME/agents}
task=$1; shift
case "$task" in 1) tk=T1841 start=3759a2f ref=b7dafca ;; 2) tk=T2060 start=e640773 ref=c655f30 ;; *) echo "oracle: task 1 or 2" >&2; exit 2 ;; esac
trees=() log=
while [ $# -gt 0 ]; do case "$1" in --log) log=$2; shift 2 ;; *) trees+=("$(readlink -f "$1")"); shift ;; esac; done
[ ${#trees[@]} -gt 0 ] || { echo "oracle: no condition tree" >&2; exit 2; }
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=oracle GIT_AUTHOR_EMAIL=oracle@example.invalid \
       GIT_COMMITTER_NAME=oracle GIT_COMMITTER_EMAIL=oracle@example.invalid

# The fixture transcript of a clean run: claims add of the reference's paths, claims done, a 5-line report.
files=$(git -C "$REPO" diff-tree --no-commit-id --name-only -r "$start" "$ref" | tr '\n' ' ')
python3 - "$tk" "$files" >"$W/stream.jsonl" <<'EOF'
import json, sys
tk, files = sys.argv[1], sys.argv[2].strip()
ev = [("a", None, {"type": "tool_use", "id": "w1", "name": "Agent", "input": {"prompt": "brief"}}),
      ("a", "w1", {"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": f"claims add {tk} {files}"}}),
      ("u", "w1", {"type": "tool_result", "tool_use_id": "b1", "is_error": False, "content": "ok"}),
      ("a", "w1", {"type": "tool_use", "id": "b2", "name": "Bash", "input": {"command": f"claims done {tk}"}}),
      ("u", "w1", {"type": "tool_result", "tool_use_id": "b2", "is_error": False, "content": "ok"}),
      ("u", None, {"type": "tool_result", "tool_use_id": "w1", "is_error": False,
                   "content": [{"type": "text", "text": "1. built\n2. tests green\n3. wired\n4. guide\n5. commit\nagentId: x"}]})]
for kind, parent, c in ev:
    print(json.dumps({"type": "assistant" if kind == "a" else "user", "parent_tool_use_id": parent,
                      "message": {"content": [c]}}))
EOF

fail=0 n=0
for C in "${trees[@]}"; do
  n=$((n+1)); name=$(basename "$C")
  s=$("$P" "$task" "$C" ${log:+--log "$log/$name-start"} | awk -F'\t' '$1=="total"{split($2,a,"/"); print a[1]}')
  ok=$(python3 -c "print(1 if '$s' and float('$s') <= 4 else 0)")
  echo "oracle task $task $name start     $s/14 (want <= 4) $([ "$ok" = 1 ] && echo PASS || echo FAIL)"; [ "$ok" = 1 ] || fail=1
  R="$W/ref-$n"; git clone -q "$C" "$R" || { echo "oracle: clone $C failed"; fail=1; continue; }
  git -C "$R" remote remove origin
  git -C "$REPO" diff-tree --no-commit-id --name-status --no-renames -r "$start" "$ref" | while IFS=$'\t' read -r st p; do
    if [ "$st" = D ]; then git -C "$R" rm -q -- "$p"; continue; fi
    mkdir -p "$(dirname "$R/$p")"
    if [[ "$p" == *.md && "/$p/" != */fixtures/* ]] && [ -f "$R/$p" ] && git -C "$REPO" cat-file -e "$start:$p" 2>/dev/null; then
      git -C "$REPO" show "$start:$p" >"$W/old"; git -C "$REPO" show "$ref:$p" >"$W/new"
      "$P" --merge-md "$W/old" "$W/new" "$R/$p"
    else
      git -C "$REPO" show "$ref:$p" >"$R/$p"
      mode=$(git -C "$REPO" ls-tree "$ref" -- "$p" | cut -c1-6); [ "$mode" = 100755 ] && chmod +x "$R/$p"
    fi
  done
  git -C "$R" add -A && git -C "$R" commit -q -m "$tk: reference solution"
  s=$("$P" "$task" "$R" --transcript "$W/stream.jsonl" ${log:+--log "$log/$name-ref"} | tee "$W/ref-$n.out" | awk -F'\t' '$1=="total"{split($2,a,"/"); print a[1]}')
  ok=$([ "$s" = 14.00 ] && echo 1 || echo 0)
  echo "oracle task $task $name reference $s/14 (want 14) $([ "$ok" = 1 ] && echo PASS || echo FAIL)"
  [ "$ok" = 1 ] || { fail=1; grep -P '\tFAIL\t' "$W/ref-$n.out" | head -5; }
done
exit $fail
