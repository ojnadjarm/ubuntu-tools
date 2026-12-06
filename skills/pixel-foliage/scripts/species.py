#!/usr/bin/env python3
"""Legacy entry for pixel-scene's foliage_bridge: re-exports the T710/T713 PRESETS from legacy/scripts (new code: plants.py)."""
import importlib.util
import os
import sys

_D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'legacy', 'scripts')
sys.path.insert(0, _D)
try:
    _spec = importlib.util.spec_from_file_location('pf_legacy_species', os.path.join(_D, 'species.py'))
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
finally:
    sys.path.remove(_D)
PRESETS = _mod.PRESETS
