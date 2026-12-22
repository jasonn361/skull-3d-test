"""Leg nerves: the part list lives in tools/nerves/leg.py (pieces = Z-Anatomy curves or built paths); the meshes are
made by tools/nerves/build_paths.py into WORK/raw.npz, which run_all.sh then reuses (no Blender extract)."""
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nerves', 'leg.py')
_s = importlib.util.spec_from_file_location('_leg_nerves', _p); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
PARTS = _m.PARTS
BONES = ['models/lower_limb/lower_limb_{level}.glb']
BUDGET = {'full': 90000, 'medium': 40000, 'low': 14000}
MIN = {'full': 200, 'medium': 120, 'low': 60}
SOURCE = ('Z-Anatomy Startup.blend, collection "7: Nervous system & Sense organs" (CC BY-SA 4.0): nerve centre lines; '
          'tubes rebuilt with measured thickness, on their textbook courses, and three nerves drawn from sources (tools/nerves)')
