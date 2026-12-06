#!/usr/bin/env bash
# T2390: KB/toolbox.md "Every other CLI" rows carry each tool's --help usage line (`guide toolbox --write`); a changed help line is red until regenerated.
set -uo pipefail
G="$HOME/agents/bin/guide"
. "$HOME/agents/bin/tests/lib/assert.sh"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
export TOOLBOX_FILE="$W/toolbox.md" TOOLBOX_BIN="$W/bin"
mkdir -p "$TOOLBOX_BIN"
tool() { printf '#!/bin/sh\ncat <<'"'"'EOF'"'"'\n%s\nEOF\n' "$2" >"$TOOLBOX_BIN/$1"; chmod +x "$TOOLBOX_BIN/$1"; }
tool alpha 'usage: alpha [-h] [--x N] file'
tool beta 'usage: beta add|done <id>    adds or closes'
tool gamma 'usage: gamma one
       gamma two'
tool delta 'delta has no usage line'
cat >"$TOOLBOX_FILE" <<'EOF'
## 5. Fleet
- `alpha` — above the section, untouched.

### Every other CLI in `~/agents/bin`
- `alpha --old` — reads a file.
- `beta` — the beta board; `alpha` also.
- `gamma one|two` — two usage forms: the hand row stays.
- `delta x` — no usage line: the hand row stays.
- `missing y` — not a tool: untouched.

More `pc` verbs:
- `alpha z` — after the section, untouched.
EOF

"$G" toolbox --check 2>/dev/null; eq "a stale synopsis: toolbox --check red" 1 $?
"$G" toolbox --write; eq "toolbox --write exits 0" 0 $?
eq "rows take the usage line, without [-h] and the trailing text" "- \`alpha [--x N] file\` — reads a file.
- \`beta add|done <id>\` — the beta board; \`alpha\` also." "$(sed -n '5,6p' "$TOOLBOX_FILE")"
eq "rows outside the section, with two usage forms, without usage or tool stay" \
  "- \`alpha\` — above the section, untouched.|- \`gamma one|two\` — two usage forms: the hand row stays.|- \`delta x\` — no usage line: the hand row stays.|- \`missing y\` — not a tool: untouched.|- \`alpha z\` — after the section, untouched." \
  "$(sed -n '2p;7,9p;12p' "$TOOLBOX_FILE" | paste -sd'|')"
"$G" toolbox --check 2>/dev/null; eq "green right after --write" 0 $?

tool alpha 'usage: alpha [--x N] [--y] file'
"$G" toolbox --check 2>/dev/null; eq "a changed help line: toolbox --check red" 1 $?
"$G" toolbox --write; "$G" toolbox --check 2>/dev/null; eq "regenerated: green" 0 $?
eq "the row shows the new help line" 1 "$(grep -c '^- `alpha \[--x N\] \[--y\] file` — reads a file.$' "$TOOLBOX_FILE")"

unset TOOLBOX_FILE TOOLBOX_BIN
"$G" toolbox --check >/dev/null 2>&1; eq "live: KB/toolbox.md rows equal guide toolbox --write" 0 $?

exit $bad
