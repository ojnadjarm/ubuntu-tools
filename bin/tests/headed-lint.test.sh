#!/usr/bin/env bash
# T2385: a script under bin/, skills/, kits/ that launches a browser is headless (--headless, headless: true, xvfb-run) and muted (--mute-audio).
# env: HEADED_LINT_ROOT (default this repo), HEADED_LINT_ALLOW (default headed-lint-allow.tsv beside this file:
#      `<path><TAB><why>` rows of dated offenders; a row whose file now passes or is gone is red: delete the row).
# Scans tracked non-.md files (every file when the root is not a git tree). Exit 3 = fixture selftest failed.
set -uo pipefail
ROOT=${HEADED_LINT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
ALLOW=${HEADED_LINT_ALLOW:-$(dirname "${BASH_SOURCE[0]}")/headed-lint-allow.tsv}
LAUNCH='(chromium|firefox|webkit|puppeteer)\.launch(PersistentContext)?\(|launch_persistent_context\(|(google-chrome(-stable)?|chromium(-browser)?|chrome-headless-shell)[[:space:]]+--'
HEADLESS='--headless|xvfb-run|headless[[:space:]]*[:=][[:space:]]*(true|True|"new"|'"'new'"')'
HEADED='headless[[:space:]]*[:=][[:space:]]*(false|False)'

# check <root> <allow>: prints `FAIL <path>: <what>`, `allow <path>`, `stale <path>` (row to delete); exit 1 on FAIL or stale.
check() {
  local root=$1 allow=$2 f miss bad=0
  declare -A al=()
  [ -f "$allow" ] && while IFS=$'\t' read -r f _; do [[ -z $f || $f == \#* ]] || al[$f]=1; done <"$allow"
  local files
  if git -C "$root" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    files=$(cd "$root" && git grep -lIE "$LAUNCH" -- bin skills kits ':!*.md' ':!bin/tests/headed-lint.test.sh' 2>/dev/null)
  else
    files=$(cd "$root" && grep -rlIE --exclude='*.md' --exclude-dir=node_modules "$LAUNCH" bin skills kits 2>/dev/null | sort)
  fi
  for f in $files; do
    miss=""
    if ! grep -qE -- "$HEADLESS" "$root/$f" || { grep -qE "$HEADED" "$root/$f" && ! grep -q xvfb-run "$root/$f"; }; then miss="headless"; fi
    grep -q -- '--mute-audio' "$root/$f" || miss="${miss:+$miss, }--mute-audio"
    if [ -z "$miss" ]; then
      [ -n "${al[$f]:-}" ] && { echo "stale $f (passes now: delete its allowlist row)"; bad=1; }
    elif [ -n "${al[$f]:-}" ]; then
      echo "allow $f (missing $miss)"
    else
      echo "FAIL $f: launches a browser without $miss"; bad=1
    fi
    unset 'al[$f]'
  done
  for f in "${!al[@]}"; do echo "stale $f (no browser launch: delete its allowlist row)"; bad=1; done
  return $bad
}

selftest() {
  local T out
  T=$(mktemp -d); trap 'rm -rf "$T"' RETURN
  mkdir -p "$T"/{bin,skills/s,kits/k}
  printf "const b = await chromium.launch();\n" >"$T/bin/headed.mjs"
  printf "const b = await chromium.launch({ headless: true });\n" >"$T/kits/k/loud.mjs"
  printf "b = p.chromium.launch(headless=True, args=['--mute-audio'])\n" >"$T/skills/s/ok.py"
  printf "xvfb-run google-chrome --mute-audio --kiosk x\n" >"$T/bin/xvfb.sh"
  printf "chromium.launch({ headless: false, args: ['--headless', '--mute-audio'] })\n" >"$T/bin/false.mjs"
  printf "export const chromium = { launch: hit };\n" >"$T/bin/mock.mjs"
  printf "chromium-browser --kiosk x\n" >"$T/bin/known.sh"
  printf 'bin/known.sh\tfixture\nbin/xvfb.sh\tfixture fixed\n' >"$T/allow.tsv"
  out=$(check "$T" "$T/allow.tsv" | LC_ALL=C sort)
  [[ $out == $'FAIL bin/false.mjs: launches a browser without headless\nFAIL bin/headed.mjs: launches a browser without headless, --mute-audio\nFAIL kits/k/loud.mjs: launches a browser without --mute-audio\nallow bin/known.sh (missing headless, --mute-audio)\nstale bin/xvfb.sh (passes now: delete its allowlist row)' ]] || {
    echo "FAIL selftest:"; echo "$out"; return 1; }
}

selftest || exit 3
out=$(check "$ROOT" "$ALLOW"); rc=$?
[ -n "$out" ] && echo "$out"
echo "headed-lint: $(grep -c '^FAIL' <<<"$out") failing, $(grep -c '^allow' <<<"$out") allowlisted in $ROOT"
exit $rc
