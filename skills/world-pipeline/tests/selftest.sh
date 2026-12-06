#!/bin/bash
# world.sh selftest: syntax, usage exit 2, and --dry plans for every verb (no Godot or Python build runs).
set -u
W="$(cd "$(dirname "$0")/.." && pwd)/scripts/world.sh"
F=$(mktemp -d); trap 'rm -rf "$F"' EXIT
mkdir -p "$F/tools/worldgen/worlds"; echo '{"game": {"spawn": {"player": [120, 340]}}}' > "$F/tools/worldgen/worlds/fx.json"
fail=0
ok() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
ok "bash -n" "bash -n '$W'"
ok "no args exit 2" "AIW_P=$F '$W' >/dev/null 2>&1; [ \$? -eq 2 ]"
ok "build plan" "AIW_P=$F '$W' --dry build fx | grep -q 'heavy run --ticket T714 -- nice -n 19 python3 tools/worldgen/build_world.py tools/worldgen/worlds/fx.json --out assets/worlds/fx'"
ok "validate plan" "AIW_P=$F '$W' --dry --ticket T9 validate fx | grep -q 'ticket T9 .*validate_world.gd -- .*res://assets/worlds/fx'"
ok "still plan" "AIW_P=$F '$W' --dry still fx 10,20 2 /x.png | grep -q 'run.sh still res://tools/worldgen/preview.tscn /x.png 90 -- --world res://assets/worlds/fx --at 10,20 --zoom 2'"
ok "all plan uses spawn" "[ \$(AIW_P=$F '$W' --dry all fx $F/out | grep -c 'would:') -eq 3 ] && AIW_P=$F '$W' --dry all fx $F/out | grep -q -- '--at 120,340 --zoom 3'"
ok "tests plan" "AIW_P=$F '$W' --dry tests | grep -q 'run_tests.tscn'"
ok "validate offline" "AIW_P=$F '$W' --dry validate fx | grep -q 'validate_world.gd -- --offline res://assets/worlds/fx'"
ok "tests offline" "AIW_P=$F '$W' --dry tests | grep -q 'run_tests.tscn -- --offline'"
[ $fail = 0 ] && echo "SELFTEST PASS" || echo "SELFTEST FAIL"
exit $fail
