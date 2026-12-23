"""The organs of the chest (layers of the thorax region, one for each body system): heart (four chambers, four valves,
pericardium), trachea (chest part), bronchial tree, lungs (five lobes), pleura, oesophagus (chest part), thymus.
The geometry is made by tools/organs (README there) and handed to these shared steps as WORK/raw.npz."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'organs'))
from pieces import members_at, of_place, region_parts  # noqa: E402

PARTS = region_parts('thorax')
MEMBERS = members_at('thorax')      # (one model for each body system)
BONES = ['models/thorax/thorax_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb']
_full = sum(p[3] for p in of_place('thorax'))
# (the detailed level keeps every piece as tools/organs made it; the lighter levels are for far views)
BUDGET = {'full': _full + 20000, 'medium': int(_full * 0.45), 'low': int(_full * 0.18)}
MIN = {'full': 300, 'medium': 200, 'low': 120}
FINE_NORMALS = True
# the thin sacs that wrap other organs cast no contact shade on what they wrap
NO_SHADE = ['organ.pericardium', 'organ.pleura_r', 'organ.pleura_l']
SOURCE = ('Z-Anatomy Startup.blend (CC BY-SA 4.0): heart wall, aortic and pulmonary valve, lungs, oesophagus, thymus. '
          'BodyParts3D (CC BY-SA 2.1 Japan), the same body: trachea, bronchial tree, tricuspid and mitral valve. '
          'Pericardium and pleura built on these (tools/organs).')
