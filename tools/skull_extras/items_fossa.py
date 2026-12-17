"""Batch 4: the temporal fossa, one area over the bones of its floor (frontal, parietal, temporal squama,
sphenoid greater wing), outlined in the side view: temporal lines above, zygomatic arch and infratemporal crest
below, the zygomatic bone in front (both sides)."""
import numpy as np
from sk import load, outward

mm = 0.001
# the outline (z, y; mm) on the right side; the left side is its mirror (x -> -x keeps z, y)
ZY = np.array([(52, 1625), (40, 1645), (20, 1660), (0, 1667), (-20, 1667), (-40, 1658), (-55, 1640), (-58, 1620),
               (-48, 1600), (-30, 1591), (0, 1588), (40, 1590), (46, 1600), (50, 1612)], float) * mm
# where each piece's label sits (z, y; mm)
AT = {'frontal_bone': (38, 1632), 'sphenoid_bone': (36, 1600), 'parietal_bone': (-15, 1645), 'temporal_bone': (-12, 1605)}


def shapes():
    M = load()
    pieces = []
    for part in ['frontal_bone', 'sphenoid_bone', 'parietal_bone_r', 'parietal_bone_l', 'temporal_bone_r', 'temporal_bone_l']:
        s = -1 if not part.endswith('_l') else 1
        z, y = AT[part[:-2] if part.endswith(('_r', '_l')) else part]
        c, n = outward(M, part, np.array([s * 60 * mm, y * mm, z * mm]), [s, 0, 0], reach=0.04)
        side = (-1, 1) if s == -1 and not part.endswith('_r') else (s,)
        q = {'part': part, 'zy': ZY, 'side': side, 'anchor': (c, n), 'view': np.array([s * 0.9, 0.15, 0.3])}
        if side == (-1, 1):
            q['paired'] = True
        pieces.append(q)
    return {'temporal_fossa': {'part': 'frontal_bone', 'kind': 'area', 'pieces': pieces}}
