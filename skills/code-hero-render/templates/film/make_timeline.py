"""Beat start times (VO placement) + Kokoro marks -> timeline.json with absolute cue times."""
import json
AT = {"b0": 0.5, "b1": 4.0, "b2": 11.0, "b3": 15.8, "b4": 20.2, "b5": 25.4, "b6": 30.8, "b7": 36.3,
      "b8": 42.5, "b9": 46.4, "b10": 53.0}
cues = json.load(open("vo/render/cues.json"))["clips"]
tl = {"fps": 24, "duration": 61.0, "ignite": 0.15, "card": 57.2, "beats": {}, "cue": {}}
for b, at in AT.items():
    c = cues[b]
    tl["beats"][b] = {"at": at, "end": round(at + c["duration"], 3)}
    for k, v in c["marks"].items():
        tl["cue"][k] = round(at + v, 3)
json.dump(tl, open("timeline.json", "w"), indent=1)
print(json.dumps(tl["cue"]))
