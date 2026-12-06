#!/bin/bash
# Render a pixel-scene Godot project under headless weston on the real GPU (no window, no audio).
# usage: render.sh GODOT_DIR still OUT.png [FRAME] | render.sh GODOT_DIR movie OUT.avi SECONDS
set -u
P="$(cd "$1" && pwd)"; shift
[ -n "${2:-}" ] && set -- "$1" "$(realpath -m "$2")" "${@:3}"
SOCK=pxscene-wl-$$
RT=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
weston --backend=headless --renderer=gl --width=1920 --height=1080 --socket=$SOCK --idle-time=0 >/dev/null 2>&1 &
WP=$!
trap 'kill $WP 2>/dev/null' EXIT
timeout 10 wait-for --label weston --every 0.25 --until "[ -S $RT/$SOCK ]" --job $WP >/dev/null || exit 1
G="godot --path $P --display-driver wayland --audio-driver Dummy"
[ -d "$P/.godot" ] || WAYLAND_DISPLAY=$SOCK timeout 300 $G --import >/dev/null 2>&1
case "$1" in
  still) rm -f "$2"
         for try in 1 2 3; do
           WAYLAND_DISPLAY=$SOCK timeout 150 $G -- --shot "$2" --at "${3:-120}" ${4:-} 2>&1 | grep -E "SLICE|ERROR|SCRIPT|error" | head -30
           [ -s "$2" ] && break
           echo "retry $try: godot stalled at start"
         done
         [ -s "$2" ] ;;
  movie) mkdir -p "$(dirname "$2")"; rm -f "$2"
         for try in 1 2 3; do
           WAYLAND_DISPLAY=$SOCK timeout $(( $3 * 4 + 120 )) $G --write-movie "$2" --fixed-fps 30 --quit-after $(( $3 * 30 + 60 )) 2>&1 | grep -E "SLICE|ERROR|SCRIPT|error" | head -30
           [ -s "$2" ] && break
           echo "retry $try: godot stalled at start"
         done
         [ -s "$2" ] ;;
  *) echo "usage: render.sh GODOT_DIR still OUT.png [FRAME] | movie OUT.avi SECONDS"; exit 2 ;;
esac
