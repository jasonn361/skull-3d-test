"""What lies against the lungs and the pleura and does not give way to them (the firm neighbours), as one thing
that can be asked: how far is this point from the nearest of them, in which direction, and which is it.

They are: the pericardium (pericardium.py), the chest wall of the app's own models (ribs, costal cartilages,
sternum, the muscles between and inside the ribs), the diaphragm, the thoracic vertebrae, the muscles at the root
of the neck, the oesophagus, the trachea, and the vessels of the mediastinum and the root of the neck
(Z-Anatomy's curves with their own widths, as the vessel layer draws them): the ones the textbooks show as
grooves on the lungs (aorta, azygos veins, venae cavae, brachiocephalic, subclavian and carotid vessels).

Left out on purpose:
- the bronchi and the pulmonary vessels (they enter the lung at its hilum), the veins named after a lung (they
  run inside it) and the heart's own vessels (inside the pericardium);
- the thin vessels of the chest wall, the diaphragm and the root of the neck (under WIDE: intercostal, internal
  thoracic, phrenic, vertebral and the like). In the body they run in the wall outside the pleura and leave no
  mark on a lung; Z-Anatomy's curves for them float up to 7 mm inside its lungs. A lung that gave way to each
  of them would be covered in grooves, so they are for the vessel layer to lay on the wall (firm.left_out
  lists them);
- the intercostal nerves, for the same reason: they lie in the wall under the pleura, and beside the spine,
  where the models leave the spaces between the ribs open, their lines hang up to 2 mm in front of the ribs;
- the vessels of the abdomen and the arm (BELOW): the diaphragm or the chest wall lies between them and the lungs.

Each neighbour belongs to one or more of three walls (cavity.py smooths each wall on its own, so the slits
between two walls stay open for a lung's sharp borders): W the chest wall with the spine, M the mediastinum,
D the diaphragm.

All solids are kept as one triangle soup: the distance comes from one nearest-triangle search, the side from the
generalized winding number of the whole soup (the sum of its solids' numbers, so above 0.5 inside any of them).
The vessels join the soup as closed tubes round their centre lines (a search for the nearest centre line would
miss a wide vessel beside a thin one).

Run as a tool it only checks: the airway and the oesophagus against the pericardium (which gave way to them in
pericardium.py), so that nothing has to be bent.

Run: /tmp/bvenv/bin/python -I tools/organs/neighbours.py [WORK]"""
import sys, os, json, re
import numpy as np
import igl
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import outward, tube_mesh  # noqa: E402
from sources import WORK as WORK_DEFAULT, VESSELS, HEART_VESSELS, load_src, load_bp, LOBES, BP  # noqa: E402

CLEAR = 0.0004            # the airway's and the oesophagus's least distance from the pericardium
# the app's own models: (file, {start of a part's id: its group in the reports})
MODELS = [('models/thorax/thorax_full.glb', {'rib_': 'ribs', 'cartilage.costal_': 'costal cartilages', 'sternum_body': 'sternum', 'manubrium': 'sternum'}),
          ('models/thorax_muscles/muscles_full.glb', {'muscle.diaphragm': 'diaphragm', 'muscle.internal_intercostals': 'intercostal muscles',
                                                      'muscle.innermost_intercostals': 'intercostal muscles', 'muscle.external_intercostals': 'intercostal muscles',
                                                      'muscle.subcostales': 'subcostal muscles', 'muscle.transversus_thoracis': 'transversus thoracis'}),
          ('models/vertebral_column/vertebral_column_full.glb', {'vertebra_t': 'thoracic vertebrae'}),
          ('models/neck_muscles/muscles_full.glb', {'muscle.scalen': 'scalene muscles', 'muscle.longus': 'longus colli'})]
# vessels that enter a lung or run inside it
IN_LUNG = ('pulmonary', 'lobar', 'segmental', 'lingular', 'basal', 'bronchial', ' lung')
# vessels of the abdomen (under the diaphragm) and of the arm (outside the chest wall), by a whole word of their name
BELOW = re.compile(r'\b(abdominal|hepatic|portal|gastric|splenic|coeliac|mesenteric|renal|suprarenal|lumbar|axillary|brachial|cephalic|basilic)\b')
WIDE = 0.0045             # a vessel at least this wide near the lungs is one a lung gives way to
ALWAYS = ('azygos',)      # thinner, but they lie on the spine in the mediastinum
# the walls each group belongs to (see the top of this file); vessels belong to W and M
WALLS = {'pericardium': 'M', 'ribs': 'W', 'costal cartilages': 'W', 'sternum': 'W', 'intercostal muscles': 'W', 'subcostal muscles': 'W',
         'transversus thoracis': 'W', 'thoracic vertebrae': 'WM', 'scalene muscles': 'W', 'longus colli': 'W',
         'diaphragm': 'D', 'oesophagus': 'M', 'trachea': 'M'}
CHUNK = 1_500_000


class Firm:
    def __init__(self):
        self.groups = []
        self._v, self._f, self._g, self._n = [], [], [], 0
        self._walls = []
        self.ready = False

    def _group(self, name):
        if name not in self.groups:
            self.groups.append(name)
        return self.groups.index(name)

    def solid(self, group, v, f, walls=None):
        v = np.asarray(v, dtype=np.float64); f = outward(v, np.asarray(f, dtype=np.int64))
        self._v.append(v); self._f.append(f + self._n); self._g.append(np.full(len(f), self._group(group))); self._n += len(v)
        self._walls.append(walls if walls is not None else WALLS.get(group, 'WM'))
        self.ready = False

    def tube(self, group, line, walls=None):
        """line: [[x, y, z, width], ...]"""
        v, f = tube_mesh(line)
        if len(f):
            self.solid(group, v, f, walls)

    def wall(self, key):
        """the neighbours of one wall ('W', 'M' or 'D') as a Firm of their own"""
        out = Firm()
        n = 0
        for v, f, g, w in zip(self._v, self._f, self._g, self._walls):
            if key in w:
                out.solid(self.groups[g[0]], v, f - n, w)
            n += len(v)
        return out

    def inside(self, P):
        if not self.ready:
            self._prepare()
        P = np.ascontiguousarray(P, dtype=np.float64)
        return np.concatenate([igl.fast_winding_number(self.v, self.f, P[a:a + CHUNK]) > 0.5 for a in range(0, len(P), CHUNK)])

    def _prepare(self):
        self.v = np.ascontiguousarray(np.concatenate(self._v)); self.f = np.ascontiguousarray(np.concatenate(self._f))
        self.fg = np.concatenate(self._g)
        fn = np.cross(self.v[self.f[:, 1]] - self.v[self.f[:, 0]], self.v[self.f[:, 2]] - self.v[self.f[:, 0]])
        self.fn = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
        self.ready = True

    def at(self, P):
        """-> (signed distance to the nearest neighbour, below 0 inside one; the unit direction away from it; the
        index of its group in .groups)"""
        if not self.ready:
            self._prepare()
        P = np.ascontiguousarray(P, dtype=np.float64)
        S = np.empty(len(P)); N = np.empty((len(P), 3)); G = np.empty(len(P), dtype=np.int64)
        for a in range(0, len(P), CHUNK):
            p = P[a:a + CHUNK]
            d2, face, C = igl.point_mesh_squared_distance(p, self.v, self.f)
            d = np.sqrt(np.maximum(d2, 0))
            inside = igl.fast_winding_number(self.v, self.f, p) > 0.5
            n = (p - C) / np.maximum(d, 1e-12)[:, None]
            n[inside] *= -1
            flat = d < 1e-7
            n[flat] = self.fn[face[flat]]
            S[a:a + CHUNK] = np.where(inside, -d, d); N[a:a + CHUNK] = n; G[a:a + CHUNK] = self.fg[face]
        return S, N, G

    def signed(self, P):
        return self.at(P)[0]


def chest(work, sac=True, log=None):
    """the firm neighbours of the lungs and the pleura (see the top of this file)"""
    firm = Firm()
    if sac:
        p = np.load(os.path.join(work, 'pericardium.npz'))
        firm.solid('pericardium', p['pericardium__v'], p['pericardium__f'])
    for path, rules in MODELS:
        for name, g in trimesh.load(os.path.join(ROOT, path), process=False).geometry.items():
            group = next((grp for start, grp in rules.items() if name.startswith(start)), None)
            if group:
                firm.solid(group, g.vertices, g.faces)
    firm.solid('oesophagus', *load_src('Oesophagus', work)[:2])
    for v, f in sdf.bodies(*load_bp(BP['trachea'])):
        firm.solid('trachea', v, f)
    lungs = np.concatenate([load_src(n, work)[0] for n in LOBES])
    lo, hi = lungs.min(0) - 0.01, lungs.max(0) + 0.01
    used, left_out = set(), set()
    for name, o in json.load(open(VESSELS)).items():
        if name in HEART_VESSELS or any(w in name.lower() for w in IN_LUNG) or BELOW.search(name.lower()):
            continue
        near = [a for a in (np.asarray(line, dtype=np.float64) for line in o['lines']) if ((a[:, :3] > lo) & (a[:, :3] < hi)).all(1).any()]
        if not near:
            continue
        widest = max(float(a[((a[:, :3] > lo) & (a[:, :3] < hi)).all(1), 3].max()) for a in near) * 2      # (the dump keeps the radius)
        if widest < WIDE and not any(w in name.lower() for w in ALWAYS):
            left_out.add(name)
            continue
        for a in near:
            firm.tube('vessel: ' + re.sub(r'\.[lr]$', '', name), np.c_[a[:, :3], 2 * a[:, 3]], 'WM')         # (a tube takes the width)
        used.add(name)
    firm.vessels = sorted(used); firm.left_out = sorted(left_out)
    if log:
        log('firm neighbours:', sum(len(f) for f in firm._f), 'triangles in', len(firm._f), 'solids,', len(used), 'vessels;',
            len(left_out), 'thin wall vessels left out')
    return firm


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    p = np.load(os.path.join(WORK, 'pericardium.npz'))
    sac_at = sdf.signed_closest(p['pericardium__v'], p['pericardium__f'])
    air = np.load(os.path.join(WORK, 'airway.npz'))
    todo = [(k, air[k + '__v']) for k in sorted({n[:-3] for n in air.files if n.endswith('__v')})] + [('oesophagus', load_src('Oesophagus', WORK)[0])]
    bad = 0
    for key, v in todo:
        s = sac_at(v)[0]
        short = int((s < CLEAR).sum()); bad += short
        print(key, 'nearest to the pericardium mm', round(float(s.min()) * 1000, 2), '| points nearer than', CLEAR * 1000, 'mm:', short, flush=True)
    if bad:
        sys.exit('the pericardium did not give way everywhere: see pericardium.py (GAP)')
