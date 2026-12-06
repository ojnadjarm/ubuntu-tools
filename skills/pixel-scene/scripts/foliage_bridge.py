#!/usr/bin/env python3
"""Find the foliage generator: the pixel-foliage skill once it ships (SKILL.md + species.PRESETS), else the T707 stand-in."""
import importlib
import os
import sys

PIXEL_FOLIAGE = os.path.expanduser(os.environ.get('PIXEL_FOLIAGE', '~/.claude/skills/pixel-foliage'))
STAND_IN = os.path.expanduser('~/agent-work/research/2026-10-19/T707/gen')


def _import(d, name):
    if d not in sys.path:
        sys.path.append(d)
    return importlib.import_module(name)


def load(force=None):
    """Return (api, module, source dir); api is 'pf' (pixel-foliage presets) or 't707' (foliage.py functions)."""
    pf = os.path.join(PIXEL_FOLIAGE, 'scripts')
    ready = force == 'pf' or os.path.isfile(os.path.join(PIXEL_FOLIAGE, 'SKILL.md'))
    if force != 't707' and ready and os.path.isfile(os.path.join(pf, 'species.py')):
        mod = _import(pf, 'species')
        if hasattr(mod, 'PRESETS'):
            return 'pf', mod, pf
    if force != 'pf' and os.path.isfile(os.path.join(STAND_IN, 'foliage.py')):
        return 't707', _import(STAND_IN, 'foliage'), STAND_IN
    sys.exit('no foliage generator: install the pixel-foliage skill (or keep the T707 stand-in)')
