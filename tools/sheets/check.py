"""Nerves and vessels against the retinacula and aponeuroses: nothing lies in a sheet, and each runs on the side the books give it.

    python3 -I tools/sheets/check.py [arm] [leg]            (numpy, scipy, trimesh; a few seconds; ends SHEETS: PASS or FAIL)

It reads the finished detailed models. A sheet is a thin closed shell: the face that looks towards what the sheet holds down is
its inner one. A point of a nerve or vessel is looked at where it lies in front of or behind a sheet, not beside its rim.
- Nothing may lie more than DEEP inside a sheet.
- What a sheet's card says runs beneath it (`under` in sheet_parts.py) and what BENEATH adds lies behind it; what build.py
  brings clear of its outer face (`LIES_ON`) and what ABOVE adds lies in front of it. BOTH: branches on either side."""
import os
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import LAYERS, LIES_ON, LIMBS, Level, Marks, ROOT, quadriceps  # noqa: E402
from sheet_parts import PARTS  # noqa: E402
from wrap import MM, inside, unit  # noqa: E402

DEEP = .4 * MM
NEAR, BESIDE = 6 * MM, 1 * MM       # how far from a sheet something is looked at, and how far past its rim it no longer counts
RIM = .15                           # where a triangle looks neither towards nor away from what the sheet holds down (cosine)
FEW = .1                            # this share of a branch's points on the wrong side is the rim's doing
BENEATH = {
    'muscle.bicipital_aponeurosis_r': ['vein.brachial_r'],
    'muscle.palmar_aponeurosis_r': ['artery.superficial_palmar_arch_r', 'vein.superficial_palmar_arch_r', 'artery.common_palmar_digital_r'],
}
ABOVE = {
    'muscle.flexor_retinaculum_hand_r': ['artery.ulnar_r', 'vein.ulnar_r'],
}
BOTH = {
    'muscle.flexor_retinaculum_hand_r': ['nerve.median_r'],                              # its palmar branch runs in front of the retinaculum
    'muscle.extensor_retinaculum_hand_r': ['nerve.radial_r', 'artery.ulnar_r'],          # the end of the posterior interosseous nerve; the dorsal carpal branch
}


class Sheet:
    """points spread over a sheet, each with its normal and its face: 1 the outer one, -1 the inner one, 0 the rim"""

    def __init__(self, v, f, held, step=.3 * MM):
        u, g = np.unique(np.round(v, 6), axis=0, return_inverse=True)
        self.mesh = m = trimesh.Trimesh(u, g.ravel()[f], process=False)
        n, a = m.face_normals, m.area_faces
        c = m.triangles_center
        out = (n * unit(c - held.data[held.query(c)[1]])).sum(1)
        side = np.where(np.abs(out) > RIM, np.sign(out), 0).astype(int)
        i = np.repeat(np.arange(len(a)), np.maximum(1, np.ceil(a / step ** 2).astype(int)))
        r = np.random.default_rng(7).random((len(i), 2))
        s = np.sqrt(r[:, :1])
        t = m.triangles[i]
        self.p, self.n, self.side = t[:, 0] * (1 - s) + t[:, 1] * s * (1 - r[:, 1:]) + t[:, 2] * s * r[:, 1:], n[i], side[i]
        self.tree = cKDTree(self.p)

    def of(self, q):
        """how far the points q stand off the sheet, whether they lie in it, and on which side of it (0: beside its rim)"""
        d, i = self.tree.query(q)
        held = inside(self.mesh, q) if (d < 3 * MM).any() else np.zeros(len(q), bool)
        k, at = np.unique(i, return_inverse=True)       # (the way the whole face looks there: the rim itself looks sideways)
        n = np.array([unit(self.n[j][self.side[j] == self.side[c]].mean(0)) for c, j in zip(k, map(np.array, self.tree.query_ball_point(self.p[k], 3 * MM)))])[at]
        u = q - self.p[i]
        level = np.linalg.norm(u - (u * n).sum(1)[:, None] * n, axis=1) < BESIDE
        return d, held, np.where(level & ~held & (d < NEAR), self.side[i], 0)


def check(limb):
    region, mod = LIMBS[limb]
    full = Level(region, 'full', {k: Marks(os.path.join(ROOT, 'models', f'{region}_{k}')) for k in LAYERS})
    P, bad, seen = full.shapes(), [], 0
    for pid in mod.SHAPES:
        if pid == quadriceps.TENDON:
            continue
        v, f = P[pid]
        lo, hi = v.min(0) - NEAR, v.max(0) + NEAR
        card = [q[0] if isinstance(q, tuple) else q for q in PARTS[pid[7:-2]]['under']]
        held = [P[k + '_r'][0] for k in card if k + '_r' in P] or [x for x, _ in full.bones.values()]
        held = np.concatenate(held)
        sheet = Sheet(v, f, cKDTree(held[((held > lo) & (held < hi)).all(1)]))
        names = lambda table: {x for k in table.get(pid, ()) for x in ([k] if isinstance(k, str) else k)}      # noqa: E731
        both = names(BOTH)
        under, over = ({k + '_r' for k in card} | names(BENEATH)) - both, (names(LIES_ON) | names(ABOVE)) - both
        for k in [k for k in P if k.startswith(('nerve.', 'artery.', 'vein.'))]:
            q = P[k][0]
            q = q[((q > lo) & (q < hi)).all(1)]
            if not len(q):
                continue
            d, held, side = sheet.of(q)
            seen += bool(side.any() or held.any())
            if held.any() and d[held].max() > DEEP:
                j = np.where(held, d, 0).argmax()
                bad.append(f'{k} lies {d[j] / MM:.1f} mm in {pid} at {np.round(q[j], 4).tolist()}')
            for wanted, s, word in ((under, -1, 'in front of'), (over, 1, 'behind')):
                wrong = side == -s
                if k in wanted and wrong.sum() > FEW * (side != 0).sum():
                    bad.append(f'{k} runs {word} {pid} ({int(wrong.sum())} of {int((side != 0).sum())} points, one at {np.round(q[wrong][0], 4).tolist()})')
    return seen, bad


if __name__ == '__main__':
    faults = 0
    for limb in [a for a in sys.argv[1:] if a in LIMBS] or LIMBS:
        seen, bad = check(limb)
        faults += len(bad)
        print('\n'.join(bad + [f'{limb}: {seen} nerves and vessels at its sheets, {len(bad)} faults']))
    print('SHEETS:', 'FAIL' if faults else 'PASS')
    sys.exit(bool(faults))
