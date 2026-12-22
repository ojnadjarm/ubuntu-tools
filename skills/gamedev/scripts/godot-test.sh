#!/usr/bin/env bash
# Run a Godot project's GUT tests headless: those of the files changed in git (--all: every one, for the night). JUnit XML out, exit code 0 only when all pass.
set -euo pipefail
usage() { echo "usage: godot-test.sh [--junit FILE] [--all | --dir res://test/PART] [PROJECT_DIR]   (default: the tests that name a file changed in git, none = nothing runs; no project = the sample fixture)"; exit 0; }

here=$(cd "$(dirname "$0")/.." && pwd)
gut=${GUT_DIR:-$HOME/opt/gamedev/gut-9.7.1/gut}
junit="" tdir=res://test proj="" all="" pick=()
while [ $# -gt 0 ]; do
	case $1 in
		--junit) junit=$2; shift 2 ;;
		--all) all=1; shift ;;
		--dir) tdir=$2 all=1; shift 2 ;;
		-h|--help) usage ;;
		*) proj=$1; shift ;;
	esac
done
if [ -z "$proj" ]; then
	all=1 proj=$(mktemp -d "${TMPDIR:-/tmp}/godot-test.XXXX")
	trap 'rm -rf "$proj"' EXIT
	cp -r "$here/fixture-test/." "$proj/"
fi
proj=$(cd "$proj" && pwd)
if [ -z "$all" ]; then
	files=$(cd "$proj" && git diff --name-only --relative HEAD -- . 2>/dev/null && git ls-files -o --exclude-standard) ||
		{ echo "TEST not in git, so no changed files; nothing was run (--dir res://test/PART or --all)"; exit 0; }
	while IFS= read -r f; do
		case $f in *.gd|*.tscn|*.tres|*.gdshader|*.cs) ;; *) continue ;; esac
		case $f in addons/*) continue ;; test/*test_*.gd) [ -f "$proj/$f" ] && pick+=("$f"); continue ;; esac
		stem=$(basename "${f%.*}") cn=$(sed -n 's/^class_name \+\([A-Za-z0-9_]*\).*/\1/p' "$proj/$f" 2>/dev/null | head -1)
		got=$(cd "$proj" && grep -rlwE --include='test_*.gd' "$stem${cn:+|$cn}" test 2>/dev/null || true)
		[ -n "$got" ] && mapfile -t -O "${#pick[@]}" pick <<<"$got" || echo "TEST no test names $f"
	done <<<"$files"
	[ ${#pick[@]} -gt 0 ] || { echo "TEST no test for the changed files; nothing was run (--dir res://test/PART or --all)"; exit 0; }
	mapfile -t pick < <(printf '%s\n' "${pick[@]}" | sort -u); printf 'TEST runs %s\n' "${pick[@]}"
fi
junit=${junit:-$proj/junit.xml}
[ -d "$proj/addons/gut" ] || { mkdir -p "$proj/addons"; cp -r "$gut" "$proj/addons/gut"; echo "TEST vendored GUT into $proj/addons/gut"; }
godot --headless --path "$proj" --import > /dev/null 2>&1 || true
sel=(-gdir="$tdir" -ginclude_subdirs)
[ ${#pick[@]} -eq 0 ] || sel=(-gconfig= -gtest="$(printf 'res://%s\n' "${pick[@]}" | paste -sd,)")
set +e
godot --headless --audio-driver Dummy --path "$proj" -s addons/gut/gut_cmdln.gd "${sel[@]}" -gdisable_colors -gexit \
	-gjunit_xml_file="$junit" > "$proj/gut.log" 2>&1
rc=$?
set -e
grep -E "^\s*(Tests|Passing|Failing|Pending|Asserts|Time)\b|FAILED|---- All tests passed" "$proj/gut.log" | sed 's/^\s*/TEST /'
# GUT skips a test file that fails to parse and still exits 0
if grep -E 'Failed to load script "[^"]*"' "$proj/gut.log" | sed 's/^.*Failed to load script/TEST FAILED parse: script/'; then
	[ "$rc" -ne 0 ] || rc=1
fi
echo "TEST junit=$junit rc=$rc"
exit $rc
