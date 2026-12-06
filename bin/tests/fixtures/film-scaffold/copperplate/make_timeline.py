"""Fixture: one Kokoro clip at 0.2 s -> a 2-second timeline.json."""
import json
c = json.load(open("vo/render/cues.json"))["clips"]["b0"]
at = 0.2
tl = {"fps": 24, "duration": 2.0, "card": 2.0, "beats": {"b0": {"at": at, "end": round(at + c["duration"], 3)}},
      "cue": {k: round(at + v, 3) for k, v in c["marks"].items()}}
json.dump(tl, open("timeline.json", "w"), indent=1)
print(tl)
