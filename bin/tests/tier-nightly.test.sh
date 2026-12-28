#!/usr/bin/env bash
# tier-nightly on throwaway repos and a throwaway Moodle env, stub npm, mci and godot-test: which projects the night picks, the last line, red kept until green.
set -uo pipefail
BIN="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
. "$HOME/agents/bin/tests/lib/assert.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
P="$T/projects" W="$T/envs/5.2/www"; mkdir -p "$T/bin" "$P" "$W/local" "$T/envs/acme/www/local/v"
printf '#!/bin/sh\n[ "$1" = root ] && exit\necho "npm $1 $(basename "$PWD")" >>"%s/calls"\n[ "$1" = ci ] || exit "${RED_NPM:-0}"\n' "$T" >"$T/bin/npm"
printf '#!/bin/sh\necho "mci $1 $(pwd -P)" >>"%s/calls"\nexit "${RED_MCI:-0}"\n' "$T" >"$T/mci"
printf '#!/bin/sh\necho "gut $1 $(ls -x assets pack | xargs)" >>"%s/calls"\n' "$T" >"$T/gut"; chmod +x "$T/bin/npm" "$T/mci" "$T/gut"
repo() { git -C "$1" init -q; git -C "$1" add -A; git -C "$1" commit -qm base --date "${2:-now}"; }
plugin() { mkdir -p "$1"; echo "<?php \$plugin->component = '$2';" >"$1/version.php"; }

mkdir -p "$P/web/client" "$P/shell/tests" "$P/game/play/test" "$P/bare" "$P/theirs"
echo '{"scripts":{"test":"x"}}' | tee "$P/web/client/package.json" "$P/theirs/package.json" >/dev/null
plugin "$P/web/moodle/local/w" local_w; plugin "$P/stale" local_s; echo new >"$P/stale/notinenv.php"; echo notes >"$P/web/moodle/local/w/CLAUDE.md"
echo 'echo ran >>"$CALLS"' >"$P/shell/tests/a.test.sh"; touch "$P/game/play/project.godot" "$P/game/play/test/test_a.gd" "$P/bare/README.md"
mkdir "$P/game/play/"{assets,pack}; touch "$P/game/play/assets/font.ttf" "$P/game/play/pack/hall.res"; printf 'assets/\npack/\n' >"$P/game/.gitignore"
for r in web shell game bare theirs stale; do repo "$P/$r"; done
git -C "$P/theirs" remote add origin git@example.com:someone/theirs.git; git -C "$P/web" remote add origin git@example.com:me/web.git
git -C "$W" init -q; echo core >"$W/local/readme.txt"; git -C "$W" add local/readme.txt; git -C "$W" commit -qm core
git -C "$T/envs/acme/www" init -q; plugin "$T/envs/acme/www/local/v" local_v
cp -r "$P/web/moodle/local/w" "$W/local/w"; echo 'older notes' >"$W/local/w/CLAUDE.md"; plugin "$W/local/s" local_s; echo old >"$W/local/s/lib.php"; echo '//' >>"$W/local/s/version.php"
plugin "$W/local/only" local_only; plugin "$W/local/quiet" local_quiet; touch -d '3 days ago' "$W/local/quiet/version.php"

run() { : >"$T/calls"; env PATH="$T/bin:$PATH" HOME="$T/home" CALLS="$T/calls" TIER_REPOS="$P/*" \
  TIER_ENVS="$T/envs" TIER_MCI="$T/mci" TIER_GUT="$T/gut" TIER_STATE="$T/st" TIER_LOGDIR="$T/log" TIER_OWNER=me TIER_NEVER="$T/envs/acme" \
  "$@" >"$T/out" 2>&1; echo $?; }
N="$BIN/tier-nightly"

is 'dry run: rc 0, nothing run, no state' "$(run "$N" --dry-run; cat "$T/calls"; ls "$T/st" 2>/dev/null)" 0
is 'dry run names the plugin nobody ran mci on' "$(grep -c "^would run: local_only-5.2: mci full \[$W/local/only\]" "$T/out")" 1
is 'first night: rc 0' "$(run "$N")" 0
is 'each project its own suite' "$(sed "s|/tmp.*/stale|TMP/stale|; s|$T/||" "$T/calls" | LC_ALL=C sort)" "$(printf '%s\n' 'gut --all assets: font.ttf pack: hall.res' 'mci full TMP/stale' 'mci full envs/5.2/www/local/only' 'mci full envs/5.2/www/local/w' 'npm ci client' 'npm test client' ran)"
is 'last line: what ran, red, no suite' "$(tail -1 "$T/out")" 'tier-nightly: PASS · ran: game (Godot GUT), shell (tests/*.test.sh), stale (mci full local_s, style only: no env has HEAD), web (mci full local_w), web (npm test in client), local_only-5.2 (mci full) · red: none · no suite: bare'
is 'the day log ends with it' "$(tail -1 "$T/log/$(date +%F).txt")" "$(tail -1 "$T/out")"
is 'second night, nothing changed: nothing runs' "$(run "$N"; cat "$T/calls"; tail -1 "$T/out")" $'0\ntier-nightly: PASS · ran: none · red: none · no suite: none'
echo 1 >"$P/web/new"; git -C "$P/web" add -A; git -C "$P/web" commit -qm new; echo 2 >"$W/local/only/lib.php"; echo 3 >"$P/bare/README.md"; touch -d '+5 seconds' "$P/bare/README.md"
is 'a commit and a changed env plugin: only those, red runs twice, rc 1' "$(run RED_NPM=1 "$N"; grep -c '^npm test' "$T/calls"; grep -c '^mci' "$T/calls"; tail -1 "$T/out")" \
  $'1\n2\n2\ntier-nightly: FAIL · ran: web (mci full local_w), web (npm test in client), local_only-5.2 (mci full) · red: web (npm test in client) · no suite: none · not committed, so not tested: bare'
is 'a red project runs again the next night' "$(run "$N"; grep -c '^npm test' "$T/calls")" $'0\n1'
"$N" --bogus >/dev/null 2>&1; is 'bad argument: rc 2' $? 2
exit $bad
