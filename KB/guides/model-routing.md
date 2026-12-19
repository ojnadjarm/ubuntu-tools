# Which model runs a task: model routing by class (fix, touchup, build, review, plan, art)

Index: which model runs a task: by class, not topic; `model-route --table` (every class on Opus since T2728: fix, touchup, build, review at high; plan leads Opus workers and art works itself, both at xhigh; Fable only through `--owner-said`), `--class` on `po-work … start` and `discord-liaison job`, a Fable ask on an Opus class downgraded with one log line, `--owner-said` for his named model; 14-day baseline (T1728) · triggers: model, which model, Fable, Opus, routing, model routing, worker-max, planner, class, --class, model-route, downgrade, owner-said · skill: CLI model-route · verified 2026-12-19
Not for: test tiers of a finished diff (`change-class`, guide `change-tiers`).

## Pitfalls
- The class picks the model, never the topic: "audiovisual = Fable" sent 52 of 124 Fable runs to fixes, touch-ups and builds, and reviews
  ran on `worker-max`. A review is `review`, on `worker`, whatever the topic.
- `--owner-said` is recorded, not checked against his message: use it only with his own words.
- A downgrade line from `po-work` or the liaison is correct, not an error.
- A new CLI in `~/agents/bin` needs `~/agents/install.sh --links`, or live sessions get "command not found".

Pointer: `~/agents/bin/model-route`
