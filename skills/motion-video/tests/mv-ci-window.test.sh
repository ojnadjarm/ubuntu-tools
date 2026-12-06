#!/usr/bin/env bash
# mv-ci-window.test.sh: mv-render refuses a render inside the CI window (clock a fixture, CI units none, npx a stub).
set -uo pipefail
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
MV=$HERE/../scripts/mv-render
FX=$(mktemp -d "${TMPDIR:-/tmp}/mv-ci-window-test.XXXXXX")
trap 'rm -rf "$FX"' EXIT
cd "$FX" || exit 1
bad=0
ok() { if [[ $1 == 1 ]]; then echo "PASS $2"; else echo "FAIL $2"; bad=$((bad + 1)); fi; }
mkdir -p rem/node_modules stub; printf '#!/bin/sh\necho "$@" >"%s/npx.args"\n' "$FX" >stub/npx; chmod +x stub/npx
# render <now> [RUN_TESTS_ID=x]: stderr only
render() { rm -f npx.args; env -u RUN_TESTS_ID PATH="$FX/stub:$PATH" CI_WINDOW=00:50-01:50 CI_WINDOW_NOW="$1" CI_UNITS= \
  "${@:2}" "$MV" remotion rem 2>&1 >/dev/null; }

out=$(render 01:00); rc=$?
ok "$([[ $rc == 2 && $out == *"refused"*"CI window"* && ! -e npx.args ]] && echo 1 || echo 0)" \
  "in the window: refused with the rule, nothing rendered (rc $rc: $out)"
out=$(render 12:00); rc=$?
ok "$([[ $rc != 2 && -e npx.args ]] && echo 1 || echo 0)" "outside the window: reaches the render (stub npx called)"
out=$(render 01:00 RUN_TESTS_ID=fixture); rc=$?
ok "$([[ $rc != 2 && -e npx.args ]] && echo 1 || echo 0)" "the fleet test runner (nightly CI) reaches the render in the window"
out=$("$MV" clean rem 2>&1); rc=$?
ok "$([[ $rc == 0 ]] && echo 1 || echo 0)" "non-render commands are not gated (clean rc $rc)"

echo "mv-ci-window: $((4 - bad))/4 passed"
exit $((bad > 0))
