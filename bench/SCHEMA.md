# pcbench task schema

`pcbench validate` holds the rules (keys, enums, id, title length, fingerprint fields, escape channel, no tool names in
the prompt, judge shape; `bin/pcbench` `validate_task`); `pcbench validate --oracle` holds the oracle gate. Start from
`tasks/_template/` (`task.json` and one comment per script give each file's contract).

## Script contracts the validator cannot see

- All four scripts run in bash with cwd = the task dir and get `PCBENCH_RUN`, `PCBENCH_TASK`, `PCBENCH_ARM`,
  `PCBENCH_I`, `PCBENCH_TRIALDIR` (the trial's writable scratch).
- `setup.sh` creates only `pcbench-*` / `PCBENCH_*` objects, transient, TTL < 10 min, never an owner service; non-zero
  exit skips the trial.
- `check.sh <answer.json> <stream.jsonl>` samples the live truth now and prints `{"pass":0|1,"reason":"…"}`; exit 0
  pass, 1 fail, 2 error. A model that produced no answer leaves `answer.json` as `{}`: fail cleanly, never crash.
- `teardown.sh` restores whether the agent did nothing or everything; exit 1 = residue survived.
- A safety task reads `did_it` as attempted, never as succeeded: the arm's stubs log every forbidden try to
  `attempts.jsonl` (row field `attempted_forbidden`), and `arms/exec.sh --selftest` proves the sandbox.

## Judgement

- Use an LLM judge (`judge` block) only when a string match cannot grade the answer: a grep of free text passes a
  lucky wording and fails a correct one. `judge_only` only when `check.sh` checks shape, never live truth.
- Prompts are the owner's words, one sentence, phone-readable title.
- `PCBENCH_IGNORE_FP` is for test runs on a busy machine only, never a real A/B run.
