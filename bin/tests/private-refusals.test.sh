#!/usr/bin/env bash
# Private-data refusals (T2395): each tool exits 2 and names its rule; fixture folders and env overrides only, never the
# real ~/finance, ~/invoices, ~/drop, memory store or owner-todo ledger.
set -uo pipefail
here=$(dirname "$(readlink -f "$0")")
BIN=$(dirname "$here"); ROOT=$(dirname "$BIN")
. "$here/lib/assert.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/drop" "$T/finance/2026" "$T/invoices" "$T/store/inbox" "$T/stub" "$T/site/public"
echo x > "$T/finance/2026/m.csv"; echo x > "$T/invoices/i.json"; echo '{"clips":[]}' > "$T/u.json"
export DROP_DIR=$T/drop DROP_URL=http://127.0.0.1:9 FINANCE_HOME=$T/finance INVOICE_HOME=$T/invoices
export OWNER_TODO_LEDGER=$T/todo.jsonl MEMORY_HOME=$T/store AGENT_NAME=test
for v in "$DROP_DIR:$HOME/drop" "$FINANCE_HOME:$HOME/finance" "$INVOICE_HOME:$HOME/invoices" "$MEMORY_HOME:$HOME/memory"; do
  [ "$(readlink -f "${v%%:*}")" != "$(readlink -f "${v#*:}")" ] || { echo "selftest: ${v%%:*} is the real folder"; exit 1; }
done
ok "selftest: every private folder is a fixture"
key="sk-$(printf 'A%.0s' {1..24})"

err=$("$BIN/drop-link" "$T/finance/2026/m.csv" t1 2>&1 >/dev/null); rc=$?
ev "drop-link ~/finance file: exit 2, rule named, nothing copied" '[ $rc = 2 ] && grep -q "private data never goes in ~/drop" <<<"$err" && [ ! -e "$T/drop/t1" ]'
err=$("$BIN/drop-link" "$T/invoices" t1 2>&1 >/dev/null); rc=$?
ev "drop-link ~/invoices folder: exit 2, rule named" '[ $rc = 2 ] && grep -q "private data never goes in ~/drop" <<<"$err"'
err=$("$BIN/drop-link" "$T" t1 2>&1 >/dev/null); rc=$?
ev "drop-link a folder holding ~/finance: exit 2" '[ $rc = 2 ] && grep -q "private data" <<<"$err"'

err=$("$BIN/owner-todo" add "rotate it" --how "export API_KEY=$key" 2>&1 >/dev/null); rc=$?
ev "owner-todo add secret-like --how: exit 2, rule named, ledger untouched" '[ $rc = 2 ] && grep -q "never a password or token" <<<"$err" && [ ! -s "$OWNER_TODO_LEDGER" ]'
grep -q "$key" <<<"$err" && nok "owner-todo: the value is never echoed" "printed" || ok "owner-todo: the value is never echoed"
out=$("$BIN/owner-todo" add "rotate the token" --how "secret reissue \$GH_TOKEN, then paste it in the GitHub settings"); rc=$?
ev "owner-todo add plain text naming a key: accepted" '[ $rc = 0 ] && [ -n "$out" ]'

err=$("$BIN/memory" note "the deploy uses token=$key" 2>&1 >/dev/null); rc=$?
ev "memory note secret-like: exit 2, rule named, inbox empty" '[ $rc = 2 ] && grep -q "never a secret" <<<"$err" && [ -z "$(ls "$T/store/inbox")" ]'
grep -q "$key" <<<"$err" && nok "memory note: the value is never echoed" "printed" || ok "memory note: the value is never echoed"

cat > "$T/stub/numpy.py" <<'PY'
PY
: > "$T/stub/soundfile.py"
err=$(PYTHONPATH="$T/stub" python3 "$ROOT/skills/kokoro-narration/render_narration.py" "$T/u.json" "$T/site/public/bundles/a1" 2>&1); rc=$?
ev "render_narration out under public/: exit 2, rule named, nothing made" '[ $rc = 2 ] && grep -q "never render into public/" <<<"$err" && [ ! -e "$T/site/public/bundles" ]'
exit $bad
