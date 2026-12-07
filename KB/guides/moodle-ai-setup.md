# Set up Moodle AI: provider, placements, role access, hourly limits, usage policy

Index: Moodle 4.5+ AI in one idempotent step: provider instance, placements, placement caps for chosen roles only, user/site hourly limits, usage policy text; `ai-setup <env> --check` reads back (T424) · triggers: moodle ai, ai setup, ai provider, ollama, anthropic, claude provider, ai placements, rate limit, hourly limit, ai policy, usage policy, ai offer · skill /moodle-ai-setup · verified 2026-10-20
Not for: the work project's 4.5 site or the 5.2 dev site (real aicharts key); custom AI plugins.

## Pitfalls
- The AI policy text is the lang string `core_ai/userpolicy`, not an admin setting: it goes in a local language pack.
- Run PHP in the container as `-u www-data`: as root the policy file and caches in moodledata become root-owned.
- The `generate_image` action has no Ollama backend: it stays enabled but unused with Ollama.

Pointer: `~/.claude/skills/moodle-ai-setup/apply.php`
