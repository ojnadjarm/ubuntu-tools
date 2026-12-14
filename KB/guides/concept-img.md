# Generate AI concept art (character sheets) through OpenRouter under a hard dollar cap

Index: `concept-img --asked "<requester's words>" --model M --prompt-file F --out x.png --log spend.tsv [--start S] [--cap 2.00] [--ref img] [--resolution 2K] [--aspect 16:9]`: one OpenRouter Image API call, opt-in (exit 4 without the requester's words asking for an AI image: make it by code), $2 a job and $10 a month by default (exit 3), one notify at 80 % of the month, quote logged (T1035, T1632) · triggers: concept art, image generation, AI image, openrouter, nano banana, gemini image, seedream, turnaround sheet, callout sheet, character sheet, spend cap, image grant, asked, opt-in · skill: CLI concept-img · verified 2026-11-11

Ticket: T1035, T1632, T1633, T1634-V3, T1634-V5 · Last verified: 2026-11-11 by bin/tests/concept-img.test.sh (mock), bin/tests/vault-proxy.test.sh (fixture broker), bin/tests/vault-grant.test.sh, bin/tests/secret-mask.test.sh; 9 real calls 2026-10-21

## When to use
Only when the requester's own words ask for an AI, generated or concept image (owner 2026-11-11, T1632): create / draw /
design / represent = make it yourself by code (/code-hero-render, /char3d, /pixel-avatar, /familiars-style,
/cutaway-style, SVG, Blender by script). A generated image is a concept, never the delivered asset. Not for textures or
image-to-3D.

## The key is in the vault (T1634-V3)
- No key file exists any more: the key is sealed in the fleet-vault broker (class ruled). concept-img needs
  `FLEET_LEASE_OPENROUTER`, a lease from `secret grant openrouter --ticket T<n> --asked "<requester's words>"`; every
  call then goes to `http://127.0.0.1:$FLEET_VAULT_PORT/<lease>/openrouter/api/v1/...` and the broker adds the key.
- The broker grants only when the quote asks for an AI image (same words as the gate below), caps a lease at
  2.00 USD and all leases at 10.00 USD a month (its own log, `usage.cost`); a refusal is HTTP 403, concept-img exit 4.
- Launchers ask for the lease, never the agent (T1634-V5: a grant asked from inside agents.slice is refused and pushed
  to the owner): `agent-exec --secrets-from <brief>` on a line `AI image grant: "<quote>"` (= `Secrets: openrouter`
  with that quote) — `po-work run` passes its brief, a liaison job its `grant.md` (the first message asking for an AI
  image); `discord-liaison art` hands that inherited lease to concept-img. `secret log openrouter` shows each.
- New key: `secret replace openrouter` (no-echo paste), link https://openrouter.ai/settings/keys.

## The gate (T1632): one gate, in the tool
- `--asked "<verbatim quote>"` is required; the quote must name an AI/IA, generated, concept or image-model ask, else
  exit 4 with one line: "make it yourself by code; the image model needs the requester's own words asking for an AI
  image". The quote is logged in the spend TSV (`asked` column) and the month ledger.
- No lease and no explicit `OPENROUTER_KEY_FILE` (unset or empty) is exit 4 too. A liaison job or `po-work` worker
  gets a lease only from its grant line (`AI image grant: "<his exact words>"`, above); `discord-liaison art --asked
  "<quote>"` passes the lease and quote only when the quote is in the job's own messages.
- Caps (config keys, `config.example.env`): `CONCEPT_IMG_JOB_CAP` 2.00 a job (one `--log`) when no `--cap`;
  `CONCEPT_IMG_MONTH_CAP` 10.00 a calendar month over the ledger `CONCEPT_IMG_LEDGER` (~/agents/log/concept-img.tsv),
  both exit 3 before any POST; crossing 80 % of the month sends one `notify-owner` line.
- The AI-image check (`GRANT`, `lib/image_grant.py`) is shared by the liaison and `concept-img`. A refused `art`
  (concept-img exit 3 or 4) hands its daily image slot back.
- Historical (T1633): jobs without the grant once ran under `secret-mask` with a `/dev/null` key file; the vault
  retired both (T1634), and `secret-mask` has no caller left (it broke `sudo` and nested bwrap; guide secrets-vault).

## The path we took
No fleet image CLI existed. `concept-img` calls OpenRouter's dedicated Image API (`POST /api/v1/images`, base64 PNG in
`data[0].b64_json`, `usage.cost`), not chat completions. Before each call it reads `GET /api/v1/key` `data.usage`, takes
spent = max(usage - start, last logged total) and refuses (exit 3) when spent + reserve > cap. Each call appends model,
resolution, aspect, out, cost, key usage and the running total (last column) to a TSV.

## Exact commands
```bash
concept-img --asked "<his words asking for AI concept art>" --model bytedance-seed/seedream-5-0-flash \
  --prompt-file draft.txt --resolution 2K --aspect 16:9 --out draft.png --log spend.tsv --start <key usage at ticket start>
concept-img --asked "<same quote>" --model google/gemini-3-pro-image --prompt-file callouts.txt --ref turnaround.png --resolution 2K \
  --aspect 16:9 --out callouts.png --log spend.tsv --start <start>
# pick models and prices: curl -s https://openrouter.ai/api/v1/images/models/<id>/endpoints
```

## Pitfalls (measured)
- `--start 0` makes job spent = the key's lifetime usage, so the default $2 job cap refuses every call; omit `--start`
  (spent = the log's total) unless you read the key usage at the job's start (the liaison's `art` dropped it, T1632).
- Key usage lags a few seconds: 3 parallel calls all read 0.0056, so totals undercounted. Run calls one at a time; the
  CLI falls back to the logged total.
- `google/gemini-nano-banana-2.1` has one provider (Google AI Studio) and returned HTTP 429 quota 3 times on
  2026-10-21; `google/gemini-3-pro-image` (Vertex too) worked: $0.135 per 2K image (2752x1536 at 16:9).
- Cheap drafts: `bytedance-seed/seedream-5-0-flash` $0.018 per 2K image, returns JPEG (the CLI converts to PNG when
  `--out` ends in .png). Its "side" view drifts to three-quarter; ask for "strict orthographic 90-degree profile".
- Callouts stay on-model when the turnaround is passed back with `--ref`.
- urllib honours proxy env: the mock test sets `no_proxy=127.0.0.1` (a proxy answered 502 otherwise).

## Links
- Code: ~/agents/bin/concept-img
- Tests: `bash ~/agents/bin/tests/concept-img.test.sh` (localhost mock, no network)
- Design / results: ~/agent-work/research/2026-10-21/T1035/ (prompts, drafts, spend.tsv), ~/drop/T1035/ (pruned)
