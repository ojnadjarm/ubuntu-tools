#!/usr/bin/env bash
# uninstall.sh refuses outside a container and runs inside one. Fixture-only: a copy of uninstall.sh in a temp
# harness dir with a stub env.sh, HOME a temp dir, systemctl and systemd-detect-virt shims; selftest first.
set -uo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)/uninstall.sh"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
H="$WORK/agents"; SHIM="$WORK/shim"; CALLS="$WORK/calls.log"
mkdir -p "$H/bin" "$H/units" "$SHIM" "$WORK/home/.local/bin"; : >"$CALLS"
. "$HOME/agents/bin/tests/lib/assert.sh"
cp "$SRC" "$H/uninstall.sh"; touch "$H/units/fx.service"
printf 'HARNESS_AGENT=none\nHARNESS_CONFIG=%s/config.env\n' "$WORK" >"$H/bin/env.sh"
printf '#!/bin/sh\necho "systemctl $*" >>"%s"\n' "$CALLS" >"$SHIM/systemctl"
printf '#!/bin/sh\n[ -e "%s/in-container" ]\n' "$WORK" >"$SHIM/systemd-detect-virt"
chmod +x "$SHIM"/*
run() { env -i HOME="$WORK/home" PATH="$SHIM:/usr/bin:/bin" bash "$H/uninstall.sh" "$@" 2>&1; }

[ "$(env -i PATH="$SHIM:/usr/bin:/bin" bash -c 'command -v systemctl; command -v systemd-detect-virt')" \
  = "$SHIM/systemctl"$'\n'"$SHIM/systemd-detect-virt" ] || { echo "selftest FAIL: shims not first on PATH"; exit 1; }
ok "selftest: systemctl and systemd-detect-virt are shims, harness dir and HOME are temp"

out=$(run); rc=$?
[ "$rc" = 2 ] && [[ $out == *"refused"*"never on the host"* ]] && [ ! -s "$CALLS" ] \
  && ok "on the host: refused with the rule, no systemctl call" || nok "host refusal" "rc=$rc $out $(cat "$CALLS")"

out=$(run --help); rc=$?
[ "$rc" = 0 ] && [[ $out == usage:* ]] && ok "--help still answers on the host" || nok "help" "rc=$rc $out"

touch "$WORK/in-container"
out=$(run); rc=$?
[ "$rc" = 0 ] && [[ $out == *"uninstall.sh: done"* ]] && grep -q "disable --now fx.service" "$CALLS" \
  && ok "in a container: runs (fixture unit disabled)" || nok "container run" "rc=$rc $out"

[ "$bad" = 0 ] && echo "PASS uninstall-refusal" || { echo "FAIL uninstall-refusal"; exit 1; }
