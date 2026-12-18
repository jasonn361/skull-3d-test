"""Head and neck nerves (cranial nerves): the part list lives in tools/nerves/head.py; meshes by tools/nerves/build_paths.py (REGION=head)."""
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nerves', 'head.py')
_s = importlib.util.spec_from_file_location('_head_nerves', _p); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
PARTS = _m.PARTS
BONES = ['models/skull_{level}.glb']
BUDGET = {'full': 90000, 'medium': 45000, 'low': 18000}
MIN = {'full': 200, 'medium': 120, 'low': 60}
SOURCE = ('Z-Anatomy Startup.blend, collection "7: Nervous system & Sense organs" (CC BY-SA 4.0): cranial nerve centre lines; '
          'facial branches named by where they end, vagus kept to the root of the neck (tools/nerves/head_build.py)')
