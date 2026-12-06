#!/usr/bin/env python3
"""Foliage ramps: Magic Forest day and the Darkwood night remap, level-for-level (level 0 = selective outline)."""
import numpy as np

# Each ramp: day and night lists of equal length; index = tone level. Shadows lean blue/violet, lights lean yellow.
RAMPS = {
    'leaf':    ('17262b 1d3a33 285636 3b7439 5e9640 8fbd52 c9e27c',
                '06071a 0b1a2b 102d3c 184449 27614f 448a66 84bc8a'),
    'leafblue': ('152430 1b3a3f 22544d 2f6f5a 4a8e64 79b36f b8db8e',
                 '06071a 0a1a2e 0f2e40 15434f 1f5c5e 357f74 6bb39d'),
    'willow':  ('1a2a2a 223f33 2f5b37 4a7a3a 74a046 a8c862 dcec96',
                '06071a 0b1b2c 11303c 1a4647 286052 438266 7cb486'),
    'pine':    ('101c26 15303a 1c4644 255e4c 357a52 559c5c 8cc474',
                '04061a 08152a 0c2638 123c46 1d5852 31765f 62a487'),
    'blossom': ('3a1d34 6a2c52 9a4670 c96a8e e898b0 fbc6d2 fff0ee',
                '0d0a1e 1a1430 2a1d48 47265c 6a3a78 9a5a96 d090c0'),
    'holly':   ('0e1b22 132c2c 1a4234 255a3c 357444 5a9a54 a8d88a',
                '04061a 08142a 0c2434 11363e 1a4c48 2e6a5a 6aa490'),
    'fern':    ('18282a 1f4031 2d5f35 467e36 6c9f3e 9ec456 d2e684',
                '06071a 0b1c2a 112f38 194544 255d4e 3c7c5c 76ad7e'),
    'grass':   ('1a2a2a 233f30 325c34 4b7a38 6f9a40 9fbe58 d0e07e',
                '06071a 0b1b2a 112d36 184240 22594a 37765a 6aa47a'),
    'bark':    ('1a1218 2f1f1f 47302a 5f4234 7a5940 9a7651 c09c72',
                '06071a 141428 22223a 302e48 403c58 544e6a 6c6884'),
    'stem':    ('263028 3f5a3c 5f7e4c 86a05e b2c47c dfe6a8 f4f6d8',
                '0a0c22 1b2a40 2a4058 3c5870 547490 7896b0 b0c8e0'),
    'berry':   ('2a0f1e 5a1428 902032 c83a3a ec6a5a ffa890 ffe0d0',
                '120820 2c1030 4c1640 7a2050 a8366a d0608a f0a0c0'),
    'flower':  ('1f2a4c 2c3f7a 3f5aa8 5f7ed0 8aa6ec b8ccfa eef2ff',
                '0a0c2a 141c48 1e2c6a 2c4290 4460b8 6a88dc a8c0f8'),
    'petal':   ('5a3a20 9a6a2a d8a03a f2c85a fbe08a fff2c0 ffffff',
                '1a1230 3a2a50 5a4070 8a6aa0 b89ad0 dcc8f0 ffffff'),
    'under':   ('1c2a2c 2a4440 3f6150 5e8466 84a87c aac896 d4e6b4',
                '06071a 0d1d2e 17344a 26505e 3a6e78 5a9496 9cc8c4'),
    'cap':     ('20304a 2a4a6a 3a6e8a 50a0b0 78d0c8 b0f0e0 f0fff8',
                '0a1430 14305a 1e5a88 2a90b0 50c8d0 a0f4ec f4fffc'),
}
# Leaf ramps whose underside shows the pale 'under' ramp when a gust flips the leaf (others: one level lighter).
UNDER_FROM = ('leaf', 'leafblue', 'willow', 'holly', 'fern', 'grass', 'pine')
# Night moon rim (back light on up/left silhouette edges) and contact-shadow RGBA per theme.
RIM = {'day': 'f4f2c0', 'night': 'a8e8ff'}
SHADOW = {'day': (18, 28, 40, 105), 'night': (2, 4, 16, 130)}
NAMES = list(RAMPS)
RID = {k: i for i, k in enumerate(NAMES)}


def hexes(s):
    return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split()], np.uint8)


TABLE = {th: np.stack([hexes(RAMPS[k][j]) for k in NAMES]) for j, th in enumerate(('day', 'night'))}
LEVELS = TABLE['day'].shape[1]


def rgb(theme, ramp_ids, levels):
    """Palette lookup: (H, W) ramp ids and integer levels -> (H, W, 3) uint8."""
    return TABLE[theme][np.clip(ramp_ids, 0, len(NAMES) - 1), np.clip(levels, 0, LEVELS - 1)]


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
