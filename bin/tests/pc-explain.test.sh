#!/usr/bin/env bash
# PT16: pc explain (KB ranking, --json, --files, no-match exit 1) and pc help --md -> pc-cli.md.
# Runs against the live KB (small, read-only, no fixture needed — the same corpus every agent reads).
set -uo pipefail
BIN="$HOME/agents/bin"
. "$BIN/tests/lib/budget.sh"
. "$HOME/agents/bin/tests/lib/assert.sh"
in_top3() { # in_top3 <query> <needle-in-path>
  "$BIN/pc-explain" "$1" --files | head -3 | grep -q "$2"
}

# 1. speed budget.
T0=$EPOCHREALTIME
"$BIN/pc-explain" rows.jsonl >/dev/null
T1=$EPOCHREALTIME
ms=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%d", (b-a)*1000}')
b=$(budget 0.3); bms=$(awk -v b="$b" 'BEGIN{printf "%d", b*1000}')
[ "$ms" -le "$bms" ] && ok "rows.jsonl answers in <= $b s budget ($ms ms)" || nok "rows.jsonl answers in <= $b s budget" "${ms}ms"
T0=$EPOCHREALTIME
"$BIN/pc-explain" pc >/dev/null
T1=$EPOCHREALTIME
ms=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%d", (b-a)*1000}')
b=$(budget 0.5); bms=$(awk -v b="$b" 'BEGIN{printf "%d", b*1000}')
[ "$ms" -le "$bms" ] && ok "broad query pc (600+ lines) answers in <= $b s budget ($ms ms)" || nok "broad query pc answers in <= $b s budget" "${ms}ms"

# 2. the agents' actual questions each resolve to a relevant file in the top 3.
in_top3 rows.jsonl toolbox.md          && ok 'rows.jsonl -> toolbox.md in top 3' || nok 'rows.jsonl -> toolbox.md in top 3' "$( "$BIN/pc-explain" rows.jsonl --files)"
in_top3 sentinel-check toolbox.md             && ok 'sentinel-check -> toolbox.md in top 3'    || nok 'sentinel-check -> toolbox.md in top 3'    "$( "$BIN/pc-explain" sentinel-check --files)"
in_top3 keyring README-pc-control.md    && ok 'keyring -> README-pc-control.md in top 3' || nok 'keyring -> README-pc-control.md in top 3' "$( "$BIN/pc-explain" keyring --files)"
in_top3 "tv off" 'RUNBOOK.md\|quirks.md\|toolbox.md' && ok '"tv off" -> the TV-off topic in top 3' || nok '"tv off" -> the TV-off topic in top 3' "$( "$BIN/pc-explain" "tv off" --files)"
in_top3 window-calls README-pc-control.md && ok 'window-calls -> README-pc-control.md in top 3' || nok 'window-calls -> README-pc-control.md in top 3' "$( "$BIN/pc-explain" window-calls --files)"
in_top3 "pc status cache" 'toolbox.md\|README-pc-control.md' && ok '"pc status cache" -> toolbox/README in top 3' || nok '"pc status cache" -> toolbox/README in top 3' "$( "$BIN/pc-explain" "pc status cache" --files)"
in_top3 8642 'RUNBOOK.md\|toolbox.md\|PLAN-LOWRES.md' && ok '8642 -> the bridge port docs in top 3' || nok '8642 -> the bridge port docs in top 3' "$( "$BIN/pc-explain" 8642 --files)"
in_top3 boot-check.sh toolbox.md  && ok 'boot-check.sh -> toolbox.md in top 3' || nok 'boot-check.sh -> toolbox.md in top 3' "$( "$BIN/pc-explain" boot-check.sh --files)"
in_top3 body-sandbox 'toolbox.md\|RUNBOOK.md\|quirks.md' && ok 'body-sandbox -> its own doc in top 3' || nok 'body-sandbox -> its own doc in top 3' "$( "$BIN/pc-explain" body-sandbox --files)"

# 3. --json shape.
J=$("$BIN/pc-explain" keyring --json)
is '--json is an array'         "$(jq -r 'type' <<<"$J")" array
is '--json has file/line/text'  "$(jq -r '.[0]|has("file") and has("line") and has("text")' <<<"$J")" true
is '--json top hit is README'   "$(jq -r '.[0].file|test("README-pc-control")' <<<"$J")" true

# 4. no match: exit 1, closest headings on stderr, nothing on stdout.
out=$("$BIN/pc-explain" zzz-nothing-matches-this-zzz 2>/tmp/pc-explain-test-err); rc=$?
is 'no match exits 1'        "$rc" 1
is 'no match prints nothing on stdout' "$out" ""
is 'no match lists <=3 headings'       "$([ "$(wc -l </tmp/pc-explain-test-err)" -le 4 ] && echo yes)" yes
rm -f /tmp/pc-explain-test-err

# 5. usage.
is '-h exits 0 and prints usage' "$("$BIN/pc-explain" -h >/dev/null; echo $?)" 0

# 6. pc help --md matches the generated KB/pc-cli.md exactly.
gone=$(grep -oE '^\| `pc [a-z0-9-]+`' "$HOME/agents/KB/pc-cli.md" | sed 's/.*`pc //; s/`//' | sort -u |
  while read -r s; do [ -e "$BIN/pc-$s" ] || echo "$BIN/pc-$s"; done)
if [ -n "$gone" ]; then
  echo "SKIP owner data absent: ${gone//$'\n'/ }"
elif diff -q <("$BIN/pc" help --md) "$HOME/agents/KB/pc-cli.md" >/dev/null; then
  ok 'pc help --md matches KB/pc-cli.md'
else
  nok 'pc help --md matches KB/pc-cli.md' 'diff — regenerate with pc help --md > ~/agents/KB/pc-cli.md'
fi

# 7. every pc-<sub> script has a row, one command per script (a11y-click's digit breaks the
# naive `[a-z-]+` grep, a known limitation of that check, not of the table).
missing=$(comm -23 <(ls "$BIN"/pc-* | sed 's#.*/pc-##' | sort) <(grep -oE '`pc [a-z0-9-]+`' "$HOME/agents/KB/pc-cli.md" | sed -e 's/`pc //' -e 's/`//' | sort -u))
is 'every pc-<sub> script has a pc-cli.md row' "$missing" ""

# 8. every `pc <sub>` line in a code block of the desktop skill carries every flag of the generated usage.
drift=$(awk '/^```/{f=!f; next} f && /^pc [a-z0-9-]+/' "$HOME/agents/skills/desktop/SKILL.md" | while IFS= read -r line; do
  sub=$(awk '{print $2}' <<<"$line")
  usage=$(grep -F "| \`pc $sub\` |" "$HOME/agents/KB/pc-cli.md")
  for flag in $(grep -oE -- '--[a-z-]+' <<<"$usage" | sort -u); do
    grep -qF -- "$flag" <<<"$line" || printf 'pc %s %s; ' "$sub" "$flag"
  done
done)
is 'desktop SKILL.md pc usage lines match KB/pc-cli.md' "$drift" ""

# 9. pc explain browser: the global playwright-core dir and the newest headless shell exist; no browser is launched.
out=$("$BIN/pc-explain" browser); rc=$?
is 'browser exits 0' "$rc" 0
pw=$(sed -n 's/^playwright-core: //p' <<<"$out"); shell=$(sed -n 's/^headless shell: //p' <<<"$out")
[ -n "$pw" ] && [ -f "$pw/package.json" ] && ok "browser prints the playwright-core dir ($pw)" || nok 'browser prints the playwright-core dir' "${out:0:200}"
[ -n "$shell" ] && [ -x "$shell" ] && ok "browser prints the headless shell ($shell)" || nok 'browser prints the headless shell' "${out:0:200}"

exit $bad
