#!/bin/bash
# familiars-style: every kit/ file must match its source of truth in the dashboard.
set -u
K=$(cd "$(dirname "$0")/../kit" && pwd); D=$HOME/agents/dashboard/static/next/js
fail=0
while IFS= read -r f; do
  cmp -s "$K/$f" "$D/$f" || { echo "FAIL kit/$f differs from $D/$f"; fail=1; }
done < <(cd "$K" && find . -type f | sed 's|^\./||' | sort)
[ $fail = 0 ] && echo "ok kit matches $D"; exit $fail
