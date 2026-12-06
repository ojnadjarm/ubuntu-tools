#!/bin/bash
# Record a Godot project (default: a row of every generated scene) under headless weston on the real GPU.
# usage: godot-check.sh PROJECT_DIR OUT_DIR [FRAMES]  -> OUT_DIR/f########.png (Movie Maker, 30 fps)
set -u
P=$1; OUT=$2; N=${3:-90}
SOCK=pf-wl-$$
RT=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
weston --backend=headless --renderer=gl --width=1280 --height=720 --socket=$SOCK --idle-time=0 >/dev/null 2>&1 &
WP=$!
trap 'kill $WP 2>/dev/null' EXIT
wait-for --label weston --every 0.25 --until "[ -S $RT/$SOCK ]" --job $WP >/dev/null || exit 1
G="godot --path $P --display-driver wayland --audio-driver Dummy"
[ -d "$P/.godot" ] || WAYLAND_DISPLAY=$SOCK timeout 300 $G --import >/dev/null 2>&1
mkdir -p "$OUT"; rm -f "$OUT"/f*.png
WAYLAND_DISPLAY=$SOCK timeout 200 $G --write-movie "$OUT/f.png" --fixed-fps 30 --quit-after "$N" 2>&1 | grep -E "SCENE|ERROR|SCRIPT|rror" | head -30
ls "$OUT"/f*.png 2>/dev/null | wc -l
