# Keep the work project services and the Moodle 4.5 env alive (restart policy, boot units, sentinel self-heal)

Index: keep the work project containers, its user units, moodle45 cron and the 4.5 site alive: unless-stopped, boot units, `pc status` keepalive section, sentinel bounded self-heal (3 tries then one push) (T269) · triggers: work project, keepalive, keep alive, moodle45, 4.5, project services, redis, mongo, middleware, frontend, restart policy, unless-stopped, self-heal, sentinel, stack down, boot · verified 2026-10-20
A work project container, user unit, the 4.5 cron timer or the 4.5 site is down, or a new service must be kept alive the same
way (`KEEPALIVE_UNITS` / `KEEPALIVE_HTTP` in config.env). Not for the Moodle code (the owner's repo, never edited).

## Pitfalls
- `docker stop` on an `unless-stopped` container keeps it down until the sentinel's `compose up -d`, within one 15-min tick.
- `pc status` caches docker and keepalive for 60 s: check with `pc status --fresh` after a fix.
- `<project>-middleware` orders `After=docker.service`, a system unit the user manager cannot see; at boot it may start before
  mongo/redis and rely on `Restart=on-failure`.

Pointer: `bin/pc-status` (keepalive), `bin/sentinel-check` (`bounded`, `fix_keepalive`), `bin/tests/sentinel-keepalive.test.sh`.
