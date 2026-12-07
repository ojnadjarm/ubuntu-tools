# Timed Moodle upgrade rehearsal 4.5 -> 5.3 with a tested rollback

Index: timed 4.5 -> 5.3 upgrade on a throwaway upstream site: backup, pg13->17, code swap, /public docroot, upgrade.php, theme check, smoke login, tested rollback, md report (T423) · triggers: upgrade rehearsal, upgrade time, upgrade duration, price upgrade, rollback test, dry-run upgrade, 4.5 to 5.3, public docroot, classic to boost · skill /moodle-upgrade-rehearsal · verified 2026-10-20
Not for: a customer's real site; its plugin list is `/moodle-upgrade-audit`.

## Pitfalls
- `/moodle-install` names projects `moodle<MM>`, so a 4.5 env would recreate the work project's containers: the rehearsal uses `moodle45r`, port 8145.
- Measured on XS data: upgrade window 110 s (upgrade.php 83.4 s, backup 12.8 s, pg move 4.5 s), rollback 17.6 s, fresh 4.5 install 78 s. Start only when `ci-window` allows.
- The backup is taken in maintenance, so a restore comes back in maintenance (HTTP 503 at login): a rollback runs `maintenance.php --disable`.
- upgrade.php moves `theme=classic` to boost (MDL-88351); 5.3 `public/theme` holds only boost.
- Compose flow maps: quote `${...}` (`{APACHE_DOCUMENT_ROOT: ${DOCROOT}}` breaks YAML).
- moodledata files are root-owned (CLI runs as root): tar inside the app container.

Pointer: `~/.claude/skills/moodle-upgrade-rehearsal/rehearse.sh`
