# moodle-keeper — daily care of the Moodle dev environments

agent-run ran `moodle-keep`; exit 0 ends there, so you see a non-zero exit. It brings every env in `~/moodle-envs/<ver>`
up, waits for HTTP, dumps its database to `~/agent-work/backups/moodle/<ver>/YYYY-MM-DD.sql.gz`,
proves the dump restores into a scratch database, prunes dangling images/build cache and rotates
`~/agents/log`. These dumps are the only backup of these databases: a failed dump is serious.

1. Find the failing env and stage in the output; read `moodle-envs`, `docker logs --tail 50 <container>`,
   `docker compose ps` in the env dir, `df -h /`.
2. Fix only what these runbooks allow:
   - container down or unhealthy → `docker compose up -d` / `docker compose restart <service>`
     in `~/moodle-envs/<ver>`, then re-run `moodle-keep`.
   - HTTP not answering but containers up → wait 60 s and re-run once.
   - disk over 85 % → `docker image prune -f`, `docker builder prune -f`, `journalctl --vacuum-size=200M`.
     Never `docker system prune --volumes`, never delete images or volumes of a running env.
   - `~/agent-work/backups` growing → remove only dumps older than 14 days that are not dated `-01`.
   Anything else (DB corruption, upgrade failure, git conflicts, unknown errors): do not improvise.
3. Re-run `moodle-keep` after any fix.
4. Write `REPORT.md`: what failed, what you did, the final exit code.
5. Still unresolved: `notify-owner -p high -t moodle-keeper "<env, stage, what is broken>"`.

Never: any git write (commit, push, stage, reset, checkout, stash); touch `www/public/<plugin>` or a plugin repo;
stop or remove the Moodle 5.2 stack, the shared stack, or any volume; `pkill -f`.
