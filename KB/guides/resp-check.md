# Check a web page is responsive at 400/768/1366/1920/2560: no h-scroll, symmetric margins, one small contact sheet (`resp-check`)

Index: `resp-check <url|file> [--sheet out.jpg]`: headless --mute-audio check at 400/768/1366/1920/2560, one text row per width (scrollW vs vw, left/right content margin px, PASS|FAIL), rc 1 on any FAIL, optional 5-column contact sheet ≤ 200 KB instead of 5 PNG reads (T504) · triggers: responsive, resp-check, h-scroll, horizontal scroll, overflow, margins, symmetric margins, widths, 400 768 1366 1920 2560, breakpoints, screenshot widths, contact sheet, web ticket check, mobile layout · skill: CLI resp-check · verified 2026-10-20
The 5-width proof of every web ticket: text rows, one JPEG sheet only when a look is needed. Not for overlap or flicker
inside a lesson (guide lesson-visualcheck) or pixel diffs.

## Pitfalls
- Ragged text is not a margin: text counts by its block box, so a centred 900 px column with short lines reads 16/16 px at 400.
- A fixed 1500 px page centred with `margin:0 auto` fails only at 400/768/1366 and passes at 1920/2560.
- Content wholly left of 0 or right of scrollW is ignored; partly clipped content counts from 0.
- Each width reloads the page, so layout done by JS on load is measured honestly (~3.5 s for 5 widths).

Pointer: `bin/resp-check`, `bin/tests/resp-check.test.sh`.
