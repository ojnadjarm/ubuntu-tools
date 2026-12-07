# One showcase page for the motion-video and gamedev stacks

Index: `showcase-page --out ~/drop/T745`: one responsive page with the newest non-scratch film (video, sheet, report, cpu_s + top 3 steps_cpu, review) and the newest C++ showcase drop (play.mp4, sheet, cpp-ci stages, last perf-cpp.csv row per pass), each with its open FOLLOWUPS lines and every number's age; media linked in place (T745); `--check --drop DIR [--max-age] [--json]` page + media check, rc 0/1/2 (T865) · triggers: showcase check, check page, stale media, showcase, showcase page, creative stacks, film and game, motion and gamedev, hero film, showcase-v2, owner preview, proof page, cpp-report, game report · skill: CLI showcase-page · verified 2026-10-20
One page with the newest finished film and the newest playable C++ showcase, their numbers and open flaws. Not for one render's
QC (`mv-report`) or the dashboard.

## Pitfalls
- `--out` must sit inside `~/drop` (links are relative); run `resp-check` on the served https URL, not the file path.
- A film whose drop copy was re-encoded (not byte-equal) shows "not found in ~/drop": drop the file again.
- `--check`: the preview lines say ok when media are linked, even if missing; the media lines carry the FAIL. A film built
  with `MV_LAYOUT=0` has no layout.txt, so its layout line always fails.
- The nightly perf-cpp.csv row is the template cube scene, not showcase-v2 (its p50 is on its cpp-ci `perf` row).

Pointer: `bin/showcase-page`, `bin/tests/showcase-page.test.sh`.
