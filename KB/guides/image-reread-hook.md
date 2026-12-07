# Image re-read guard: deny the 4th Read of an unchanged image, reset on compaction

Index: PreToolUse(Read) hook denies the 4th Read of an unchanged image per session+agent; PostCompact resets that context's counts (T495, T513) · triggers: image reread, re-read, read 3× already, image read denied, screenshot read limit, compaction, compact, postcompact, hook · skill: CLI hooks/image-reread.py · verified 2026-10-19

Not for screenshot policy in general (`guide fleet-habits`). Counts per `session_id` + `agent_id`; wiring in
`adapters/claude/settings.fragment.json`.

## Pitfalls (measured)
- PostCompact resets counts: `SessionStart` `source:"compact"` fires on the main thread only and `PreCompact` fires
  before the summary (the compaction can still fail).
- Claude Code 2.1.303 skips `PostCompact` for subagents in delegated-observation mode: those keep counts until the session ends.
- The owner runs `adapters/claude/install` (settings.json rule); dry-run first with
  `SETTINGS_OUT=<copy> python3 adapters/claude/merge-settings.py install …`.
- Hook input shape: `strings` on `~/.local/share/claude/versions/<ver>` around `hook_event_name:"PostCompact"`.

Code and tests: `hooks/image-reread.py`, `hooks/image-reread.test.py`.
