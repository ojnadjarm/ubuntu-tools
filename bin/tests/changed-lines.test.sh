#!/usr/bin/env bash
# changed-lines in throwaway repos: a planted case of each kind is named, a clean change is silent; the hand-back asks once, the commit hook stops.
set -uo pipefail
AGENTS=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); CL="$AGENTS/bin/changed-lines"
. "$AGENTS/bin/tests/lib/assert.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
export CLAIMS_FILE="$T/claims.md" AGENT_WORK="$T/aw" PRIVATE_VALUES="$T/private"; echo 'casa-secreta-42' >"$PRIVATE_VALUES"
R="$T/repo"; mkdir -p "$R/plug/tests"; git -C "$R" init -q; git -C "$R" remote add origin "$T/nowhere"
cat >"$R/test_a.py" <<'E'
def test_sum():
    assert 1 + 1 == 2
    assert 2 + 2 == 4
E
echo "<?php \$plugin->component = 'local_plug'; \$plugin->requires = 2024100700;" >"$R/plug/version.php"
printf '# one\n# old wall of prose here\n# that was there before\n# and stays where it is\nx = 1\n' >"$R/old.py"
git -C "$R" add -A; git -C "$R" commit -qm base

cat >"$R/clean.py" <<'E'
#!/usr/bin/env python3
"""Usage and help of a module
may be as long as it needs to be
because --help prints it
and nobody reads it as a comment."""


# Two lines of prose are fine,
# this is the second one.
def f(a):
    """One line."""
    return a
E
printf '/**\n * Short words about it.\n *\n * @param int $a the first of the two numbers\n *     which goes on for a while\n *     and then for a while more\n * @copyright 2026 Somebody\n */\n' >"$R/clean.js"
sed -i 's/x = 1/x = 2/' "$R/old.py"
is 'a clean change is silent' "$("$CL" "$R"; echo $?)" 0

printf '// This explains at length\n// what the next line does\n// and why it was once different\nlet a = 1;\n' >"$R/wall.js"
printf 'chromium.%s({ headless: %s })\n' launch false >"$R/shot.mjs"
printf '%s --kiosk page.html\n' google-chrome >"$R/kiosk.sh"
printf 'lives at casa-secreta-%s\n' 42 >"$R/where.md"
printf 'paid 83,%s € in May\n' 17 >"$R/paid.md"
sed -i '/2 + 2/d' "$R/test_a.py"
printf '<?php\n// Fix for ABC-%s.\n$x = 1; // phpcs:ignore\n' 12 >"$R/plug/lib.php"
printf '<?php\n$m = new \\ReflectionMethod($a, "b");\n' >"$R/plug/tests/a.php"
out=$("$CL" "$R"); rc=$?
is 'something found: exit 1' $rc 1
for want in 'wall.js:1 comment: 3' 'shot.mjs:1 browser: opens a window' 'kiosk.sh:1 browser: started without --headless and --mute-audio' \
  'where.md:1 private: a value of this machine' 'paid.md:1 private: an amount of money' 'test_a.py:1 test: test_sum has 1' \
  'plug/lib.php:2 moodle ticket-id' 'plug/lib.php:3 moodle suppression' 'plug/tests/a.php:2 moodle reflection'; do
  case $out in *"$R/$want"*) ok "names $want" ;; *) nok "names $want" "$out" ;; esac
done
is 'each planted case once' "$(wc -l <<<"$out")" 9
case $out in *casa-secreta*|*83,17*) nok 'a private value is not printed' "$out" ;; *) ok 'a private value is not printed' ;; esac

row() { printf '{"type":"user","timestamp":"%s","message":{"role":"user","content":"%s"}}\n' "$(date -u -d '1 minute ago' +%FT%TZ)" "$1"; }
export GIT_COMMITTER_DATE='2020-01-01T00:00:00'; git -C "$R" commit -q --amend --no-edit; unset GIT_COMMITTER_DATE
A="$T/agent.jsonl"; row 'look at it' >"$A"
printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Write","input":{"file_path":"%s"}}]}}\n' "$R/wall.js" >>"$A"
stop() { printf '{"agent_id":"a","agent_transcript_path":"%s","stop_hook_active":false}' "$A" | "$AGENTS/adapters/claude/hooks/subagent-stop-gate.py" 2>&1; echo "rc $?"; }
one=$(stop)
is 'hand-back: only the lines of this agent' "$(grep -c "$R/" <<<"$one") $(grep -c 'wall.js:1' <<<"$one") $(tail -1 <<<"$one")" '1 1 rc 2'
row "Stop hook feedback: $(head -1 <<<"${one#*]: }")" >>"$A"
is 'hand-back: asked once' "$(stop)" 'rc 0'

mkdir -p "$T/home"; ln -s "$AGENTS" "$T/home/agents"; ln -s "$AGENTS/hooks/pre-commit" "$R/.git/hooks/pre-commit"
git -C "$R" add -A
HOME="$T/home" git -C "$R" commit -qm leak 2>"$T/err"; is 'commit hook stops a private value' "$? $(grep -c "is pushed" "$T/err")" '1 2'
HOME="$T/home" git -C "$R" commit -qm fine -- wall.js 2>"$T/err"; is 'commit hook lets the rest pass' "$? $(cat "$T/err")" '0 '
exit $bad
