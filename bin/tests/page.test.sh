#!/usr/bin/env bash
# page fixture suite: local file:// pages in a temp dir (fluid, 1500 px fixed, left-aligned, noise), no network.
set -uo pipefail
BIN=$(dirname "$(readlink -f "$0")")/..
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
pass=0 fail=0
ok() { if eval "$2"; then echo "ok   $1"; pass=$((pass+1)); else echo "FAIL $1"; fail=$((fail+1)); fi; }
rows() { awk '$1 ~ /^[0-9]+$/ && $7 == "'"$2"'" {printf "%s ", $1}' <<<"$1"; }

case $T in "${TMPDIR:-/tmp}"/*) ;; *) echo "selftest: fixture dir $T is not a temp dir"; exit 1;; esac
head='<!doctype html><meta name=viewport content="width=device-width"><style>body{margin:0}'
echo "$head main{max-width:900px;margin:0 auto;padding:0 16px}</style><main><h1>Fluid</h1><p>Text that wraps.</p><div style=\"background:#eee;height:200px\"></div></main>" >"$T/fluid.html"
echo "$head main{width:1500px;margin:0 auto}</style><main><h1>Fixed</h1><p>Wide fixed page.</p></main>" >"$T/fixed.html"
echo "$head main{max-width:600px;padding:0 16px}</style><main><h1>Left</h1><p>Left-aligned column.</p></main>" >"$T/left.html"
echo "$head</style><canvas id=c style=\"width:100%;height:100vh;display:block\"></canvas><script>const c=document.getElementById('c');c.width=innerWidth;c.height=innerHeight;
const x=c.getContext('2d'),d=x.createImageData(c.width,c.height);for(let i=0;i<d.data.length;i++)d.data[i]=i%4==3?255:Math.random()*256;x.putImageData(d,0,0)</script>" >"$T/noise.html"

"$BIN/page" --help >/dev/null; rc=$?
ok "--help exits 0" '[ $rc = 0 ]'
"$BIN/page" >/dev/null 2>&1; rc=$?
ok "no url exits 2" '[ $rc = 2 ]'
"$BIN/page" "$T/missing.html" >/dev/null 2>&1; rc=$?
ok "missing file exits 2" '[ $rc = 2 ]'
"$BIN/page" "$T/fluid.html" --widths 400,abc >/dev/null 2>&1; rc=$?
ok "bad --widths exits 2" '[ $rc = 2 ]'

# The four browser runs go one after another: in parallel they cost ~25 % more CPU (T905).
"$BIN/page" "$T/fluid.html" >"$T/fluid.out"; echo $? >"$T/fluid.rc"
"$BIN/page" "$T/fixed.html" >"$T/fixed.out"; echo $? >"$T/fixed.rc"
"$BIN/page" "$T/left.html" --widths 400,1920 >"$T/left.out"; echo $? >"$T/left.rc"
"$BIN/page" "$T/noise.html" --sheet "$T/sheet.jpg" >"$T/noise.out"; echo $? >"$T/noise.rc"
res() { out=$(cat "$T/$1.out"); rc=$(cat "$T/$1.rc"); }

res fluid
ok "fluid page: rc 0, PASS at 400 768 1366 1920 2560" '[ $rc = 0 ] && [ "$(rows "$out" PASS)" = "400 768 1366 1920 2560 " ]'
ok "fluid page: symmetric 16/16 margins at 400" 'grep -qE "^400 +400 +400 +no +16 +16 +PASS" <<<"$out"'
res fixed
ok "1500 px page: rc 1, FAIL at 400 768 1366 only" '[ $rc = 1 ] && [ "$(rows "$out" FAIL)" = "400 768 1366 " ]'
ok "1500 px page: h-scroll named with scrollW 1500" 'grep -qE "^400 +400 +1500 +yes .*FAIL h-scroll" <<<"$out"'
res left
ok "left-aligned column: margins FAIL at 1920, PASS at 400" '[ $rc = 1 ] && [ "$(rows "$out" FAIL)" = "1920 " ] && grep -q "FAIL margins" <<<"$out"'

res noise
size=$(stat -c %s "$T/sheet.jpg" 2>/dev/null || echo 0)
ok "noise page --sheet: JPEG written, <= 200 KB ($size bytes)" '[ $rc = 0 ] && [ "$size" -gt 0 ] && [ "$size" -le 204800 ] && file "$T/sheet.jpg" | grep -q "JPEG image"'
ok "sheet line names the file and size" 'grep -qx "sheet $T/sheet.jpg $size bytes" <<<"$out"'
ok "browser runs headless with --mute-audio" 'grep -q "headless: true, args" "$BIN/page" && grep -q "args = \[.--mute-audio.," "$BIN/page"'
ok "resp-check still answers" '"$BIN/resp-check" "$T/fluid.html" -s 400 | grep -q "^PASS 1/1"'

mkdir "$T/site"; echo "$head</style><button onclick=\"document.title='hit '+innerWidth\">go</button><script>fetch('/none.json')</script>" >"$T/site/index.html"
out=$("$BIN/page" "$T/site" -o "$T/out" - <<'E'
await p.click('button'); ok('clicked', (await p.title()) === 'hit ' + w, await p.title()); await shot('after');
E
); rc=$?
ok "steps: a served folder, both sizes, rc 0" '[ $rc = 0 ] && grep -q "^390 *ok   clicked \"hit 390\"" <<<"$out" && grep -q "^1440 *ok   clicked \"hit 1440\"" <<<"$out"'
ok "steps: the failed request is named" 'grep -q "404 http://127.0.0.1:[0-9]*/none.json" <<<"$out"'
ok "steps: shots and one joined picture" '[ -s "$T/out/after-390.png" ] && [ -s "$T/out/after-1440.png" ] && [ -s "$T/out/sheet.jpg" ]'
out=$("$BIN/page" "$T/site" -s 1440 -o "$T/out" -e "ok('never', false); await p.click('#none', { timeout: 200 })"); rc=$?
ok "steps: a false ok and a throw give rc 1 and a shot of the moment" '[ $rc = 1 ] && grep -q "FAIL never" <<<"$out" && grep -q THROWN <<<"$out" && [ -s "$T/out/thrown-1440.png" ]'

# A canvas that stays empty until a slow file arrives, then draws with no DOM change; with ?move it never stops.
cat >"$T/site/late.html" <<'E'
<!doctype html><style>body{margin:0}canvas{display:block;width:100vw;height:100vh}</style><canvas id=c></canvas><script>
const x = c.getContext('2d');
setTimeout(() => fetch('/index.html').then(() => setTimeout(() => { x.fillRect(0, 0, 300, 150); window.drawn = 1; }, 300)), 400);
if (location.search === '?move') setInterval(() => { x.fillStyle = x.fillStyle === '#ff0000' ? '#0000ff' : '#ff0000'; x.fillRect(0, 0, 300, 150); }, 170);
</script>
E
out=$("$BIN/page" --serve "$T/site" /late.html -o "$T/out" -e "ok('drawn', await p.evaluate(() => window.drawn === 1))"); rc=$?
ok "settling waits for a late drawing with no DOM change" '[ $rc = 0 ] && ! grep -q "not settled" <<<"$out"'
out=$("$BIN/page" --serve "$T/site" "/late.html?move" -s 800); rc=$?
ok "a page that never stops moving is checked after 10 s and says so" '[ $rc = 0 ] && grep -q "not settled after 10 s: the picture is moving" <<<"$out"'
"$BIN/page" --serve "$T/site" /nope.html -s 800 >/dev/null 2>"$T/err"; rc=$?
ok "layout check of a 404 page exits 2" '[ $rc = 2 ] && grep -q "HTTP 404" "$T/err"'

echo "page: $pass ok, $fail failed"
[ "$fail" = 0 ]
