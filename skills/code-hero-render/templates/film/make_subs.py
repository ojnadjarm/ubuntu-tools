"""Burned-in type for both cuts: hook title, word-lit captions (cue words in coral), end card -> subs-16x9.ass, subs-4x5.ass."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "timeline.json")))
UNIT = json.load(open(os.path.join(HERE, "vo", "unit.json")))
CUES = json.load(open(os.path.join(HERE, "vo", "render", "cues.json")))["clips"]
CORAL = r"{\1c&H6E8FFF&}"  # #FF8F6E in ASS BGR
WHITE = r"{\1c&HFFFFFF&}"
TITLE = {"16x9": "What makes Claude " + CORAL + "happy?", "4x5": r"What makes\NClaude " + CORAL + "happy?"}
CARD = "Built by " + CORAL + "Claude"

FMT = {
    "16x9": dict(w=1920, h=1080, cap=58, capv=64, side=160, title=116, title_y=1010, card=84, card_y=500, plate=(980, 200)),
    "4x5": dict(w=1080, h=1350, cap=56, capv=120, side=80, title=104, title_y=1262, card=80, card_y=600, plate=(820, 190)),
}


def ts(t):
    t = max(0.0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def sentences():
    """[(start, end, [(word text, s, e, is_cue)])] in absolute seconds, one per script sentence (b0 is the title)."""
    out = []
    for clip in UNIT["clips"]:
        b = clip["id"]
        if b == "b0":
            continue
        at = TL["beats"][b]["at"]
        words = CUES[b]["words"]
        i = 0
        for sent in clip["sentences"]:
            toks = sent.rstrip("|").split()
            row = []
            for tok in toks:
                cue = tok.startswith("{")
                text = tok.split("}", 1)[1] if cue else tok
                w = words[i]
                row.append((text, at + w["s"], at + w["e"], cue))
                i += 1
            out.append(row)
    return out


def header(f):
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {f['w']}
PlayResY: {f['h']}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Display SemiBold,{f['cap']},&H00FFFFFF,&H8CFFFFFF,&H78000000,&H00000000,0,0,0,0,100,100,0.5,0,1,3.2,0,2,{f['side']},{f['side']},{f['capv']},1
Style: Title,Inter Display,{f['title']},&H00FFFFFF,&H00FFFFFF,&H82000000,&H00000000,-1,0,0,0,100,100,0,0,1,5,0,2,60,60,0,1
Style: Card,Inter Display Medium,{f['card']},&H00FFFFFF,&H00FFFFFF,&H90000000,&H00000000,0,0,0,0,100,100,3,0,1,4,0,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build(name, f):
    lines = [header(f)]
    t0, t1 = 0.12, 2.95
    lines.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},Title,,0,0,0,,{{\\pos({f['w'] // 2},{f['title_y']})\\blur7"
                 f"\\fad(120,320)\\fscx92\\fscy92\\t(0,700,\\fscx100\\fscy100)}}{TITLE[name]}")
    rows = sentences()
    for k, row in enumerate(rows):
        start = row[0][1] - 0.12
        nxt = rows[k + 1][0][1] - 0.15 if k + 1 < len(rows) else 1e9
        end = min(row[-1][2] + 0.7, nxt)
        text = f"{{\\blur6\\fad(90,160)\\k{int(round((row[0][1] - start) * 100))}}}"
        for j, (w, s, e, cue) in enumerate(row):
            dur = (row[j + 1][1] - s) if j + 1 < len(row) else (e - s)
            k_ = f"{{\\k{max(1, int(round(dur * 100)))}}}"
            text += k_ + (CORAL + w + WHITE if cue else w) + (" " if j + 1 < len(row) else "")
        lines.append(f"Dialogue: 1,{ts(start)},{ts(end)},Cap,,0,0,0,,{text}")
    c0 = TL["card"] + 0.5
    pw, ph = f["plate"]
    lines.append(f"Dialogue: 0,{ts(c0)},{ts(TL['duration'] + 1)},Card,,0,0,0,,{{\\an5\\pos({f['w'] // 2},{f['card_y']})\\p1"
                 f"\\bord0\\1c&H000000&\\1a&H48&\\blur60\\fad(900,0)}}m 0 0 l {pw} 0 {pw} {ph} 0 {ph}{{\\p0}}")
    lines.append(f"Dialogue: 2,{ts(c0)},{ts(TL['duration'] + 1)},Card,,0,0,0,,{{\\pos({f['w'] // 2},{f['card_y']})\\blur8"
                 f"\\fad(900,0)\\fsp14\\t(0,2600,\\fsp4)}}{CARD}")
    path = os.path.join(HERE, f"subs-{name}.ass")
    open(path, "w").write("\n".join(lines) + "\n")
    print(path, len(rows), "caption lines")


for n, f in FMT.items():
    build(n, f)
