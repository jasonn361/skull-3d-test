"""The digestive organs of the pelvis (a layer of the pelvis region): sigmoid colon with its mesentery, rectum, anal canal.
The geometry is made by tools/organs/belly (README there) and handed to these shared steps as WORK/raw.npz."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'organs', 'belly'))
from pieces import members_at, of_place, region_parts  # noqa: E402

PARTS = region_parts('pelvis')
MEMBERS = members_at('pelvis')
BONES = ['models/pelvis/pelvis_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb']
_full = sum(p[3] for p in of_place('pelvis'))
BUDGET = {'full': _full + 5000, 'medium': int(_full * 0.45), 'low': int(_full * 0.18)}
MIN = {'full': 300, 'medium': 200, 'low': 120}
FINE_NORMALS = True
SOURCE = ('BodyParts3D (CC BY-SA 2.1 Japan): colon, rectum, anal canal; the pelvic loop of the sigmoid colon laid out again in this pelvis, '
          'its mesentery built behind it (tools/organs/belly).')
