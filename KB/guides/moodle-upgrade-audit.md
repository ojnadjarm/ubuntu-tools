# Audit a Moodle site's plugins for an upgrade (keep / replace / remove per add-on)

Index: Moodle site add-ons vs the moodle.org directory for a target release (5.3): keep/replace/remove table as md + responsive html; `audit.py --container <app>` (T414) · triggers: plugin audit, upgrade audit, 5.3, supports 5.3, keep replace remove, pluglist, plugins directory, upgrade offer, add-ons, contrib plugins · skill /moodle-upgrade-audit · verified 2026-10-20
Not for: core plugins (skipped); never on the 4.5 work project env.

## Pitfalls
- Many "no 5.3 version" rows are maintainers not caught up yet (952 of 3114 name 5.3 on 2026-10-19): hence the 365-day rule before saying replace.
- `audit.py` does not create its output folder: `mkdir -p ~/drop/money/samples` first.
- `unshare -rn` is blocked here (uid_map): use `bwrap --unshare-net` for a no-network test.

Pointer: `~/.claude/skills/moodle-upgrade-audit/audit.py`
