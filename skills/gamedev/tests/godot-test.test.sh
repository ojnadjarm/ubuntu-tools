#!/usr/bin/env bash
# shellcheck disable=SC2016,SC2034  # ok() evals its single-quoted checks
# T2119: godot-test.sh on the sample fixture passes; a test file that fails to parse fails the run and is named.
set -uo pipefail
SKILL=$(cd "$(dirname "$0")/.." && pwd)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
command -v godot >/dev/null || { echo "SKIP: no godot"; exit 0; }

pass=0 fail=0
ok() { if eval "$2"; then pass=$((pass + 1)); else fail=$((fail + 1)); echo "FAIL: $1"; tail -n 5 "$W/out" | sed 's/^/  | /'; fi; }

bash "$SKILL/scripts/godot-test.sh" >"$W/out" 2>&1
ok "clean fixture passes" '[ $? -eq 0 ]'

mkdir -p "$W/proj" && cp -r "$SKILL/fixture-test/." "$W/proj/"
printf 'extends GutTest\n\nfunc test_broken() -> void\n\tassert_eq(1, 1)\n' >"$W/proj/test/test_broken.gd"
bash "$SKILL/scripts/godot-test.sh" --all "$W/proj" >"$W/out" 2>&1
rc=$?
ok "parse error fails the run" '[ $rc -ne 0 ]'
ok "parse error names the file" 'grep -q "test_broken.gd" "$W/out"'

rm "$W/proj/test/test_broken.gd"; printf 'extends RefCounted\nclass_name Widget\n' >"$W/proj/widget.gd"; cp "$W/proj/widget.gd" "$W/proj/lonely.gd"; sed -i s/Widget/Lonely/ "$W/proj/lonely.gd"
printf 'extends GutTest\n\nfunc test_w() -> void:\n\tassert_not_null(load("res://widget.gd"))\n' >"$W/proj/test/test_w.gd"
printf '.godot/\naddons/\n*.log\n*.xml\n*.uid\n' >"$W/proj/.gitignore"
git -C "$W/proj" init -q && git -C "$W/proj" add -A && git -C "$W/proj" -c user.name=t -c user.email=t@t commit -qm base
echo '# x' >>"$W/proj/lonely.gd"
bash "$SKILL/scripts/godot-test.sh" "$W/proj" >"$W/out" 2>&1; rc=$?
ok "a changed file no test names: said, nothing run" '[ $rc -eq 0 ] && grep -q "no test names lonely.gd" "$W/out" && ! grep -q junit= "$W/out"'
echo '# x' >>"$W/proj/widget.gd"
bash "$SKILL/scripts/godot-test.sh" "$W/proj" >"$W/out" 2>&1; rc=$?
ok "a changed file runs only its test" '[ $rc -eq 0 ] && [ "$(grep -c "TEST runs" "$W/out")" = 1 ] && grep -qE "Tests +1$" "$W/out"'

echo "godot-test: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
