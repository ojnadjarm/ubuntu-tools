#!/bin/bash
# render.sh accepts a relative OUT path although godot --path resolves it inside GODOT_DIR (stub weston/godot, no GPU).
set -u
R="$(cd "$(dirname "$0")/../scripts" && pwd)/render.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin" "$T/rt" "$T/p/.godot" "$T/c"
cat > "$T/bin/weston" <<W
#!/bin/sh
for a; do case \$a in --socket=*) s=\${a#--socket=};; esac; done
python3 -c 'import socket,sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])' "$T/rt/\$s"; exec sleep 30
W
cat > "$T/bin/godot" <<'G'
#!/bin/sh
while [ $# -gt 0 ]; do case $1 in --path) cd "$2"; shift;; --shot|--write-movie) o=$2; shift;; esac; shift; done
mkdir -p "$(dirname "$o")"; echo x > "$o"; echo "$o" >> "${0%/bin/godot}/runs"
G
chmod +x "$T/bin/weston" "$T/bin/godot"
for m in "still out/s.png" "movie out/m.avi 1"; do
  rm -f "$T/runs"
  (cd "$T/c" && PATH="$T/bin:$PATH" XDG_RUNTIME_DIR="$T/rt" "$R" "$T/p" $m >/dev/null 2>&1); rc=$?
  set -- $m
  n=$(wc -l < "$T/runs" 2>/dev/null || echo 0)
  [ "$rc" -eq 0 ] || { echo "FAIL $1 rc $rc"; exit 1; }
  [ -s "$T/c/$2" ] || { echo "FAIL $1 output not in caller cwd"; exit 1; }
  [ "$n" -eq 1 ] || { echo "FAIL $1 godot ran $n times"; exit 1; }
done
echo "PASS render-relpath"
