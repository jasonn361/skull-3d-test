"""Leg vessels: the part list lives in tools/vessels/leg.py (pieces = Z-Anatomy curves or built paths); the meshes are
made by tools/vessels/build_paths.py into WORK/raw.npz, which run_all.sh then reuses (no Blender extract)."""
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vessels', 'leg.py')
_s = importlib.util.spec_from_file_location('_leg_vessels', _p); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
PARTS = _m.PARTS
BONES = ['models/lower_limb/lower_limb_{level}.glb']
BUDGET = {'full': 150000, 'medium': 60000, 'low': 22000}
MIN = {'full': 200, 'medium': 120, 'low': 60}
SOURCE = ('Z-Anatomy Startup.blend, collection "5: Cardiovascular system" (CC BY-SA 4.0): vessel centre lines and '
          'thickness; tubes rebuilt (tools/vessels)')
