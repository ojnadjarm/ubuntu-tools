# Look at or test a web page in one command (`page`)
Words: screenshot, shot script, playwright script, chromium launch, responsive, phone width, horizontal scroll, overflow, margins, click through, console errors, contact sheet, 400 768 1366 1920 2560, resp-check

`page <url|port|file|dir>` alone checks the layout at five widths. With `-` it runs your steps at phone and PC size at once:

    page 8080 --wait canvas.on -s 390x844,1440x900 - <<'E'
    await shot('start'); await p.click('#menu'); await settle(); ok('open', await box('nav')); await shot('menu')
    E

It serves a folder, draws on the GPU, prints page errors and failed requests, and joins the shots into one picture to read.
- Name what you wait for (`--wait`, `p.waitForSelector`): fixed sleeps were most of the time of the old shot scripts.
- A dialog or tour that opens seconds later is not in a settled page: wait for it by name.
- Steps that change data on a server run once per size: give one size.

Not for overlap or flicker inside a lesson (`npm run visualcheck` there) or pixel diffs.
Code: `bin/page` (`resp-check` is the same file), `bin/tests/page.test.sh`. Measured in T2960 (12-24).
