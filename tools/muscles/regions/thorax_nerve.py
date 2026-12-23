"""Trunk nerves: the part list lives in tools/nerves/trunk.py; meshes by tools/nerves/build_paths.py (REGION=thorax)."""
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nerves', 'trunk.py')
_s = importlib.util.spec_from_file_location('_trunk_nerves', _p); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
PARTS = _m.PARTS
BONES = ['models/thorax/thorax_{level}.glb']
BUDGET = {'full': 60000, 'medium': 30000, 'low': 12000}
MIN = {'full': 200, 'medium': 120, 'low': 60}
SOURCE = ('Z-Anatomy Startup.blend, collection "7: Nervous system & Sense organs" (CC BY-SA 4.0): the intercostal nerves\' way '
          'beside the spine and over the belly; laid under their ribs and between the muscles of this model, the subcostal nerve '
          'drawn from sources (tools/nerves/routes_trunk.py)')
