#!/bin/bash
# AI Avatars world pipeline: build, validate, still and test one world, every Godot/Python run under heavy + nice -n 19.
# usage: world.sh [--dry] [--ticket T<n>] build|validate|still|tests|all ID [X,Y K OUT.png]
set -euo pipefail
P=${AIW_P:-$HOME/projects/personal/ai-avatars/godot/agent-world}
TICKET=${TICKET:-T714} DRY=0
usage() { echo "usage: world.sh [--dry] [--ticket T<n>] build ID | validate ID | still ID X,Y K OUT.png | tests | all ID OUTDIR"; exit 2; }
while [ $# -gt 0 ]; do
  case $1 in
    --dry) DRY=1; shift ;;
    --ticket) TICKET=$2; shift 2 ;;
    -h|--help) usage ;;
    *) break ;;
  esac
done
[ $# -ge 1 ] || usage
run() {
  if [ $DRY = 1 ]; then echo "would: (cd $P) heavy run --ticket $TICKET -- nice -n 19 $*"; return 0; fi
  if command -v heavy >/dev/null; then (cd "$P" && heavy run --ticket "$TICKET" -- nice -n 19 "$@")
  else echo "world.sh: no heavy, nice only" >&2; (cd "$P" && nice -n 19 "$@"); fi
}
build() { run python3 tools/worldgen/build_world.py "tools/worldgen/worlds/$1.json" --out "assets/worlds/$1"; }
validate() { run godot --headless --audio-driver Dummy --path . -s tools/worldgen/validate_world.gd -- --offline "res://assets/worlds/$1"; }
still() { local out; out=$(realpath -m "$4"); run bash tools/render/run.sh still res://tools/worldgen/preview.tscn "$out" 90 -- --world "res://assets/worlds/$1" --at "$2" --zoom "$3" --avatars; }
cmd=$1; shift
case $cmd in
  build|validate) [ $# -eq 1 ] || usage; $cmd "$1" ;;
  still) [ $# -eq 4 ] || usage; still "$@" ;;
  tests) run godot --headless --audio-driver Dummy --path . res://tests/run_tests.tscn -- --offline ;;
  all)
    [ $# -eq 2 ] || usage
    at=$(python3 -c "import json,sys; print('%d,%d' % tuple(json.load(open(sys.argv[1]))['game']['spawn']['player']))" "$P/tools/worldgen/worlds/$1.json")
    build "$1"; validate "$1"; [ $DRY = 1 ] || mkdir -p "$2"; still "$1" "$at" 3 "$2/$1-spawn.png" ;;
  *) usage ;;
esac
