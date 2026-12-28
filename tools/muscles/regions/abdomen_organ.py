"""The digestive organs of the belly proper (a layer of the thorax region, beside the belly wall and the diaphragm):
abdominal part of the oesophagus, the omenta, the transverse mesocolon and the parietal peritoneum, stomach, jejunum and ileum
with their mesentery, large intestine down to the descending colon, duodenum and pancreas, spleen, liver with its ligaments,
gallbladder and bile ducts. The geometry is made by tools/organs/belly (README there) and handed over as WORK/raw.npz."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'organs', 'belly'))
from pieces import SHEETS_ON_ORGANS, members_at, of_place, region_parts  # noqa: E402

PARTS = region_parts('abdomen')
MEMBERS = members_at('abdomen')
BONES = ['models/thorax/thorax_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb', 'models/pelvis/pelvis_{level}.glb']
_full = sum(p[3] for p in of_place('abdomen'))
# (the detailed level keeps every piece as tools/organs/belly made it; the lighter levels are for far views)
BUDGET = {'full': _full + 20000, 'medium': int(_full * 0.45), 'low': int(_full * 0.18)}
MIN = {'full': 300, 'medium': 200, 'low': 120}
FINE_NORMALS = True
# the sheets that lie on other organs cast no contact shade on them
NO_SHADE = SHEETS_ON_ORGANS
SOURCE = ('BodyParts3D (CC BY-SA 2.1 Japan): oesophagus, stomach, duodenum, large intestine, appendix, liver, gallbladder, pancreas, spleen. '
          'Small intestine, bile ducts, omenta, mesenteries, ligaments of the liver and parietal peritoneum built on these (tools/organs/belly).')
