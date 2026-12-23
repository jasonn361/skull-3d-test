"""The neck parts of the trachea and oesophagus (layers of the head and neck region, one for each body system). The person chose
(2026-12-22) to split both tubes at the neck border: these pieces end at the superior thoracic aperture, where
the chest parts in thorax_organ.py begin. Geometry: tools/organs."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'organs'))
from pieces import members_at, of_place, region_parts  # noqa: E402

PARTS = region_parts('neck')
MEMBERS = members_at('neck')      # (one model for each body system)
BONES = ['models/vertebral_column/vertebral_column_{level}.glb', 'models/larynx_cartilages/cartilages_{level}.glb']
_full = sum(p[3] for p in of_place('neck'))
BUDGET = {'full': _full + 500, 'medium': int(_full * 0.5), 'low': int(_full * 0.22)}
MIN = {'full': 300, 'medium': 200, 'low': 120}
FINE_NORMALS = True
SOURCE = ('BodyParts3D (CC BY-SA 2.1 Japan): trachea. Z-Anatomy Startup.blend (CC BY-SA 4.0): oesophagus. '
          'Cut at the superior thoracic aperture (tools/organs).')
