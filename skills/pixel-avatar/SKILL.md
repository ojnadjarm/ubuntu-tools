---
name: pixel-avatar
description: Pixel-art character sprite sheets for Godot. Use for avatar, NPC, character sprite sheet, walk cycle, sprite normal map, portrait. Not for maps (/pixel-scene).
---

# pixel-avatar

The way he picked for his pixel characters ("702 wins", over image-model sprites): a posed 3D shape, lit, turned into pixels.

```bash
S=~/.claude/skills/pixel-avatar/scripts
$S/new-avatar mira <chars>                                       # copy the template
python3 $S/preview.py --src <chars> mira walk /tmp/mira-walk.png # one animation in seconds: work here
python3 $S/build.py   --src <chars> --out <out> mira             # all sheets, portraits, layout.json
python3 $S/sheet.py   --src <out> --out ~/drop/<T> mira          # the sheet and video he looks at
```

1. Restyle in this order: palette, silhouette, poses. Colours come from `rig.RAMPS`; add a ramp there, never a loose colour.
2. Look at one preview, change, look again. Side views show the gait, the front shows sway.
3. Build once the preview is right: about 40 s, five times that for a detailed character.

A new pose knob must default to the old pose, or other rows change without anyone noticing.

Read when you need it: `reference/character.md` (what a character module holds, the walk, the hands) and
`reference/sheet.md` (the format Godot reads).
