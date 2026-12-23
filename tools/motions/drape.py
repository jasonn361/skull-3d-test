"""The muscles' own shapes while a Play runs (2026-12-22): how each muscle stretches, shortens, bulges and slides over
the bones and the muscles beside it when the arm goes from overhead to the side.

js/muscle_motion.js moves a muscle's points with the bones nearest to them. That holds for small turns; past about 60
degrees a broad muscle (the latissimus dorsi over the lower corner of the shoulder blade) crumpled or let the bone
through. This tool works the shapes out beforehand and js/muscle_drape.js plays them back:

1. every muscle the Play bends is a skin of points held to its bones at its painted origin and insertion
   (models/<layer>/landmark_regions.json) and free between them;
2. from rest to every step of the Play the bones are turned as the engine turns them (tools/motions/clip_check.py plan),
   and the free points settle: as rigid as possible (Sorkine and Alexa 2007), each muscle's length change spread
   evenly along its fibres, its thickness answering so that its volume stays (it bulges as it shortens);
3. a point may not enter a bone, or a muscle that lies deeper, further than it does at rest;
4. each solved shape is written as a few dozen small frames per muscle and step (a point, a 3x3 matrix), which the page
   blends (embedded deformation, Sumner 2007): about 10 KB a muscle.

usage: python3 tools/motions/drape.py muscle.latissimus_dorsi_r [...]     (needs numpy, scipy, trimesh)
       python3 tools/motions/drape.py sternoclavicular_elevation [...]    (a joint's own movement, content/joints.json)
       python3 tools/motions/drape.py --finish ...                        (only the finishing touch anew, on the shapes solved last)
writes content/drape/<muscle or movement>.json (all the muscles that Play bends); which of them are played: DRAPE and MOVES in shoulder.py
"""
import base64, json, os, re, sys, time
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt, map_coordinates
import trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clip_check as C

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
LAYERS = ['upper_limb_muscles', 'back_muscles', 'thorax_muscles', 'neck_muscles', 'lower_limb_muscles', 'pelvic_muscles', 'head_muscles']
GLB = {'upper_limb_muscles': 'muscles', 'back_muscles': 'muscles', 'thorax_muscles': 'muscles', 'neck_muscles': 'muscles', 'lower_limb_muscles': 'muscles', 'pelvic_muscles': 'muscles', 'head_muscles': 'muscles'}
CACHE = os.environ.get('DRAPE_CACHE', '/tmp/drape')
GAP = 0.0015        # a point that was clear of a bone at rest stays this far off it
MGAP = 0.001        # ... and this far off another muscle
I4 = np.eye(4)
MU = 0.3
SUB = 4             # each written step is reached in this many small ones
SLIDE = 0.002      # a sheet that slides over the shoulder blade keeps this far off it

# deep to superficial: a muscle gives way to the ones before it (its deeper neighbours), not the other way round
DEEP = ['subscapularis', 'serratus_anterior', 'supraspinatus', 'infraspinatus', 'teres_minor', 'subclavius', 'pectoralis_minor', 'coracobrachialis',
        'rhomboid_minor', 'rhomboid_major', 'levator_scapulae', 'brachialis', 'triceps_brachii', 'biceps_brachii', 'teres_major', 'latissimus_dorsi',
        'pectoralis_major', 'deltoid', 'trapezius']
# the neck's straps down to the shoulder girdle: bent too in the girdle's own movements (its joints' buttons), whose full range drew the
# platysma, carried by its two ends alone, into the muscles under it. In the muscles' Plays the page bends them (tools/motions/carry.py)
NECK = ['sternothyroid', 'sternohyoid', 'omohyoid', 'sternocleidomastoid', 'platysma']


# a broad sheet and what slides under it (bones, deeper muscles): that stays on its deep side
UNDER = {'latissimus_dorsi': ['scapula_r'], 'pectoralis_major': ['scapula_r', 'pectoralis_minor', 'coracobrachialis', 'subclavius']}
# a sheet that lies between the chest wall and the muscles over it: it never rises above where its own outer side lay
LID = {'serratus_anterior', 'rhomboid_major', 'rhomboid_minor'}

# what lies over a sheet's end by the arm: where that one turns whole with the arm, the sheet stays under it (the shoulder drawn back,
# the pectoralis major's tendon came through the front of the deltoid)
CAP = {'pectoralis_major': ['deltoid']}
# the teres major goes in front of the triceps' long head and stays there (in a shrug it came out behind it)
FRONT = {'teres_major': 'triceps_brachii'}


# the bones each muscle is held to (its attachments, as on its card); a painted point nearer another bone is not held there
ATTACH = {
    'subscapularis': ['scapula', 'humerus'], 'supraspinatus': ['scapula', 'humerus'], 'infraspinatus': ['scapula', 'humerus'], 'teres_minor': ['scapula', 'humerus'],
    'teres_major': ['scapula', 'humerus'], 'coracobrachialis': ['scapula', 'humerus'], 'deltoid': ['scapula', 'clavicle', 'humerus'],
    'triceps_brachii': ['scapula', 'humerus', 'ulna'], 'biceps_brachii': ['scapula', 'radius'], 'brachialis': ['humerus', 'ulna'],
    'serratus_anterior': ['scapula', 'rib_'], 'pectoralis_minor': ['scapula', 'rib_', 'cartilage.costal'], 'subclavius': ['clavicle', 'rib_', 'cartilage.costal'],
    'rhomboid_minor': ['scapula', 'vertebra_'], 'rhomboid_major': ['scapula', 'vertebra_'], 'levator_scapulae': ['scapula', 'vertebra_', 'axis', 'atlas'],
    'latissimus_dorsi': ['humerus', 'hip_bone', 'sacrum', 'vertebra_', 'rib_'], 'trapezius': ['scapula', 'clavicle', 'vertebra_', 'axis', 'atlas', 'occipital'],
    'pectoralis_major': ['humerus', 'clavicle', 'manubrium', 'sternum_body', 'cartilage.costal', 'rib_5_', 'rib_6_'],   # (VTT p. 83; held on the second
    # rib too, the outer end of its part from the collarbone stayed behind as that one rose, and a point stood out there)
    'sternothyroid': ['larynx.thyroid', 'manubrium', 'cartilage.costal_1'], 'sternohyoid': ['hyoid', 'clavicle', 'manubrium'], 'omohyoid': ['hyoid', 'scapula'],
    'sternocleidomastoid': ['temporal', 'occipital', 'clavicle', 'manubrium'], 'platysma': ['mandible', 'clavicle', 'manubrium'],
}
# the bones of them that carry its insertion (the humerus where none is named); its origin is held on the others
INSERT = {'serratus_anterior': ('scapula',), 'rhomboid_minor': ('scapula',), 'rhomboid_major': ('scapula',), 'levator_scapulae': ('scapula',), 'pectoralis_minor': ('scapula',),
          'subclavius': ('clavicle',), 'trapezius': ('scapula', 'clavicle'), 'biceps_brachii': ('radius',), 'triceps_brachii': ('ulna',), 'brachialis': ('ulna',),
          'sternothyroid': ('larynx',), 'sternohyoid': ('hyoid',), 'omohyoid': ('hyoid',), 'sternocleidomastoid': ('temporal', 'occipital'), 'platysma': ('mandible',)}

# The model's end reaches past its painted insertion here and there: on the shaft of the humerus what lies on the bone beside it is held as
# well, up to 3 cm along the surface (the lowest corner of the pectoralis major stayed 18 mm behind the bone as the shoulder went back).
# Not so the rotator cuff, whose tendons glide over the humeral head (held there the supraspinatus turned inside out under the acromion)
SHAFT = ('pectoralis_major', 'latissimus_dorsi', 'teres_major', 'deltoid')


EDGE = {'pectoralis_major': ('manubrium', 'sternum_body', 'cartilage.costal_1_', 'cartilage.costal_2_', 'cartilage.costal_3_', 'cartilage.costal_4_', 'cartilage.costal_5_',
                             'cartilage.costal_6_', 'cartilage.costal_7_', 'rib_5_', 'rib_6_'), 'latissimus_dorsi': ('rib_9_', 'rib_10_', 'rib_11_', 'rib_12_'),
        'platysma': ('clavicle', 'manubrium')}   # (its lower edge lies in the skin over them, which goes along)


# muscles that lie round a joint: they go round it with its turn (a share of the turn from one end to the other)
WRAP = {'deltoid', 'supraspinatus', 'infraspinatus', 'teres_minor', 'subscapularis', 'coracobrachialis', 'triceps_brachii', 'biceps_brachii'}
# what goes from the spine or the ribs to the shoulder blade: drawn together, often to less than half, and carried on from step to step it
# folded up (the rhomboids, the levator; with the arm overhead the serratus anterior was a heap of folds beside the blade); every step
# begins anew with each point at its share of the blade's turn, from one end to the other
STRAP = {'rhomboid_major', 'rhomboid_minor', 'levator_scapulae', 'serratus_anterior'}
BED = {'latissimus_dorsi', 'pectoralis_major', 'trapezius', 'platysma'}
# ... of these the trapezius lies on the shoulder blade's own muscles too, and they go with the blade: its bed goes along, by shares from the
# spine to the blade (kept where it lies at rest it held the sheet up as the shoulder went forward, and the sheet crumpled beside the blade)
ALONG = {'trapezius'}
# the platysma lies in the fascia of the neck: as its fibres shorten it gets thicker, not wider, and where it goes with the neck rather than
# with the collarbone it is held to it this much (free to buckle, it crumpled along its front edge and under the chin)
FASCIA = {'platysma': 0.15}
# what the sheets of the back glide over, that does not move itself: the shoulder blade takes the rhomboids over muscles that they do not
# touch at rest, and between the few points of the sheet those came through
DEEPER = ['iliocostalis', 'longissimus', 'spinalis', 'semispinalis', 'splenius_cervicis', 'splenius_capitis', 'serratus_posterior_superior', 'external_intercostals']
GLIDE = {b: DEEPER for b in ('rhomboid_major', 'rhomboid_minor', 'serratus_anterior', 'levator_scapulae')}
# the levator scapulae goes round the side of the neck on them: drawn straight from end to end as the blade rises or turns it went through
# them (with the trapezius taken off, two thirds of it were gone in its own Play)
ROUND = {'levator_scapulae'}
TRUNK = {'latissimus_dorsi', 'trapezius', 'pectoralis_major', 'pectoralis_minor', 'serratus_anterior', 'rhomboid_major', 'rhomboid_minor', 'platysma'}
FOSSA = {'infraspinatus', 'supraspinatus', 'subscapularis', 'teres_minor'}
GLENOID = np.array([-0.1674, 1.3819, -0.0266])   # (the shoulder joint's centre, content/joints.json)


def base(pid): return re.sub(r'^muscle\.(.*)_[rl]$', r'\1', pid)   # (a joint's movement: as it is)


# ------------------------------------------------------------------ the models
_muscle_scene = {}


def muscle_mesh(layer, pid):
    if layer not in _muscle_scene:
        p = os.path.join(ROOT, 'models', layer, 'muscles_full.glb')
        _muscle_scene[layer] = trimesh.load(p, process=False)
    s = _muscle_scene[layer]
    T, g = s.graph[pid]
    m = s.geometry[g].copy(); m.apply_transform(T)
    col = None
    try: col = np.asarray(m.visual.vertex_attributes['color'])[:, 3].astype(float)
    except Exception:
        try: col = np.asarray(m.visual.vertex_colors)[:, 3].astype(float) / 255
        except Exception: pass
    return np.asarray(m.vertices, float), np.asarray(m.faces), col


def runs(a):
    out, at = [], -1
    for i in range(0, len(a), 2):
        at += a[i] + 1
        out += range(at, at + a[i + 1] + 1)
        at += a[i + 1]
    return np.array(out, int)


def painted(layer, pid, what):
    """the triangles of a muscle's painted origin or insertion (full level)"""
    marks = json.load(open(os.path.join(ROOT, 'models', layer, 'landmark_regions.json')))['marks']
    b = 'muscle.' + base(pid) + '.' + what
    m = marks.get(b + '@' + pid) or marks.get(b)
    return runs(m['full']['t']) if m and 't' in m.get('full', {}) else np.zeros(0, int)


def weld(V, F):
    key = np.round(V / 2e-5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel(); G = inv[F]
    G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]
    return V[first], G, inv, first


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


# ------------------------------------------------------------------ how far a point is outside a bone
class Field:
    """signed distance to a set of bone meshes (negative inside) on a 2 mm grid, in their resting place"""
    def __init__(self, meshes, lo, hi, step=0.002):
        P, N = [], []
        for m in meshes:
            if not len(m.faces): continue
            n = max(500, int(m.area / 1.2e-6))
            s, f = trimesh.sample.sample_surface(m, min(n, 150000), seed=1)
            P.append(s); N.append(m.face_normals[f])
        P, N = np.vstack(P), np.vstack(N)
        keep = np.all((P > lo - 0.03) & (P < hi + 0.03), axis=1)
        P, N = P[keep], N[keep]
        self.lo, self.step = lo, step
        shape = np.maximum(2, np.ceil((hi - lo) / step).astype(int) + 1)
        gx = [lo[k] + step * np.arange(shape[k]) for k in range(3)]
        D = np.full(shape, 0.03, np.float32)
        if len(P):
            T = cKDTree(P)
            pts = np.stack(np.meshgrid(*gx, indexing='ij'), -1).reshape(-1, 3)
            d, i = T.query(pts, k=3, distance_upper_bound=0.03, workers=-1)
            ok = np.isfinite(d[:, 0])
            # the side: the nearest three samples vote (an edge has two facings)
            sg = np.zeros(len(pts))
            for k in range(3):
                g = np.isfinite(d[:, k])
                sg[g] += np.sign(np.einsum('ij,ij->i', pts[g] - P[i[g, k]], N[i[g, k]])) / np.maximum(d[g, k], 1e-5)
            v = np.where(ok, d[:, 0] * np.where(sg < 0, -1, 1), 0.03)
            D = v.reshape(shape).astype(np.float32)
        self.D = D
        self.G = [g.astype(np.float32) for g in np.gradient(D, step)]

    def at(self, X):
        c = ((X - self.lo) / self.step).T
        d = map_coordinates(self.D, c, order=1, mode='constant', cval=0.03)
        g = np.stack([map_coordinates(q, c, order=1, mode='constant', cval=0.0) for q in self.G], -1)
        return d, g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


class Round:
    """how far out from the middle of the trunk some still muscles reach, for each direction (1 degree) and height (2 mm)"""
    def __init__(self, meshes, lo, hi):
        self.lo = lo[1]; y = np.arange(lo[1], hi[1], 0.002); a = np.radians(np.arange(-110, 111)); A, Y = np.meshgrid(a, y, indexing='ij')
        d = np.stack([-np.cos(A), 0 * A, np.sin(A)], -1).reshape(-1, 3); O = np.c_[0 * Y.ravel(), Y.ravel(), np.full(Y.size, -0.01)] + 0.4 * d
        at, ray, _ = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.util.concatenate([trimesh.Trimesh(V, F, process=False) for V, F in meshes])).intersects_location(O, -d, multiple_hits=False)
        R = np.zeros(Y.size); R[ray] = np.maximum(0.4 - np.linalg.norm(at - O[ray], axis=1), 0); self.R = R.reshape(A.shape)
        # (past their edges as far out as there; whether there is something in that direction at all stands in `on`)
        self.on = self.R > 0; self.R = self.R[tuple(distance_transform_edt(~self.on, return_distances=False, return_indices=True))]

    def at(self, X):
        """how far outside them each point is (looking from the middle; where there are none: far)"""
        r = X - np.array([0, 0, -0.01]); c = np.stack([np.degrees(np.arctan2(r[:, 2], -r[:, 0])) + 110, (X[:, 1] - self.lo) / 0.002])
        on = map_coordinates(self.on.astype(np.float32), c, order=0, mode='constant', cval=0) > 0.5
        return np.where(on, np.hypot(r[:, 0], r[:, 2]) - map_coordinates(self.R, c, order=1, mode='nearest'), 1.0)


# ------------------------------------------------------------------ one muscle
class Muscle:
    def __init__(self, layer, pid, bones, trees):
        self.layer, self.pid = layer, pid
        V0, F0, col = muscle_mesh(layer, pid)
        self.V, self.F, self.inv, first = weld(V0, F0)
        self.belly = np.clip(col[first], 0, 1) if col is not None and len(col) == len(V0) else np.ones(len(self.V))
        n = len(self.V)
        self.N = normals(self.V, self.F)
        # held points: painted origin or insertion, and within 5 mm of a bone
        own = ATTACH.get(base(pid))
        near = [(b, *t.query(self.V, distance_upper_bound=0.006)) for b, t in trees.items() if not own or b.startswith(tuple(own))]
        D = np.array([d for _, d, _ in near]); names = [b for b, _, _ in near]
        self.hold = np.full(n, -1); self.end = np.zeros(n, int)   # end: 1 origin, 2 insertion
        for w, what in ((1, 'origin'), (2, 'insertion')):
            mine = np.array([(b.startswith(INSERT.get(base(pid), ('humerus',)))) == (w == 2) for b in names]) if own else np.ones(len(names), bool)
            if not mine.any(): continue
            Dw = np.where(mine[:, None], D, np.inf); best = Dw.argmin(0); dist = Dw.min(0)
            t = painted(layer, pid, what)
            t = t[t < len(F0)]
            v = np.unique(self.inv[F0[t]]) if len(t) else np.zeros(0, int)
            # (a trunk origin that is not on bone, from a sheath, a fascia or over the ribs' muscles, stays with the nearest bone of the trunk)
            if w == 1 and base(pid) in TRUNK and len(v):
                far = v[dist[v] >= 0.005]; tb = np.flatnonzero(mine)
                if len(far) and len(tb):
                    dd = np.array([trees[names[k]].query(self.V[far])[0] for k in tb])
                    self.hold[far] = tb[dd.argmin(0)]; self.end[far] = 1
                    if base(pid) == 'pectoralis_major' and len(far) < len(v):   # (its outer side goes with the bone that its own surface leads to:
                        # just under the collarbone the first rib's cartilage is as near, and the sheet creased between the two)
                        E = np.vstack([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]]); on = v[dist[v] < 0.005]
                        g = sp.coo_matrix((np.linalg.norm(self.V[E[:, 0]] - self.V[E[:, 1]], axis=1) + 1e-9, (E[:, 0], E[:, 1])), shape=(n, n)).tocsr()
                        src = sp.csgraph.dijkstra(g, directed=False, indices=on, min_only=True, return_predecessors=True)[2][far]; self.hold[far[src >= 0]] = best[src[src >= 0]]
            v = v[dist[v] < 0.005]
            self.hold[v] = best[v]; self.end[v] = w
        # the arm's long muscles bend by the shoulder only: further down they lie along the humerus
        if base(pid) in ('biceps_brachii', 'triceps_brachii', 'coracobrachialis'):
            hu = [k for k, b in enumerate(names) if b.startswith(('humerus', 'radius', 'ulna'))]
            side = 1 if names[hu[0]].endswith('_r') else -1
            v = np.flatnonzero((np.linalg.norm(self.V - GLENOID * [side, 1, 1], axis=1) > 0.075) & (self.V[:, 1] < GLENOID[1]) & (self.hold < 0))
            self.hold[v] = hu[0]; self.end[v] = 2
        # the pectoralis major's abdominal part: its lower end lies on the rectus sheath (no bone there)
        if base(pid) == 'pectoralis_major':
            tb = [k for k, b in enumerate(names) if b.startswith(('rib_', 'cartilage'))]
            v = np.flatnonzero(self.V[:, 1] < self.V[:, 1].min() + 0.02)
            self.hold[v] = np.array(tb)[np.array([trees[names[k]].query(self.V[v])[0] for k in tb]).argmin(0)]; self.end[v] = 1
        # a sheet's own edge where it lies on the bones it comes from is held there too, painted or not (VTT p. 83: the
        # pectoralis major from the cartilages of ribs 1 to 6 and from ribs 5 and 6; p. 68: the latissimus dorsi from the last four ribs)
        if base(pid) in EDGE:
            o = outward(self.V, self.N) > 0; E = np.vstack([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]])
            rim = cKDTree(self.V[np.unique(E[o[E[:, 0]] != o[E[:, 1]]])]).query(self.V)[0] < 0.012
            tb = [k for k, b in enumerate(names) if b.startswith(EDGE[base(pid)])]
            if tb: v = np.flatnonzero((D[tb].min(0) < 0.003) & rim & (self.hold < 0)); self.hold[v] = np.array(tb)[D[tb][:, v].argmin(0)]; self.end[v] = 1
        # the serratus anterior's slips: their front ends lie on the ribs they come from (the painted origin covers the first only)
        if base(pid) == 'serratus_anterior':
            rb = [k for k, b in enumerate(names) if b.startswith('rib_')]; sc = [k for k, b in enumerate(names) if b.startswith('scapula')][0]
            on = D[rb].argmin(0); far = trees[names[sc]].query(self.V)[0] > 0.1
            # (the upper slips end nearer to the shoulder blade than that: on every rib the last 25 mm of the way from the blade)
            E = np.vstack([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]])
            way = sp.csgraph.dijkstra(sp.coo_matrix((np.linalg.norm(self.V[E[:, 0]] - self.V[E[:, 1]], axis=1) + 1e-6, (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(), directed=False, indices=np.flatnonzero(self.hold == sc), min_only=True)
            for k in range(len(rb)):
                q = (on == k) & (D[rb[k]] < 0.005) & np.isfinite(way)
                if q.any(): far |= q & (way > way[q].max() - 0.025)
            v = np.flatnonzero((D[rb].min(0) < 0.005) & far)
            self.hold[v] = np.array(rb)[on[v]]; self.end[v] = 1
        # the subclavius goes straight from its inner end, on the first rib's cartilage, up to the collarbone; its origin is painted all
        # along the rib, and held there it bent at a right angle as the collarbone rose
        if base(pid) == 'subclavius':
            c = [k for k, b in enumerate(names) if b.startswith('cartilage.costal_1_')]; end = np.abs(self.V[:, 0]).min() + 0.018
            if c:
                self.hold[np.isin(self.hold, [k for k, b in enumerate(names) if not b.startswith('clavicle')])] = -1; self.end[self.hold < 0] = 0
                v = np.flatnonzero((D[c[0]] < 0.006) & (np.abs(self.V[:, 0]) < end)); self.hold[v] = c[0]; self.end[v] = 1
        # a muscle that fills a fossa of the shoulder blade lies fast on it, all but its part by the joint
        if base(pid) in FOSSA:
            k = names.index('scapula_r') if 'scapula_r' in names else names.index('scapula_l')
            v = np.flatnonzero((D[k] < 0.002) & (self.hold < 0) & (np.linalg.norm(self.V - GLENOID * [1 if names[k].endswith('_r') else -1, 1, 1], axis=1) > 0.045))
            self.hold[v] = k; self.end[v] = 1
        # a sheet that starts on the midline (the spines and the ligament or fascia over them) is held all along it
        mid = np.flatnonzero((np.abs(self.V[:, 0]) < 0.005) & (self.V[:, 2] < 0.03) & (self.hold < 0))
        vert = [k for k, b in enumerate(names) if b.startswith('vertebra') or b in ('sacrum', 'atlas', 'axis')]
        if len(mid) > 5 and base(pid) in ('latissimus_dorsi', 'trapezius', 'rhomboid_major', 'rhomboid_minor'):
            ys = np.array([bones[names[k]].centroid[1] for k in vert]) if vert else None
            if vert: self.hold[mid] = np.array(vert)[np.abs(self.V[mid, 1][:, None] - ys[None]).argmin(1)]; self.end[mid] = 1
        # what lies on the shaft of the humerus beside the painted insertion (SHAFT)
        if base(pid) in SHAFT and (self.end == 2).any():
            E = np.vstack([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]])
            way = sp.csgraph.dijkstra(sp.coo_matrix((np.linalg.norm(self.V[E[:, 0]] - self.V[E[:, 1]], axis=1) + 1e-6, (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(), directed=False, indices=np.flatnonzero(self.end == 2), min_only=True)
            for k, b in enumerate(names):
                if b.startswith('humerus'): v = np.flatnonzero((D[k] < 0.003) & (way < 0.03) & (self.hold < 0)); self.hold[v] = k; self.end[v] = 2
        self.bones = names
        used = sorted(set(self.hold[self.hold >= 0]))
        self.hold_ids = [names[k] for k in used]
        self.hold = np.array([used.index(h) if h >= 0 else -1 for h in self.hold])
        # the graph: the surface's edges, and links across its thickness and between loose pieces
        E = np.vstack([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]])
        W = sp.lil_matrix((n, n))
        a, b, c = self.V[self.F[:, 0]], self.V[self.F[:, 1]], self.V[self.F[:, 2]]
        def cot(u, v): return np.einsum('ij,ij->i', u, v) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-9)
        ct = np.stack([cot(b - a, c - a), cot(a - b, c - b), cot(a - c, b - c)], 1) / 2
        I = np.concatenate([self.F[:, 1], self.F[:, 2], self.F[:, 0]]); J = np.concatenate([self.F[:, 2], self.F[:, 0], self.F[:, 1]])
        w = np.concatenate([ct[:, 0], ct[:, 1], ct[:, 2]])
        S = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([I, J]), np.concatenate([J, I]))), shape=(n, n)).tocsr()
        S.data = np.clip(S.data, 0.08, 4.0)
        # across: from a point through the muscle to its other side
        T = cKDTree(self.V)
        d, j = T.query(self.V, k=min(60, n), distance_upper_bound=0.03)
        rows, cols = [], []
        for i in range(n):
            g = np.isfinite(d[i]) & (d[i] > 1e-6); q = j[i][g]; u = (self.V[q] - self.V[i]) / d[i][g][:, None]
            ok = (u @ self.N[i] < -0.8) & (self.N[q] @ self.N[i] < -0.4)
            if ok.any(): rows.append(i); cols.append(q[ok][0])
        self.across = np.array([rows, cols]).T.reshape(-1, 2)
        if len(rows): S = S + sp.coo_matrix((np.full(2 * len(rows), 0.5), (rows + cols, cols + rows)), shape=(n, n)).tocsr()
        # parts of one muscle that lie on each other (two sheets, a fold) stay together
        d, j = T.query(self.V, k=min(40, n), distance_upper_bound=0.006)
        G = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()
        reach = sp.eye(n, format='csr', dtype=bool)
        for _ in range(4): reach = (reach + reach @ (G > 0)).astype(bool)
        a = np.repeat(np.arange(n), j.shape[1]); b = j.ravel(); g = np.isfinite(d.ravel()) & (b != a)
        a, b, dd = a[g], b[g], d.ravel()[g]
        far = ~np.asarray(reach[a, b]).ravel(); a, b, dd = a[far], b[far], dd[far]
        o = np.lexsort((dd, a)); a, b = a[o], b[o]; one = np.r_[True, a[1:] != a[:-1]] if len(a) else np.zeros(0, bool)
        self.folds = np.stack([a[one], b[one]], 1) if len(a) else np.zeros((0, 2), int)
        if len(self.folds): S = S + sp.coo_matrix((np.full(2 * len(self.folds), 2.0), (np.r_[self.folds[:, 0], self.folds[:, 1]], np.r_[self.folds[:, 1], self.folds[:, 0]])), shape=(n, n)).tocsr()
        # how far each point lies from the muscle's other side
        self.thick = np.zeros(n)
        self.other = np.arange(n)
        if len(rows): self.thick[rows] = np.linalg.norm(self.V[rows] - self.V[cols], axis=1); self.other[rows] = cols
        # loose pieces: tied to the nearest point of the rest
        while True:
            k, lab = sp.csgraph.connected_components(S, directed=False)
            if k == 1: break
            big = np.bincount(lab).argmax(); A = np.flatnonzero(lab == big); Bv = np.flatnonzero(lab != big)
            dd, ii = cKDTree(self.V[A]).query(self.V[Bv]); o = np.argsort(dd)[:3]
            r, cc = Bv[o], A[ii[o]]
            S = S + sp.coo_matrix((np.full(2 * len(r), 0.5), (np.r_[r, cc], np.r_[cc, r])), shape=(n, n)).tocsr()
        self.S0 = S
        self.W = S.tocoo()
        self.deg = np.asarray(S.sum(1)).ravel()
        self.L = sp.diags(self.deg) - S
        self.fix = np.flatnonzero(self.hold >= 0); self.free = np.flatnonzero(self.hold < 0)
        self._fibres()
        # fibres slide past each other more easily than they stretch: edges across them count less. And a length change
        # is shared out over the whole fibre, tendon left out (a tendon hardly stretches): averaged along the fibres
        i, j = self.W.row, self.W.col; e = self.V[i] - self.V[j]; l = np.maximum(np.linalg.norm(e, axis=1), 1e-9)
        a2 = 0.5 * ((np.einsum('ij,ij->i', e, self.fib[i]) / l) ** 2 + (np.einsum('ij,ij->i', e, self.fib[j]) / l) ** 2)
        S = sp.coo_matrix((self.W.data * (0.3 + 0.7 * a2), (i, j)), shape=(n, n)).tocsr()
        self.S = S; self.W = S.tocoo(); self.deg = np.asarray(S.sum(1)).ravel(); self.L = sp.diags(self.deg) - S
        Sf = sp.coo_matrix((self.S0.tocoo().data * np.maximum(a2, 0.02) ** 3, (i, j)), shape=(n, n)).tocsr()
        Lf = sp.diags(np.asarray(Sf.sum(1)).ravel()) - Sf
        self.along = spl.splu((sp.eye(n) + 2500 * Lf).tocsc()).solve
        self.bshare = np.maximum(self.along(self.belly), 0.05)
        self.mu = MU * np.median(self.deg)
        self.tie(np.zeros(n))
        self.lam = np.ones(n); self.U = np.zeros((n, 3))
        # how much each point goes with each bone it is held to (a smooth share between the attachments): the first
        # guess of every step
        B = np.zeros((n, len(self.hold_ids))); B[self.fix, self.hold[self.fix]] = 1
        if len(self.free) and len(self.hold_ids) > 1:
            Lh = (self.L + 1e-6 * np.median(self.deg) * sp.eye(n)).tocsr()
            B[self.free] = spl.splu(Lh[self.free][:, self.free].tocsc()).solve(-(Lh[self.free][:, self.fix] @ B[self.fix]))
        elif len(self.hold_ids) == 1: B[:] = 1
        self.even = np.maximum(B, 0) / np.maximum(np.maximum(B, 0).sum(1, keepdims=True), 1e-9)
        B = np.maximum(B, 0) ** 3   # (sharper: the middle of a broad sheet stays, instead of being swung through the ribs)
        self.share = B / np.maximum(B.sum(1, keepdims=True), 1e-9)
        self.at = {b: I4 for b in self.hold_ids}

    def tie(self, tau):
        """tau: how strongly each point is held where its shares of the bones' turns put it; the solver's matrix with it"""
        self.tau = tau; A = (self.L + sp.diags(self.mu + tau)).tocsc()
        self.solve = spl.splu(A[self.free][:, self.free].tocsc()).solve if len(self.free) else None
        self.Afc = A[self.free][:, self.fix]

    def _fibres(self):
        """each point's fibre direction: the way a smooth field runs from the origin to the insertion"""
        n = len(self.V); phi = np.full(n, 0.5)
        fx = np.flatnonzero(self.end > 0); fr = np.flatnonzero(self.end == 0)
        self.fib = np.zeros((n, 3))
        if len(set(self.end[fx])) < 2: return
        val = (self.end[fx] == 2).astype(float)
        L = self.L.tocsr()
        phi[fx] = val; phi[fr] = spl.spsolve((L[fr][:, fr] + 1e-9 * sp.eye(len(fr))).tocsc(), -L[fr][:, fx] @ val)
        self.phi = phi
        i, j, w = self.W.row, self.W.col, self.W.data
        e = self.V[j] - self.V[i]; dp = phi[j] - phi[i]; l2 = np.maximum(np.einsum('ij,ij->i', e, e), 1e-12)
        g = np.zeros((n, 3)); np.add.at(g, i, (w * dp / l2)[:, None] * e)
        g -= np.einsum('ij,ij->i', g, self.N)[:, None] * self.N
        for _ in range(6):   # (smoothed over the neighbours)
            s = np.zeros((n, 3)); np.add.at(s, i, w[:, None] * g[j] / np.maximum(np.linalg.norm(g[j], axis=1, keepdims=True), 1e-9)); g = s
            g -= np.einsum('ij,ij->i', g, self.N)[:, None] * self.N
        self.fib = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def clear(self, d):
        """how far off a bone each point must stay: GAP, and the side further from it the muscle's thickness more"""
        return np.minimum(d, GAP + 0.7 * np.clip(d - d[self.other], 0, 0.008))

    def slips(self):
        """which piece of the muscle each point belongs to (its heads and slips are pieces of their own)"""
        if not hasattr(self, 'slip'):
            cone(self, np.zeros(len(self.V))); a, b, _ = self.edge
            self.slip = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(len(self.V),) * 2), False)[1]
        return self.slip

    def buried(self, X, E=None):
        """how far each point of a sheet's outer side lies under its own deep side, or under the points E of deeper muscles
        (looking from outside)"""
        N = self.smooth(normals(X, self.F) * self.top[:, None], 40); self.ON = N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        S = self.slips(); need = np.full(len(X), -1.0)
        # (each piece for itself: a slip that lies over the rest of its muscle is no fold of it. The pectoralis major's lowest slip
        # slides over the sheet above it as the arm comes across, and the sheet was lifted through it: a dark gap beside the slip)
        for s in range(S.max() + 1):
            d = (self.top < 0) & (S == s); f = self.F[d[self.F].all(1)]; o = np.flatnonzero((self.top > 0) & (S == s))
            B = np.vstack([X[d], X[f].mean(1)] + [(X[f[:, i]] + X[f[:, i - 1]]) / 2 for i in range(3)] + ([E] if E is not None and len(E) else []))
            if not len(B) or not len(o): continue
            B = B[np.unique(np.floor(B / 0.0025).astype(int), axis=0, return_index=True)[1]]   # (2.5 mm apart is close enough)
            p = cKDTree(X[o]).sparse_distance_matrix(cKDTree(B), 0.02, output_type='ndarray'); i = o[p['i']]; q = B[p['j']] - X[i]
            h = np.einsum('ij,ij->i', q, N[i]); e = np.sqrt(np.maximum(p['v'] ** 2 - h * h, 0)); w = 1 - np.clip((e - 0.004) / 0.008, 0, 1)
            np.maximum.at(need, i, (h + 0.003) * w * w * (3 - 2 * w))
        return need

    def smooth(self, x, k=8):
        d = self.deg if x.ndim == 1 else self.deg[:, None]
        for _ in range(k): x = 0.5 * x + 0.5 * (self.S @ x) / d
        return x


def quat(M):
    """a turn and shift as a dual quaternion (w, x, y, z), (w, x, y, z)"""
    q = trimesh.transformations.quaternion_from_matrix(M); t = M[:3, 3]
    d = 0.5 * trimesh.transformations.quaternion_multiply([0, *t], q)
    return q, d


def turned(V, share, Ms):
    """each point turned by its share of the bones' turns (dual quaternions, Kavan 2008: no loss of girth)"""
    Q = [quat(M) for M in Ms]; q0 = Q[0][0]
    q = sum(share[:, k:k + 1] * (a if a @ q0 >= 0 else -a) for k, (a, _) in enumerate(Q))
    d = sum(share[:, k:k + 1] * (b if a @ q0 >= 0 else -b) for k, (a, b) in enumerate(Q))
    n = np.linalg.norm(q, axis=1, keepdims=True); q = q / n; d = d / n
    w, u = q[:, :1], q[:, 1:]; dw, du = d[:, :1], d[:, 1:]
    R = V + 2 * np.cross(u, np.cross(u, V) + w * V)
    return R + 2 * (w * du - dw * u + np.cross(u, du))


def rotations(M):
    U, _, Vt = np.linalg.svd(M)
    d = np.sign(np.linalg.det(U @ Vt)); U[:, :, 2] *= d[:, None]
    return U @ Vt


SLOPE = 0.5        # in the girdle's own movements a height falls off along a sheet by half a millimetre a millimetre


def cone(m, o):
    """the heights o of a muscle's points, falling off around each by SLOPE along its surface"""
    if not hasattr(m, 'edge'):
        E = np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]); a, b = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]; m.edge = (a, b, np.linalg.norm(m.V[a] - m.V[b], axis=1) + 1e-6)
    a, b, l = m.edge
    for _ in range(15):
        q = o.copy(); np.maximum.at(q, a, o[b] - SLOPE * l)
        if np.abs(q - o).max() < 1e-5: break
        o = q
    return q


def outward(X, N):
    """how much a surface faces away from the middle of the trunk"""
    r = X - np.array([0, 0, -0.01]); r[:, 1] = 0
    return np.einsum('ij,ij->i', N, r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-9))


def dense(X, F):
    """a surface's points and its triangles' middles, and which way it faces there"""
    n = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    return np.vstack([X, X[F].mean(1)]), np.vstack([normals(X, F), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)])


def outdir(X):
    r = X - np.array([0, 0, -0.01]); r[:, 1] = 0
    return r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-9)


class Scene:
    """the bones of a Play, turned as the engine turns them, and the muscles it bends"""
    def __init__(self, layer, pid, log=print):
        self.layer, self.pid, self.log = layer, pid, log
        # (the rules for the girdle's own movements, the lid's place above all, hold for the deltoid's Play too, which takes the blade
        # just as far; the shapes of the latissimus dorsi's and the pectoralis major's Plays are from before them and stay as they are)
        self.girdle = not layer or base(pid) == 'deltoid'
        J = json.load(open(os.path.join(ROOT, 'content', 'joints.json')))
        if layer: self.data = json.load(open(os.path.join(ROOT, 'content', layer, 'motions.json')))
        else:   # (a joint's own movement: every layer's muscles that make it or help)
            self.data = {**J, 'muscles': {pid: [*J['motions'][pid].get('with', []), pid]}, 'helps': {}}   # (js/joint_motion.js: what goes along with it first)
            for L in LAYERS:
                for l in map(json.load(open(os.path.join(ROOT, 'content', L, 'motions.json'))).get, ('muscles', 'helps')):
                    for m, x in (l or {}).items(): self.data['helps'][m] = self.data['helps'].get(m, []) + x
        J = J['joints']
        for m in self.data['motions'].values():
            if m.get('joint') in J and not m.get('moving') and not self.data['joints'].get(m['joint'], {}).get('moving'): m['moving'] = J[m['joint']].get('moving')
        self.scale = (self.data.get('scale') or {}).get(pid, 1)
        on = set(self.data['muscles'][pid])   # (the acting muscle and those that help it: they bulge a little more)
        self.acting = {p for src in ('muscles', 'helps') for p, l in self.data.get(src, {}).items() if on & set(l)}
        self.bones = C.load_bones()
        self.deep = DEEP if layer else DEEP + NECK

    def turns(self, t, lead=1.0): return C.plan(self.data, self.data['muscles'][self.pid], t, self.scale * lead)

    def groups(self, T):
        """the moving bones by the turn they share: [[bones], turn]"""
        out = []
        for b, M in T.items():
            for g in out:
                if np.allclose(g[1], M, atol=1e-9): g[0].append(b); break
            else: out.append([[b], M])
        return out

    def pose(self, u):
        """u from -1 (rest) over 0 (the Play's start) to 1 (its end)"""
        return self.turns(max(u, 0.0), min(1.0, 1.0 + u))

    def setup(self, only=None):
        t0 = time.time()
        # (a Play that starts at rest: nothing moves on the way to its start, all bones would count as one)
        moves = lambda T: any(not np.allclose(M, I4, atol=1e-6) for M in T.values())
        probe = self.groups(self.pose(-0.37) if moves(self.pose(-0.37)) else self.pose(0.41))
        self.gr = [sorted(g[0]) for g in probe]
        self.of = {b: k for k, g in enumerate(self.gr) for b in g}
        trees = {b: cKDTree(np.vstack([m.vertices, trimesh.sample.sample_surface(m, max(200, int(m.area / 4e-6)), seed=1)[0]])) for b, m in self.bones.items() if len(m.faces)}
        self.mus, self.still, whole = [], [], {}
        for L in LAYERS:
            p = os.path.join(ROOT, 'content', L, 'motions.json')
            d = json.load(open(p))
            for pid in d.get('muscles', {}):
                V, F, _ = muscle_mesh(L, pid) if pid in _names(L) else (None, None, None)
                if V is None: continue
                lo, hi = V.min(0) - 0.006, V.max(0) + 0.006
                T = {b: t for b, t in trees.items() if np.all(self.bones[b].bounds[0] < hi) and np.all(self.bones[b].bounds[1] > lo)}
                if base(pid) in self.deep and any(b in self.of for b in T):
                    if only and base(pid) not in only: continue
                    m = Muscle(L, pid, self.bones, T)
                    gs = {self.of.get(b, -1) for b in m.hold_ids}
                    if len(gs) > 1: self.mus.append(m); continue
                    if gs and gs != {-1}: whole[base(pid)] = (V, F, *gs); continue   # (it turns whole with one bone)
                self.still.append((pid, V, F))
        self.mus.sort(key=lambda m: self.deep.index(base(m.pid)))
        lo = np.min([m.V.min(0) for m in self.mus], 0) - 0.03; hi = np.max([m.V.max(0) for m in self.mus], 0) + 0.03
        self.fields = []
        for k, g in enumerate(self.gr):
            ms = [self.bones[b] for b in g if b in self.bones and np.all(self.bones[b].bounds[0] < hi) and np.all(self.bones[b].bounds[1] > lo)]
            if not ms: self.fields.append(None); continue
            b0 = np.min([m.bounds[0] for m in ms], 0); b1 = np.max([m.bounds[1] for m in ms], 0)
            self.fields.append(Field(ms, np.maximum(b0 - 0.02, lo - 0.05), np.minimum(b1 + 0.02, hi + 0.05)))
        ms = [m for b, m in self.bones.items() if b not in self.of and np.all(m.bounds[0] < hi) and np.all(m.bounds[1] > lo) and len(m.faces)]
        self.ground = Field(ms, lo, hi, 0.0025)
        for m in self.mus:
            m.fields = list(enumerate(self.fields))
            m.rd = [m.clear(f.at(m.V)[0]) if f else None for f in self.fields]
            m.rg = m.clear(self.ground.at(m.V)[0])
            m.X = m.V.copy()
        for m in self.mus:
            if base(m.pid) in FASCIA:
                w = np.clip((m.even[:, [k for k, b in enumerate(m.hold_ids) if b not in self.of]].sum(1) - 0.15) / 0.35, 0, 1)
                m.tie(FASCIA[base(m.pid)] * np.median(m.deg) * w * w * (3 - 2 * w))
            m.bed = None
            if base(m.pid) in BED:
                P, N = dense(m.V, m.F); m.deepside = o = outward(P, N) < -0.3
                m.bed = (cKDTree(P[o]), P[o], -N[o])
                d, i = m.bed[0].query(m.V); m.rb = np.minimum(np.einsum('ij,ij->i', m.V - m.bed[1][i], m.bed[2][i]), np.where(m.thick > 0, 0.7 * np.minimum(m.thick, 0.008), 0))
                if base(m.pid) in ALONG:   # (the front of the neck's part, which goes to the collarbone, spans free: held up there its edge stood out as a hook)
                    m.rb -= 0.04 * np.clip((m.even[:, [k for k, b in enumerate(m.hold_ids) if b.startswith('clavicle')]].sum(1) - 0.1) / 0.3, 0, 1)
            m.under = [b for b in UNDER.get(base(m.pid), []) if b in self.of or not b.startswith('scapula')]; m.ease = 0.0
            self.sides(m); m.out = m.top
            q = [(V, F) for pid, V, F in self.still if base(pid) in DEEPER and pid[-2:] == m.pid[-2:]] if base(m.pid) in ROUND else []
            m.round = Round(q, lo, hi) if q else None
            if q: m.rr = np.minimum(m.round.at(m.V), np.where(m.top > 0, np.maximum(0.8 * np.minimum(m.thick, 0.008), MGAP), MGAP))
            m.front = FRONT.get(base(m.pid)) if self.girdle else None
            if m.front: m.under = [m.front]; m.out = np.where(m.smooth(m.N[:, 2], 4) >= 0, 1.0, -1.0)   # (its front is the side turned away from that muscle)
            m.lid = None
            if base(m.pid) in LID and m.top is not None:
                o = m.top > 0; N = m.N
                if self.girdle: N = m.smooth(m.N * m.top[:, None], 40); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)   # (the sheet's own, at its edges too)
                m.lid = (cKDTree(m.V[o]), m.V[o], N[o])
            # what lies under a muscle that turns whole with the arm stays there: seen from the arm, its outer side does not rise
            m.cap = None
            for q in CAP.get(base(m.pid), []):
                if q not in whole or m.top is None: continue
                r = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.Trimesh(*whole[q][:2], process=False)); d = outdir(m.V)
                o = (m.top > 0) & r.intersects_any(m.V + 1e-4 * d, d)
                if o.any(): m.cap = (cKDTree(m.V[o]), m.V[o], m.N[o], whole[q][2])
            m.beneath = []
            if m.under:   # (only what it covers at rest)
                r = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.Trimesh(m.V, m.F, process=False))
                for b in m.under:
                    q = next((k for k in self.mus if base(k.pid) == b), None)
                    if q: P = q.V; d = outdir(P)
                    elif b in self.bones: P = trimesh.sample.sample_surface(self.bones[b], 6000, seed=2)[0]; d = outdir(P)
                    else: continue
                    if m.front: c = cKDTree(m.V).query(P, distance_upper_bound=0.04)[0] < 0.04   # (all that is near: another stretch of it comes over the muscle)
                    elif b == 'scapula_r' and base(m.pid) == 'latissimus_dorsi': lo, hi_ = P[:, 1].min(), P[:, 1].max(); c = P[:, 1] < lo + 0.6 * (hi_ - lo)   # (its lower corner, which comes under it as the arm rises)
                    else: c = r.intersects_any(P + 1e-4 * d, d)
                    m.beneath.append((q, b, np.flatnonzero(c), P[c]))
                m.ru = np.maximum(self._over(m.V, m, np.vstack([x[3] for x in m.beneath]), m.V), 0)
        # the muscles that stay still, near the ones that move
        P, N = [], []
        for pid, V, F in self.still:
            if np.any(V.min(0) > hi) or np.any(V.max(0) < lo): continue
            c, n = V[F].mean(1), np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            c = np.vstack([V, c]); n = np.vstack([normals(V, F), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)])
            o = outward(c, n) > 0; P.append(c[o]); N.append(n[o])   # (the still ones are the trunk's: met from outside)
        self.SP = np.vstack(P) if P else np.zeros((0, 3)); self.SN = np.vstack(N) if N else np.zeros((0, 3))
        self.ST = cKDTree(self.SP) if len(self.SP) else None
        for m in self.mus:   # (which side is the outer one: of what is no trunk sheet the side further from the bones)
            if m.top is not None or self.ST is None: m.face = m.top if m.top is not None else np.ones(len(m.V)); continue
            d = self.ST.query(m.V)[0]; f0 = f = d - d[m.other]; E = np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]); p, q = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]
            w = np.maximum(np.einsum('ij,ij->i', m.N[p], m.N[q]), 0) ** 2 + 1e-6; sw = np.bincount(p, w, len(f))
            for _ in range(40): f = 0.1 * f0 + 0.9 * np.bincount(p, w * f[q], len(f)) / sw
            m.face = np.where(f >= 0, 1.0, -1.0)
        for x, m in enumerate(self.mus):
            m.rs = self._gap(m.V, self.ST, self.SP, self.SN)
            m.rm = [self._gap(m.V, *self._skin(q, q.V)) for q in self.mus[:x]]
        self.log(f'{self.pid}: {len(self.mus)} muscles bend, {len(self.still)} still; groups {[len(g) for g in self.gr]}; {time.time() - t0:.0f}s')
        for m in self.mus: self.log('  %-22s %5d points, %d folds, held %4d on %s' % (base(m.pid), len(m.V), len(m.folds), len(m.fix), ' '.join(f'{b}:{int((m.hold == k).sum())}' for k, b in enumerate(m.hold_ids))))

    @staticmethod
    def sides(m):
        """a trunk sheet's outer side (away from the chest) and its deep side, and which point lies under which"""
        m.top = None
        if base(m.pid) in TRUNK or base(m.pid) in ROUND:   # (the outer side of the sheet: the one away from the chest)
            f = outward(m.V, m.N); f0 = f = np.sign(f) * f * f
            E = np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]); a, b = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]
            w = np.maximum(np.einsum('ij,ij->i', m.N[a], m.N[b]), 0) ** 2 + 1e-6
            sw = np.bincount(a, w, len(f))
            for _ in range(40): f = 0.1 * f0 + 0.9 * np.bincount(a, w * f[b], len(f)) / sw
            m.top = np.where(f >= 0, 1.0, -1.0)

    @staticmethod
    def _skin(m, X):
        """a muscle's surface as others meet it: its points and its triangles' middles (a trunk sheet: its outer side)"""
        P, N = dense(X, m.F)
        if m.top is not None: o = np.r_[m.top > 0, m.top[m.F].sum(1) > 0]; P, N = P[o], N[o]
        return cKDTree(P), P, N

    @staticmethod
    def _gap(X, tree, P, N):
        """how far outside another muscle each point may come: its resting gap, or MGAP where it was clear"""
        if tree is None: return None
        d, i = tree.query(X, distance_upper_bound=0.012, workers=-1)
        ok = np.isfinite(d); g = np.full(len(X), MGAP)
        g[ok] = np.minimum(np.einsum('ij,ij->i', X[ok] - P[i[ok]], N[i[ok]]), MGAP)
        return g

    @staticmethod
    def _over(Y, m, B, X):
        """how far each point of a sheet must move outwards so that what lies under it (the points B) stays on its deep side"""
        N = normals(X, m.F) * m.out[:, None]; N = m.smooth(N, 40); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        m.UN = N
        need = np.full(len(Y), -1.0)
        tree = cKDTree(B); near = np.flatnonzero(np.isfinite(tree.query(Y, distance_upper_bound=0.045)[0]))
        for i, q in zip(near, tree.query_ball_point(Y[near], 0.045)):
            q = B[q] - Y[i]; h = q @ N[i]
            e = np.sqrt(np.maximum(np.einsum('ij,ij->i', q, q) - h * h, 0))
            w = 1 - np.clip((e - 0.004) / 0.014, 0, 1); w = w * w * (3 - 2 * w)
            g = ((h + SLIDE) * w).max()
            need[i] = g + (0.8 * min(m.thick[i], 0.008) if m.out[i] > 0 and g > 0 else 0)   # (the outer side: its thickness further off)
        return need

    def _push(self, X, m, x, T, live):
        fr = m.free; Y = X[fr]
        def lid():
            d, i = m.lid[0].query(Y, distance_upper_bound=0.03, workers=-1); ok = np.isfinite(d); q = i[ok]
            g = np.einsum('ij,ij->i', Y[ok] - m.lid[1][q], m.lid[2][q]); up = 0.001
            if self.girdle:   # (where the blade has gone off the chest wall the sheet leads up to it, it does not lie there below a step)
                f = m.fix; e, j = m.lid[0].query(X[f], distance_upper_bound=0.05, workers=-1); k = np.isfinite(e); z = np.zeros(len(X))
                z[f[k]] = np.maximum(np.einsum('ij,ij->i', X[f[k]] - m.lid[1][j[k]], m.lid[2][j[k]]), 0); up = 0.001 + cone(m, z)[fr][ok]
            h = g > up
            if self.girdle: h &= np.maximum(d[ok] ** 2 - g * g, 0) < 0.006 ** 2   # (over it, not beside it: with the blade drawn forward the edge was held back)
            Y[np.flatnonzero(ok)[h]] -= (g - up)[h][:, None] * m.lid[2][q[h]]
        # (in the girdle's own movements the shoulder blade goes so far that the rhomboids come to lie on other deep muscles than at rest:
        # held down afterwards, they sank into the iliocostalis and the splenius; so there the muscles under them have the last word)
        if m.lid and self.girdle: lid()
        # out of the muscles
        for tree, P, N, rest in [(self.ST, self.SP, self.SN, m.rs)] + [(live[k][0], live[k][1], live[k][2], m.rm[k]) for k in range(x) if not m.front or base(self.mus[k].pid) != m.front]:
            if tree is None or np.any(tree.mins > Y.max(0) + 0.002) or np.any(tree.maxes < Y.min(0) - 0.002): continue
            d, i = tree.query(Y, distance_upper_bound=0.012, workers=-1)
            ok = np.isfinite(d); q = i[ok]
            g = np.einsum('ij,ij->i', Y[ok] - P[q], N[q]); need = rest[fr][ok] - g
            hit = (need > 0) & (np.maximum(d[ok] ** 2 - g * g, 0) < 0.0045 ** 2)
            idx = np.flatnonzero(ok)[hit]
            Y[idx] += np.minimum(need[hit], 0.006)[:, None] * N[q[hit]]
        # not under the bed it lies on at rest
        if m.bed:
            d, i = m.bed[0].query(Y, distance_upper_bound=0.02, workers=-1); ok = np.isfinite(d); q = i[ok]
            g = np.einsum('ij,ij->i', Y[ok] - m.bed[1][q], m.bed[2][q]); need = m.rb[fr][ok] - g
            h = (need > 0) & (np.maximum(d[ok] ** 2 - g * g, 0) < 0.006 ** 2)
            Y[np.flatnonzero(ok)[h]] += need[h][:, None] * m.bed[2][q[h]]
        if m.lid and not self.girdle: lid()
        if m.round:
            v = m.rr[fr] - m.round.at(Y); h = (v > 0) & (v < 0.04); Y[h] += v[h, None] * outdir(Y[h])
        if m.cap:
            M = T.get(self.gr[m.cap[3]][0], I4); Z = trimesh.transform_points(Y, np.linalg.inv(M)); d, i = m.cap[0].query(Z, distance_upper_bound=0.012, workers=-1); ok = np.isfinite(d); q = i[ok]
            g = np.einsum('ij,ij->i', Z[ok] - m.cap[1][q], m.cap[2][q]); h = g > 0.0003
            Z[np.flatnonzero(ok)[h]] -= (g[h] - 0.0003)[:, None] * m.cap[2][q[h]]; Y = trimesh.transform_points(Z, M)
        # out of the bones (last: they win)
        d, n = self.ground.at(Y); v = m.rg[fr] - d; h = v > 0; Y[h] += v[h, None] * n[h]
        if m.under:
            B = np.vstack([q.X[c] if q else trimesh.transform_points(P, T.get(b, I4)) for q, b, c, P in m.beneath])
            v = self._over(X, m, B, X)[fr] - m.ru[fr] * (1 - m.ease); h = v > 0
            Y[h] += np.minimum(v[h], 0.012)[:, None] * m.UN[fr][h]
        for (k, f), rd in zip(m.fields, m.rd):
            if f is None or (m.under and base(m.pid) == 'latissimus_dorsi' and self.gr[k] == ['scapula_r']): continue
            M = T.get(self.gr[k][0], I4); Mi = np.linalg.inv(M)
            d, n = f.at(trimesh.transform_points(Y, Mi)); v = rd[fr] - d; h = v > 0
            Y[h] += v[h, None] * (n[h] @ M[:3, :3].T)
        # the two sides of the neck meet in the middle: a strap that is pushed together there does not go over to the other side
        if base(m.pid) in NECK: Y[:, 0] = np.minimum(Y[:, 0], np.maximum(m.V[fr, 0], -0.0003))
        X[fr] = Y
        return X

    def wrap(self, m, x, T, live, act):
        """a muscle round a joint: turned by shares, swelling as it shortens, then eased out of what it meets"""
        X = turned(m.V, m.even, [T.get(b, I4) for b in m.hold_ids])
        i, j, w = m.W.row, m.W.col, m.W.data
        e0 = m.V[i] - m.V[j]; l0 = np.maximum(np.linalg.norm(e0, axis=1), 1e-9); al2 = (np.einsum('ij,ij->i', e0, m.fib[i]) / l0) ** 2
        a = al2 ** 2 * w; den = np.bincount(i, a, len(X))
        lam = np.where(den > 1e-9, np.bincount(i, a * np.linalg.norm(X[i] - X[j], axis=1) / l0, len(X)) / np.maximum(den, 1e-9), 1.0)
        lam = np.clip(m.smooth(lam, 12), 0.5, 2.0)
        N = normals(X, m.F)
        g = m.smooth(((np.clip(lam ** -0.5, 0.75, 1.35) * (1 + act * m.belly) - 1) * 0.5 * np.minimum(m.thick, 0.03))[:, None] * N, 6)
        g[m.fix] = 0; X = X + g
        for k in range(8):   # (what it meets pushes it aside smoothly, not point by point)
            P = self._push(X.copy(), m, x, T, live); d = P - X
            if np.abs(d).max() < 1e-4: break
            d = 1.5 * m.smooth(d, 5); d[m.fix] = 0; X = X + d
        X = self._push(X, m, x, T, live); X[m.fix] = turned(m.V, m.even, [T.get(b, I4) for b in m.hold_ids])[m.fix]
        m.X = X
        return X

    def settle(self, m, x, T, live, act, iters):
        if base(m.pid) in WRAP: return self.wrap(m, x, T, live, act)
        if m.bed and base(m.pid) in ALONG:
            P, N = dense(turned(m.V, m.even, [T.get(b, I4) for b in m.hold_ids]), m.F); o = m.deepside; m.bed = (cKDTree(P[o]), P[o], -N[o])
        i, j, w = m.W.row, m.W.col, m.W.data
        e0 = m.V[i] - m.V[j]; fi = m.fib[i]
        al = np.einsum('ij,ij->i', e0, fi)[:, None] * fi; ac = e0 - al
        X = np.zeros_like(m.X)
        for k, b in enumerate(m.hold_ids):   # (the first guess: carried along with its bones since the last step)
            M = T.get(b, I4); X += m.share[:, k:k + 1] * trimesh.transform_points(m.X, M @ np.linalg.inv(m.at[b])); m.at[b] = M
        if base(m.pid) in STRAP: X = turned(m.V, m.even, [T.get(b, I4) for b in m.hold_ids])
        m.U[:] = 0
        for k, b in enumerate(m.hold_ids):
            s = np.flatnonzero(m.hold == k); X[s] = trimesh.transform_points(m.V[s], T.get(b, I4))
        l0 = np.maximum(np.linalg.norm(e0, axis=1), 1e-9); al2 = (np.einsum('ij,ij->i', e0, fi) / l0) ** 2
        ref = m.lam; P = X.copy(); ap = E = 0.0
        if base(m.pid) in FASCIA:   # (ac: what gets thicker; ap: along the sheet, across its fibres)
            E = turned(m.V, m.even, [T.get(b, I4) for b in m.hold_ids])
            ap = ac; ac = np.einsum('ij,ij->i', ac, m.N[i])[:, None] * m.N[i]; ap = ap - ac
        for it in range(iters):
            # how long the fibres are here now, evened out along the muscle; its thickness answers
            r = np.linalg.norm(X[i] - X[j], axis=1) / l0
            a = al2 ** 2 * w
            num = np.bincount(i, a * r, len(X)); den = np.bincount(i, a, len(X))
            lam = np.where(den > 1e-9, num / np.maximum(den, 1e-9), 1.0)
            lam = m.smooth(1 + m.along(lam - 1) / m.bshare * m.belly, 3)
            ref = 0.5 * ref + 0.5 * np.clip(lam, 0.45, 2.2)
            th = np.clip(ref ** -0.5, 0.72, 1.5) * (1 + act * m.belly)
            ei = al * ref[i][:, None] + ac * th[i][:, None] + ap; ej = al * ref[j][:, None] + ac * th[j][:, None] + ap
            D = X[i] - X[j]
            Cm = np.zeros((len(X), 9)); np.add.at(Cm, i, (w[:, None, None] * D[:, :, None] * ei[:, None, :]).reshape(-1, 9))
            R = rotations(Cm.reshape(-1, 3, 3))
            v = 0.5 * w[:, None] * (np.einsum('ijk,ik->ij', R[i], ei) + np.einsum('ijk,ik->ij', R[j], ej))
            rhs = np.zeros_like(X); np.add.at(rhs, i, v)
            rhs += m.mu * (P - m.U) + m.tau[:, None] * E
            Y = X.copy(); Y[m.free] = m.solve(np.ascontiguousarray(rhs[m.free] - m.Afc @ X[m.fix]))
            P = self._push(Y + m.U, m, x, T, live)
            m.U += Y - P; m.U[m.fix] = 0
            X = Y
        X = P
        m.X, m.lam = X, ref
        return X

    def run(self, us, act=None, sub=3, iters=6):
        """the muscles' shapes at each u of us (from rest outwards)"""
        out = {m.pid: [] for m in self.mus}
        prev = -1.0
        for u in us:
            for s in range(1, sub + 1):
                uu = prev + (u - prev) * s / sub
                T = self.pose(uu); live = []
                for m in self.mus: m.ease = min(1.0, (uu + 1) * 4) if uu < 0 else 1.0
                for x, m in enumerate(self.mus):
                    a = act(m.pid, uu) if act else 0.0
                    X = self.settle(m, x, T, live, a, iters if s < sub else iters + 4)
                    live.append(self._skin(m, X))
            prev = u
            for m in self.mus: out[m.pid].append(m.X.copy())
        return out


# the sheets on the outside, and the deeper muscles each covers all through a Play
COVERS = {'latissimus_dorsi': [], 'pectoralis_major': ['pectoralis_minor', 'subclavius'], 'trapezius': ['rhomboid_major', 'rhomboid_minor', 'levator_scapulae', 'latissimus_dorsi'],
          'platysma': ['sternohyoid', 'omohyoid', 'sternocleidomastoid']}
LIFT = 0.012       # they are lifted back over them by this much at most


def beneath(m, V, F):
    """the points (and triangles) of a deeper muscle that a sheet covers at rest"""
    P = np.vstack([V, V[F].mean(1)]); d = outdir(P)
    if np.any(V.min(0) > m.V.max(0)) or np.any(V.max(0) < m.V.min(0)): return np.zeros(len(P), bool)
    return trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.Trimesh(m.V, m.F, process=False)).intersects_any(P + 1e-4 * d, d)


def spread(q):
    """points spread over a deeper muscle's surface, 2 mm apart: (triangles, places in them)"""
    t = trimesh.Trimesh(q.V, q.F, process=False); P, f = trimesh.sample.sample_surface(t, int(t.area / 4e-6), seed=3)
    return f, trimesh.triangles.points_to_barycentric(t.triangles[f], P)


def shared(m, o, end=0.0):
    """a lift o shared out over the sheet around each point that needs one, so that none stands out of it alone; beside the
    muscle's attachments, which stay (or are lifted by as much as `end`), no more than the slope up from them"""
    o = cone(m, o)
    if not hasattr(m, 'away'):
        a, b, l = m.edge; n = len(m.V); m.away = sp.csgraph.dijkstra(sp.coo_matrix((l, (a, b)), shape=(n, n)).tocsr(), indices=m.fix, min_only=True) if len(m.fix) else np.full(n, 1.0)
    return np.minimum(o, SLOPE * m.away + end)


def unfold(m, X, E0=None, E=None, share=False):
    """what a sheet covers stays covered: where a sheet drawn together folds through itself (its deep side in front of its
    outer side), or a deeper muscle (its points E, at rest E0) comes through, the outer side is lifted back over it"""
    if m.top is None: return X
    r = np.maximum(m.buried(m.V, E0), 0); X = X.copy(); out = (m.top > 0) & (m.hold < 0); up = np.zeros(len(X))
    for _ in range(20):
        v = m.buried(X, E) - r
        if v[out].max() < 3e-4: break
        o = np.clip(v, 0, 0.01); o[~out] = 0
        o = np.where(out, np.maximum(shared(m, up + o) - up, 0) if share else np.maximum(o, m.smooth(o, 4)), 0)
        o = np.minimum(o, LIFT - up); up += o; X += o[:, None] * m.ON
    return X


def pierced(m, X, E):
    """how far the points E of a muscle under a sheet stand out over the sheet's outer side: for each corner of the triangles that
    they come through (these are up to 4 cm long: looked for between the sheet's points too)"""
    f = m.F[(m.top[m.F] > 0).all(1)]; need = np.zeros(len(X)); lo, hi = X.min(0) - 0.01, X.max(0) + 0.01; E = E[np.all((E > lo) & (E < hi), 1)]
    if not len(E): return need
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.Trimesh(X, f, process=False))
    for i in range(0, len(E), 1000):   # (all at once they took too much memory)
        Q = E[i:i + 1000]; at, e, t = ray.intersects_location(Q, -outdir(Q), multiple_hits=True)
        if not len(e): continue
        h = np.linalg.norm(at - Q[e], axis=1); k = h < 0.015
        for c in range(3): np.maximum.at(need, f[t[k], c], h[k])
    return need


def raise_over(m, X, E, n0, most=LIFT, end=0.0, flat=False):
    """the sheet lifted over the muscles E that come through it (n0: what does so at rest), by `most` at most, and the outer side of
    its attachments by `end`; its deep side comes along where it would get more than 4 mm thicker. It goes along its own outward
    direction, or straight away from the trunk (flat: a strap that lies on the trunk; along its own direction its rounded edge got notches)"""
    X = X.copy(); free = (m.top > 0) & ((m.hold < 0) | (end > 0)); up = np.zeros(len(X)); N = None
    for _ in range(12):
        v = pierced(m, X, E) - n0; v[~free] = 0
        if v.max() < 3e-4: break
        o = np.where(v > 0, v + 0.0012, 0); o = np.where(free, np.maximum(shared(m, up + o, end) - up, 0), 0); o = np.minimum(o, most - up); up += o
        N = outdir(X) if flat else m.smooth(normals(X, m.F) * m.top[:, None], 40); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); X += o[:, None] * N
    if N is not None:
        # (a strap is lifted as a whole: where the shoulder blade has gone so far that it stands off the ribs, its deep side alone stayed
        # behind, or its outer side went through it)
        d = (m.top < 0) & (m.hold < 0); X[d] += np.minimum(up[m.other] if flat else np.maximum(np.maximum(cone(m, up), up[m.other]) - 0.004, 0), SLOPE * m.away)[d, None] * N[d]
    return X


def calm(m, X, lim=0.003, far=0.004):
    """a single point that goes elsewhere than all the points around it (pushed out of a bone on its far side, say) goes with
    them; a point stood out of the sheet there. A place where the way changes from one side to the other stays as it is, and
    the points next to an attachment, which go with the bone, may go further off (far)"""
    cone(m, np.zeros(len(X))); a, b, l = m.edge; d = X - m.V; n = len(X); loose = m.hold < 0; by = np.zeros(n, bool); by[a[m.hold[b] >= 0]] = True
    # (points less than a millimetre or two apart go together: 9 mm between two such points made the frames' blend a spike)
    w = np.exp(-(l / 0.0015) ** 2); own = 1 + np.bincount(a, w, n)
    for _ in range(8): d = np.where(loose[:, None], (d + np.stack([np.bincount(a, w * d[b, j], n) for j in range(3)], 1)) / own[:, None], d)
    for _ in range(12):
        k = np.bincount(a, minlength=n) + 1e-9; at = lambda q: np.stack([np.bincount(a, q[b, j], n) for j in range(3)], 1) / k[:, None]
        mean = at(d); off = np.linalg.norm(d - mean, axis=1); wide = np.sqrt(np.bincount(a, ((d[b] - mean[a]) ** 2).sum(1), n) / k)
        bad = loose & (off > np.where(by, far, lim)) & (off > 1.2 * wide)
        # (of two neighbours only the one that is further off: the other may be well)
        top = np.zeros(n); np.maximum.at(top, a, np.where(bad[b], off[b], 0)); bad &= off >= top
        if not bad.any(): break
        d[bad] = mean[bad] + np.where(by[bad], far / off[bad], 0)[:, None] * (d[bad] - mean[bad])
    return m.V + d


def even(m, X, far=0.008, rounds=12):
    """the way a strap's points go, evened out over its surface between the bones that hold it: the solved shape had steps of a centimetre
    beside the shoulder blade, from which the frames made single points that stood out. The points a bone holds count for more, so that
    the ones beside them do not slide off it"""
    a, b, l = m.edge; n = len(X); w = np.exp(-(l / far) ** 2) * np.where(m.hold[b] >= 0, 8.0, 1.0); own = 1 + np.bincount(a, w, n); d = X - m.V; loose = (m.hold < 0)[:, None]
    for _ in range(rounds): d = np.where(loose, (d + np.stack([np.bincount(a, w * d[b, j], n) for j in range(3)], 1)) / own[:, None], d)
    return m.V + d


def turns(m, X, V=None, rounds=3):
    """how the surface has turned at each point (its own side of the muscle alone), from the way to the points around it"""
    cone(m, np.zeros(len(X))); a, b, l = m.edge; n = len(X); V = m.V if V is None else V
    if not hasattr(m, 'same'): s = np.einsum('ij,ij->i', m.N[a], m.N[b]) > 0; m.same = (a[s], b[s], np.maximum(np.einsum('ij,ij->i', m.N[a[s]], m.N[b[s]]), 0.05))
    a, b, c = m.same; C = np.zeros((n, 3, 3)); np.add.at(C, a, c[:, None, None] * np.einsum('ni,nj->nij', X[b] - X[a], V[b] - V[a]))
    for _ in range(rounds): Q = C.copy(); np.add.at(Q, a, c[:, None, None] * C[b]); C = Q / np.maximum(np.linalg.norm(Q, axis=(1, 2), keepdims=True), 1e-12)
    return rotations(C)


def laid(m, X):
    """a strap is laid by the sheet half way between its two sides, and as thick as at rest: each side evened out for itself, the two
    came through each other where the strap turns over (the serratus anterior with the arm overhead, a hand's breadth of it)"""
    V = (m.V + m.V[m.other]) / 2; Y = (X + X[m.other]) / 2; R = turns(m, Y, V)
    return np.where((m.hold < 0)[:, None], Y + np.einsum('nij,nj->ni', R, m.V - V), X)


def lined(m, X, part=0.4, near=0.004, far=0.014):
    """a muscle's deep side lies behind its outer one: where it comes out in front of it (a sheet's border pressed together, a strap
    turned further on one side than on the other) one looks at the muscle's inside, a dark patch with torn edges. There, and fading out
    around it, the deep side is laid anew behind the outer one, as it lies at rest: each of its points goes with the outer points
    over it and turns with them"""
    cone(m, np.zeros(len(X))); a, b, l = m.edge; n = len(X); out, deep = np.flatnonzero(m.face > 0), np.flatnonzero((m.face < 0) & (m.other != np.arange(n)))
    if not len(deep): return X
    if not hasattr(m, 'over'):
        # (the outer points over it: of the same piece of the muscle and on its far side; where two slips lie on each other the next
        # outer point is often the other slip's)
        k = min(24, len(out)); d, j = cKDTree(m.V[out]).query(m.V[deep], k=k); j = out[j]; e = m.V[deep][:, None] - m.V[j]; S = m.slips()
        q = np.einsum('ijk,ik->ij', e, m.N[deep]) / np.maximum(d, 1e-9); w = (S[j] == S[deep][:, None]) * np.maximum(q - 0.3, 0) * np.maximum(-np.einsum('ijk,ik->ij', m.N[j], m.N[deep]), 0)
        first = np.where(w > 0, d, np.inf).min(1); w = w * np.exp(-(d ** 2 - np.where(np.isfinite(first), first, 0)[:, None] ** 2) / 0.006 ** 2); t = w.sum(1)
        m.over = (j, w / np.maximum(t, 1e-12)[:, None], e, (t > 1e-3) & (first < 0.012))
    j, w, e, good = m.over; R = turns(m, X); turned_ = np.einsum('nkij,nkj->nki', R[j], e); Y = np.einsum('nk,nki->ni', w, X[j] + turned_); way = Y - np.einsum('nk,nki->ni', w, X[j])
    t = np.einsum('ij,ij->i', X[deep] - Y + way, way) / np.maximum(np.einsum('ij,ij->i', way, way), 1e-9)   # (1 as thick as at rest, less than 0 in front of the outer side)
    bad = deep[(t < part) & good]
    if not len(bad): return X
    q = cKDTree(m.V[bad]).query(m.V[deep])[0]; k = 1 - np.clip((q - near) / (far - near), 0, 1); k = k * k * (3 - 2 * k) * (m.hold[deep] < 0)
    go = (k * good)[:, None] * (Y - X[deep]); X = X.copy(); X[deep] += go * np.minimum(1, 0.012 / np.maximum(np.linalg.norm(go, axis=1), 1e-9))[:, None]; return X


def shown(m, X, P=None, grid=0.0015):
    """how much of each triangle's inner side one sees, cm2 (the mean of sixteen sides; with P only round these points)"""
    t = trimesh.Trimesh(X, m.F, process=False); far = 3 * np.linalg.norm(X - X.mean(0), axis=1).max(); P = X if P is None else P; c = P.mean(0); O, W = [], []
    for a in np.arange(8) * np.pi / 4:
        for e in (-0.44, 0.26):
            d = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]); u = np.cross([0, 1, 0], d); u /= np.linalg.norm(u); v = np.cross(d, u); x, y = (P - c) @ u, (P - c) @ v
            g, h = np.meshgrid(np.arange(x.min(), x.max() + grid, grid), np.arange(y.min(), y.max() + grid, grid)); O.append(c + g.ravel()[:, None] * u + h.ravel()[:, None] * v + d * far); W.append(np.repeat(-d[None], g.size, 0))
    W = np.vstack(W); k, r = t.ray.intersects_id(np.vstack(O), W, multiple_hits=False); s = np.zeros(len(m.F)); np.add.at(s, k[np.einsum('ij,ij->i', t.face_normals[k], W[r]) > 0.05], grid ** 2 * 1e4 / 16)
    return s


def opened(m, X, wide=(0.003, 0.006, 0.009, 0.013, 0.018), most=0.015):
    """a small fold that is left and shows its inner side is opened: from one edge of a patch round it to the other its points lie at
    even steps, the patch as wide as leaves least of the inner side to be seen; where no patch makes it better the fold stays (beside
    the pectoralis major's lowest slip, which presses on the sheet's thick border as the arm comes across: a dark line along the slip)"""
    cone(m, np.zeros(len(X))); a, b, l = m.edge; n = len(X); w = 1 / np.maximum(l, 0.001)
    if not hasattr(m, 'rest'): m.rest = shown(m, m.V) > 0; m.net = sp.coo_matrix((l, (a, b)), shape=(n, n)).tocsr()
    for _ in range(3):
        s = shown(m, X); f = np.flatnonzero((s > 0.001) & ~m.rest); did = False
        if not len(f): break
        q = m.F[f]; e = np.vstack([q[:, :2], q[:, 1:]]); c = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), False)[1][q[:, 0]]
        for x in sorted(set(c), key=lambda x: -s[f[c == x]].sum())[:8]:
            if s[f[c == x]].sum() < 0.002: break
            d = sp.csgraph.dijkstra(m.net, indices=np.unique(q[c == x]), min_only=True, limit=wide[-1] + 0.008); near = np.flatnonzero(np.isfinite(d)); was = least = shown(m, X, X[near]).sum(); best = None
            for o in wide:
                go = (d <= o) & (m.hold < 0); p = np.flatnonzero(go); k = go[a]; i, j, h = a[k], b[k], w[k]; free = go[j]; ring = np.unique(j[~free]); inv = np.full(n, -1); inv[p] = np.arange(len(p))
                if not len(p) or len(ring) < 4: continue
                V0, X0 = m.V[ring].mean(0), X[ring].mean(0); Z = (m.V - V0) @ rotations(((X[ring] - X0).T @ (m.V[ring] - V0))[None])[0].T + X0   # (the patch as its edge has turned)
                L = sp.coo_matrix((np.r_[h, -h[free]], (np.r_[inv[i], inv[i[free]]], np.r_[inv[i], inv[j[free]]])), shape=(len(p),) * 2).tocsc() + 1e-9 * sp.eye(len(p)).tocsc()
                g = np.zeros((len(p), 3)); np.add.at(g, inv[i[~free]], h[~free, None] * (X - Z)[j[~free]]); Y = X.copy(); Y[p] = Z[p] + spl.splu(L).solve(g)
                if np.linalg.norm(Y[p] - X[p], axis=1).max() > most: continue
                y = shown(m, Y, Y[near]).sum()
                if y < least: least, best = y, Y
            if best is not None and least < 0.9 * was - 0.001: X = best; did = True
        if not did: break
    return X


def framed(m, new, over, rounds):
    """the frames for a muscle's finished shapes. Frames smooth a shape a little: what that brings through again (a deeper muscle, a
    fold) is put right on the played shape and asked for once more"""
    want = new; P, f, _ = fit(m, want)
    for _ in range(rounds): want = [X + over(Y, k) - Y for k, (X, Y) in enumerate(zip(want, played(m.V, P, f)))]; P, f, _ = fit(m, want)
    return P, f


def finish(mus, r, log=print, still=(), share=False):
    """the finishing touch on the solved shapes r {muscle: [shape for each step]}, deep muscles first, and every muscle's
    frames {muscle: (places, frames, how far off each point is)}"""
    mid = lambda V, F: np.vstack([V, V[F].mean(1)]); out = {}; r = {m.pid: [calm(m, X) for X in r[m.pid]] for m in mus}
    for x, m in enumerate(mus):
        glide = [trimesh.sample.sample_surface(q, int(q.area / 4e-6), seed=3)[0] for pid, V, F in still if base(pid) in GLIDE.get(base(m.pid), []) and pid[-2:] == m.pid[-2:] for q in [trimesh.Trimesh(V, F, process=False)]]
        if glide:
            r[m.pid] = [laid(m, even(m, X)) for X in r[m.pid]]; E = np.vstack(glide); E = E + 0.001 * outdir(E); n0 = pierced(m, m.V, E); over = lambda X: opened(m, lined(m, raise_over(m, X, E, n0, 0.016, 0.003, True))); new = [over(X) for X in r[m.pid]]
            log('  %-20s glides over the still muscles under it; lifted at most %s mm' % (base(m.pid), ' '.join('%.0f' % (1000 * np.linalg.norm(a - b, axis=1).max()) for a, b in zip(new, r[m.pid]))))
            r[m.pid] = new
            P, f = framed(m, new, lambda X, k: over(X), 2)
            out[m.pid] = (P, f, np.linalg.norm(played(m.V, P, f) - np.array(new), axis=2)); continue
        if m.top is None or base(m.pid) not in COVERS:
            new = [opened(m, lined(m, X)) for X in r[m.pid]]; P, f = framed(m, new, lambda X, k: opened(m, lined(m, X)), 2)
            out[m.pid] = (P, f, np.linalg.norm(played(m.V, P, f) - np.array(new), axis=2)); r[m.pid] = new; continue
        cov = [(q, c) for q in mus[:x] if base(q.pid) in COVERS.get(base(m.pid), []) for c in [beneath(m, q.V, q.F)] if c.any()]
        E0 = np.vstack([mid(q.V, q.F)[c] for q, c in cov]) if cov else None
        # (between a deeper muscle's own points, too, where its triangles are long, and a millimetre off it, all of it, not only what the
        # sheet covers at rest: the latissimus showed through the trapezius in one spot, the omohyoid through the platysma)
        sown = [(q, *spread(q)) for q, _ in cov]; at = lambda X: np.vstack([Y + 0.001 * outdir(Y) for q, t, w in sown for Y in [np.einsum('ij,ijk->ik', w, X(q)[q.F[t]])]]); n0 = pierced(m, m.V, at(lambda q: q.V)) if cov else None
        def over(X, k):
            X = unfold(m, X, E0, np.vstack([mid(r[q.pid][k], q.F)[c] for q, c in cov]) if cov else None, share)
            return opened(m, lined(m, raise_over(m, X, at(lambda q: r[q.pid][k]), n0) if cov else X))
        new = [over(X, k) for k, X in enumerate(r[m.pid])]
        log('  %-20s covers %s; lifted at most %s mm' % (base(m.pid), ' '.join(base(q.pid) for q, _ in cov) or 'nothing', ' '.join('%.0f' % (1000 * np.linalg.norm(a - b, axis=1).max()) for a, b in zip(new, r[m.pid]))))
        r[m.pid] = new
        P, f = framed(m, new, over, 2); out[m.pid] = (P, f, np.linalg.norm(played(m.V, P, f) - np.array(new), axis=2))
    return out


_nm = {}


def _names(L):
    if L not in _nm:
        muscle_mesh_scene = os.path.join(ROOT, 'models', L, 'muscles_full.glb')
        if L not in _muscle_scene: _muscle_scene[L] = trimesh.load(muscle_mesh_scene, process=False)
        _nm[L] = set(_muscle_scene[L].graph.nodes_geometry)
    return _nm[L]


# ------------------------------------------------------------------ the small frames the page plays back
NODE = 0.014        # about how far apart a muscle's frames lie
NEAR = 4            # each point blends its nearest ones
HELD = 6.0          # how much more a point held to a bone counts
Q_POS, Q_MAT = 10000.0, 8192.0      # units of the written numbers: 0.1 mm, 1/8192


def pick_nodes(V, step):
    """points of the muscle spread evenly (farthest point sampling), step (one for each point) apart"""
    d = np.linalg.norm(V - V.mean(0), axis=1); out = [int(d.argmax())]
    d = np.linalg.norm(V - V[out[0]], axis=1)
    while (d / step).max() > 1 or len(out) < NEAR + 1:
        i = int((d / step).argmax()); out.append(i); d = np.minimum(d, np.linalg.norm(V - V[i], axis=1))
        if len(out) >= len(V): break
    return np.array(out)


def blend(V, P):
    """each point's nearest frames and their shares (as js/muscle_drape.js works them out)"""
    d, i = cKDTree(P).query(V, k=NEAR + 1)
    w = np.maximum(1 - d[:, :NEAR] / np.maximum(d[:, NEAR:], 1e-9), 0) ** 2 + 1e-9
    return i[:, :NEAR], w / w.sum(1, keepdims=True)


def played(V, P, f):
    """the shapes the page draws from the written frames (js/muscle_drape.js)"""
    P = P / Q_POS; n = len(P); I, W = blend(V, P); e = V[:, None] - P[I]
    return [np.einsum('vn,vnij,vnj->vi', W, (x[:, :9].reshape(n, 3, 3) / Q_MAT)[I], e) + np.einsum('vn,vni->vi', W, (x[:, 9:] / Q_POS)[I]) for x in f]


def fit(m, shapes, step=NODE, rounds=4, more=32):
    """frames (a 3x3 matrix and a point each) whose blend gives the solved shapes; more of them where they miss it most"""
    # (where a muscle goes with one bone alone, a few frames do)
    V = m.V; stiff = m.smooth(np.where(m.share.max(1) > 0.9995, 1.0, 0.0), 30)
    if not hasattr(m, 'piece'):   # (how far off the muscle's next piece is: its heads and slips are pieces of their own)
        c = m.slips(); m.piece = np.full(len(V), 1.0)
        for x in range(c.max() + 1 if c.max() else 0): m.piece[c == x] = cKDTree(V[c != x]).query(V[c == x])[0]
    two = m.piece < 0.006
    at = list(pick_nodes(V, step * np.where(stiff > 0.98, 3.0, 1.0)))
    for r in range(rounds + 1):
        P, f, e = _fit(m, shapes, V[at])
        if r == rounds: break
        # (where the muscle is thin, or one slip of it lies on another, a small miss counts for more: there its two sides change places, as
        # along the front edge of the latissimus dorsi)
        w = e.max(0) * np.where(m.hold >= 0, 2.0, 1.0) * np.where(m.thick > 0, np.clip(0.006 / np.maximum(m.thick, 1e-4), 1, 3), 1) * np.where(two, 3.0, 1.0); d = cKDTree(V[at]).query(V)[0]; n = len(at)
        for i in np.argsort(-w):
            if w[i] < 0.004 or len(at) - n >= (2 * more if two.any() else more): break
            if d[i] > (0.0025 if two[i] else 0.004): at.append(i); d = np.minimum(d, np.linalg.norm(V - V[i], axis=1))
        if len(at) == n: break
    return P, f, e


def _fit(m, shapes, P):
    V = m.V; k = len(P); I, W = blend(V, P)
    r = np.repeat(np.arange(len(V)), NEAR); c = I.ravel(); w = W.ravel(); e = V[r] - P[c]
    s = np.where(m.hold[r] >= 0, HELD, 1.0)
    M = sp.coo_matrix((np.concatenate([w * s * e[:, 0], w * s * e[:, 1], w * s * e[:, 2], w * s]), (np.tile(r, 4), np.concatenate([4 * c, 4 * c + 1, 4 * c + 2, 4 * c + 3]))), shape=(len(V), 4 * k)).tocsr()
    sv = np.where(m.hold >= 0, HELD, 1.0)
    # neighbouring frames agree with each other
    d, j = cKDTree(P).query(P, k=min(7, k)); a = np.repeat(np.arange(k), j.shape[1] - 1); b = j[:, 1:].ravel(); g = P[b] - P[a]; q = len(a); t = np.arange(q)
    al = 0.15
    R1 = sp.coo_matrix((al * np.concatenate([g[:, 0], g[:, 1], g[:, 2], np.ones(q), -np.ones(q)]), (np.tile(t, 5), np.concatenate([4 * a, 4 * a + 1, 4 * a + 2, 4 * a + 3, 4 * b + 3]))), shape=(q, 4 * k)).tocsr()
    be = 0.0015
    R2 = sp.vstack([sp.coo_matrix((be * np.r_[np.ones(q), -np.ones(q)], (np.r_[t, t], np.r_[4 * a + x, 4 * b + x])), shape=(q, 4 * k)) for x in range(3)]).tocsr()
    H = (M.T @ M + R1.T @ R1 + R2.T @ R2 + 1e-10 * sp.eye(4 * k)).tocsc(); F = spl.splu(H)
    out, err = [], []
    for X in shapes:
        z = F.solve(np.asarray(M.T @ (X * sv[:, None])))
        z = z.reshape(k, 4, 3)     # [frame, (x, y, z, 1), coordinate]
        A = np.clip(np.round(z[:, :3].transpose(0, 2, 1) * Q_MAT), -32767, 32767); p = np.round(z[:, 3] * Q_POS)
        out.append(np.concatenate([A.reshape(k, 9), p], 1).astype(np.int16))
        Y = np.einsum('vn,vnij,vnj->vi', W, (A / Q_MAT)[I], V[:, None] - np.round(P * Q_POS)[I] / Q_POS) + np.einsum('vn,vni->vi', W, p[I] / Q_POS)
        err.append(np.linalg.norm(Y - X, axis=1))
    return np.round(P * Q_POS).astype(np.int16), np.array(out), np.array(err)


# ------------------------------------------------------------------ the file
STEP = 22.0         # degrees of the largest turn between two written steps


def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def solve(layer, pid, act=0.12, log=print, again=False):
    """solve one muscle's Play and write content/drape/<muscle>.json (again: only the finishing touch, on the shapes solved last)"""
    t0 = time.time()
    S = Scene(layer, pid, log); S.setup()
    def widest(a, b):   # the largest turn of any bone between two places of the Play
        A, B = S.pose(a), S.pose(b); w = 0
        for k in set(A) | set(B):
            R = (B.get(k, I4) @ np.linalg.inv(A.get(k, I4)))[:3, :3]; w = max(w, np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
        return w
    back = not S.pose(1.0) or all(np.allclose(M, I4, atol=1e-6) for M in S.pose(1.0).values())
    lead = sum(widest(-1 + k / 8, -1 + (k + 1) / 8) for k in range(8)); play = 0 if back else sum(widest(k / 8, (k + 1) / 8) for k in range(8))
    A = max(1, int(np.ceil(lead / STEP))) if lead > 1 else 0; B = 0 if back else max(1, int(np.ceil(play / STEP)))
    us = [-1 + (k + 1) / A for k in range(A)] + [(k + 1) / B for k in range(B)]
    log(f'  from rest to the start {lead:.0f} deg in {A} steps, the Play {play:.0f} deg in {B}{", back the same way" if back else ""}')
    acting = {base(p) for p in S.acting}
    kept = os.path.join(CACHE, 'solved_%s.npz' % base(pid))
    if again: r = {p: list(x) for p, x in np.load(kept).items()}
    else:
        r = S.run(us, act=lambda p, u: act * (max(u, 0) if not back else 0) if base(p) in acting else 0.0, sub=SUB)
        os.makedirs(CACHE, exist_ok=True); np.savez(kept, **{p: np.array(x) for p, x in r.items()})
    parts = {}; frames = finish(S.mus, r, log, S.still, S.girdle)
    for m in S.mus:
        # (the deltoid's own Play lifts the arm no higher than the shoulder: that far the muscles round the joint keep their shape when the
        # page bends them itself, and there the shortening deltoid stands out, which these shapes held flat; the sheets of the trunk need them)
        if base(pid) in WRAP and base(m.pid) in WRAP: continue
        P, f, e = frames[m.pid]
        log('  %-20s %3d frames, off by %.2f mm on average, at most %.1f mm' % (base(m.pid), len(P), 1000 * e.mean(), 1000 * e.max()))
        parts[m.pid] = {'n': len(P), 'p': b64(P), 'f': b64(f)}
    out = {'play': pid, 'steps': [A, B], 'back': bool(back), 'parts': parts}
    d = os.path.join(ROOT, 'content', 'drape'); os.makedirs(d, exist_ok=True)
    fn = os.path.join(d, base(pid) + '.json'); json.dump(out, open(fn, 'w'), separators=(',', ':'))
    log(f'  wrote {os.path.relpath(fn, ROOT)}: {os.path.getsize(fn) // 1024} KB, {time.time() - t0:.0f}s')
    return S, us, r


if __name__ == '__main__':
    for a in [x for x in sys.argv[1:] if x != '--finish']:
        layer = next(L for L in LAYERS if a in json.load(open(os.path.join(ROOT, 'content', L, 'motions.json'))).get('muscles', {})) if a.startswith('muscle.') else None
        solve(layer, a, again='--finish' in sys.argv)
