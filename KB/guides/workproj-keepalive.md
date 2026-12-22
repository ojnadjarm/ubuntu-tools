# Keep the work project's containers up
Words: stack down, redis, mongo, keepalive

A work project container or user unit is down, or a new service must be kept alive the same way (`KEEPALIVE_UNITS` /
`KEEPALIVE_HTTP` in config.env, both empty since T2648 deleted the 4.5 site and its cron on 12-16; the pattern stays for a
new service). Not for the Moodle code (the owner's repo, never edited).

- `docker stop` on an `unless-stopped` container keeps it down until the sentinel's `compose up -d`, within one 15-min tick.
- `pc status` caches docker and keepalive for 60 s: check with `pc status --fresh` after a fix.
- `<project>-middleware` orders `After=docker.service`, a system unit the user manager cannot see; at boot it may start before
  mongo/redis and rely on `Restart=on-failure`.

Code: `bin/pc-status` (keepalive), `bin/sentinel-check` (`bounded`, `fix_keepalive`), `bin/tests/sentinel-keepalive.test.sh`.
