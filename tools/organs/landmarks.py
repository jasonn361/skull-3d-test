"""Step 13: the landmarks of the organ layer ("Mốc" tab), painted on the finished models; nothing card-only.

landmark_data.py says which landmarks there are, under which names, and the rule that finds each one; the rules are
here. Every place is found on the built part itself, from what lies round it (the wall it faces, the neighbour that
presses on it, the valve that opens there, the source's own segment patches and bronchus names), never drawn by hand:

  the heart   the outside of the chambers = where most rays leave the heart. Its surfaces: which way the wall faces, on the
              right atrium parted from the base by the sulcus terminalis (a plane through the right side of both venae
              cavae). Grooves = the outside next to the neighbour chamber. Auricles = everything on the far side of the
              auricle's root. Openings = the rims at the vessels' ends, at the valves, at the atria.
  valves      each point goes to the nearest leaflet of the Z-Anatomy valve (moved with the heart, room.py), on the
              atrioventricular valves also to the front leaflet built here (leaflets.py); cords = what lies beyond the sheets
  airway      rings (trachea, main bronchi) and the bands between them = the relief of the front and side walls; the bronchi by the names
              Z-Anatomy gives the tree's surface (airway.py)
  lungs       a surface = the wall of its room it lies on (cavity.py: chest wall, mediastinum, diaphragm) or the other
              lobe; borders where two surfaces meet; the hilum and the segments = the source's patches; the hollows =
              where the neighbour's own surface comes nearest
  pleura      the same walls; the recesses = the sac beyond the lung

A field is worked out on the detailed model (metres, below 0 inside) and carried to the lighter levels, where it is
widened until it covers as much as on the detailed one. Storage and cards as tools/soft_landmarks/build.py.

Run: /tmp/bvenv/bin/python tools/organs/landmarks.py thorax|neck [--only text] [--dump out.npz]
     (WORK=/tmp/organs_build; --only: just the rules whose id holds the text, nothing written; --dump: the fields)
Idempotent: the records and cards it made (source_label / source = TAG) are replaced on every run."""
import sys, os, json, time
import numpy as np
from scipy import sparse
from scipy.sparse import csgraph
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
import build as SL  # noqa: E402  (tools/soft_landmarks/build.py: meshes, store, writers)
import sdf  # noqa: E402
import borders  # noqa: E402
import airway  # noqa: E402
from meshops import tube_mesh  # noqa: E402
from mouths import END, MOUTHS  # noqa: E402
from landmark_data import ROWS, RA, LA, RV, LV, TV, MV, PV, AV, RS, RM, RI, LS, LI  # noqa: E402
from pieces import PIECES, members_at  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, safe, AORTIC, PULMONARY  # noqa: E402

TAG = 'made by tools/organs/landmarks.py'
MM = 0.001
MEMBER = {p[0]: p[1] for p in PIECES}      # the member region (body system) a part is written into
VEINS = {RA: ('Superior vena cava', 'Inferior vena cava (thoracic part)'),
         LA: ('Right superior pulmonary vein', 'Right inferior pulmonary vein', 'Left superior pulmonary vein', 'Left inferior pulmonary vein')}
WORK = airway.WORK = os.environ.get('ORGANS_WORK') or WORK_DEFAULT
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


# ------------------------------------------------------------------------------------------------ one part's surface
class Part:
    """A part at its detailed level; its fields live on the welded points (v, n), `corner` leads back to the model's"""

    def __init__(self, pid, shape=None, rid=None):
        self.packed = shape is None; self.rid, self.id = rid or MEMBER[pid], pid          # (rid: another region that shows the part, a cut view: tools/organ_cuts/marks.py)
        m = SL.meshes(self.rid, 'full')[pid] if shape is None else dict(zip('vf', shape))
        _, first, self.corner = np.unique(m['v'].round(6), axis=0, return_index=True, return_inverse=True)
        self.corner = self.corner.reshape(-1)
        self.v = m['v'][first]
        f = self.corner[m['f']]
        self.f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        a, b, c = (self.v[self.f[:, k]] for k in range(3))
        fn = np.cross(b - a, c - a)
        n = np.zeros_like(self.v)
        for k in range(3):
            np.add.at(n, self.f[:, k], fn)
        self.n = unit(n)
        self.area = np.zeros(len(self.v))
        for k in range(3):
            np.add.at(self.area, self.f[:, k], np.linalg.norm(fn, axis=1) / 6)
        self._lu, self._graph, self._tree = {}, None, None

    def welded(self, x):
        """values of the model's own points on the welded ones"""
        out = np.zeros(len(self.v)); out[self.corner] = x; return out

    @property
    def edges(self):
        e = np.sort(np.concatenate([self.f[:, [0, 1]], self.f[:, [1, 2]], self.f[:, [2, 0]]]), 1)
        return np.unique(e, axis=0)

    @property
    def tree(self):
        if self._tree is None:
            self._tree = cKDTree(self.v)
        return self._tree

    def even(self, x, length):
        """x evened out along the surface over about `length` (one implicit heat step)"""
        if length not in self._lu:
            cot = np.zeros((3, len(self.f)))
            for k in range(3):
                i, j, o = self.f[:, (k + 1) % 3], self.f[:, (k + 2) % 3], self.f[:, k]
                p, q = self.v[i] - self.v[o], self.v[j] - self.v[o]
                cot[k] = np.clip((p * q).sum(1) / np.maximum(np.linalg.norm(np.cross(p, q), axis=1), 1e-14), 0.02, 20)
            i = np.concatenate([self.f[:, (k + 1) % 3] for k in range(3)]); j = np.concatenate([self.f[:, (k + 2) % 3] for k in range(3)])
            w = cot.reshape(-1) / 2; n = len(self.v)
            W = sparse.coo_matrix((np.concatenate([w, w]), (np.concatenate([i, j]), np.concatenate([j, i]))), shape=(n, n)).tocsr()
            L = sparse.diags(np.asarray(W.sum(1)).ravel()) - W
            self._lu[length] = splu((sparse.diags(self.area + 1e-12) + length ** 2 / 2 * L).tocsc())
        x = np.asarray(x, dtype=np.float64)
        a = self.area + 1e-12
        return self._lu[length].solve(a[:, None] * x if x.ndim == 2 else a * x)

    @property
    def graph(self):
        if self._graph is None:
            e = self.edges; n = len(self.v)
            # ... and across each pair of triangles, so that a way over the surface is not held to its edges
            fe = np.sort(np.concatenate([self.f[:, [1, 2]], self.f[:, [2, 0]], self.f[:, [0, 1]]]), 1)
            tip = np.concatenate([self.f[:, 0], self.f[:, 1], self.f[:, 2]])
            order = np.lexsort((fe[:, 1], fe[:, 0])); fe, tip = fe[order], tip[order]
            same = np.flatnonzero((fe[1:] == fe[:-1]).all(1))
            e = np.concatenate([e, np.stack([tip[same], tip[same + 1]], 1)])
            d = np.linalg.norm(self.v[e[:, 0]] - self.v[e[:, 1]], axis=1)
            G = sparse.coo_matrix((d, (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
            self._graph = G.maximum(G.T)
        return self._graph

    def way(self, start, limit=np.inf, within=None):
        """the length of the way over the surface from the points `start` (indices or a mask)"""
        start = np.flatnonzero(start) if np.asarray(start).dtype == bool else np.atleast_1d(start)
        G = self.graph
        if within is not None:
            keep = sparse.diags(within.astype(float)); G = keep @ G @ keep; G.eliminate_zeros()
        return csgraph.dijkstra(G, directed=False, indices=start, min_only=True, limit=limit)

    def edge(self, inside, length=0.003):
        """a field (metres, below 0 inside) for a set of points, its border evened out over `length`"""
        y = self.even(np.where(inside, 1.0, -1.0), length)
        return -y * length

    def pieces(self, inside):
        """the connected pieces of a set of points, the largest first: a label per point (-1 outside)"""
        i = np.flatnonzero(inside); lab = np.full(len(self.v), -1)
        if len(i):
            _, c = csgraph.connected_components(self.graph[i][:, i], directed=False)
            size = np.bincount(c, weights=self.area[i]); rank = np.empty(len(size), int); rank[np.argsort(-size)] = np.arange(len(size))
            lab[i] = rank[c]
        return lab

    def between(self, label, a, b):
        """the points of the line where the label changes from a to b"""
        e = self.edges; p, q = label[e[:, 0]], label[e[:, 1]]
        a, b = np.atleast_1d(a), np.atleast_1d(b)
        m = (np.isin(p, a) & np.isin(q, b)) | (np.isin(p, b) & np.isin(q, a))
        return self.v[e[m]].mean(1)

    def level(self, x, step=0.0005):
        """the line where the field x passes through 0, as points `step` apart or less"""
        t = x[self.f]; cut = (t < 0).any(1) & (t >= 0).any(1)
        f, t = self.f[cut], t[cut]; ends = []
        odd = np.where((t < 0).sum(1) == 1, (t < 0).argmax(1), (t >= 0).argmax(1))    # (the corner that is alone on its side)
        i = np.arange(len(f))
        for k in (1, 2):
            o = (odd + k) % 3
            w = t[i, odd] / (t[i, odd] - t[i, o])
            ends.append(self.v[f[i, odd]] * (1 - w)[:, None] + self.v[f[i, o]] * w[:, None])
        n = np.maximum(np.ceil(np.linalg.norm(ends[1] - ends[0], axis=1) / step).astype(int), 1)
        k = np.repeat(i, n + 1); s = np.concatenate([np.linspace(0, 1, m + 1) for m in n]) if len(n) else np.zeros(0)
        return ends[0][k] * (1 - s)[:, None] + ends[1][k] * s[:, None]


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-20)


def both(*fields):
    """the places inside all of the fields"""
    return np.maximum.reduce(np.broadcast_arrays(*fields))


def either(*fields):
    return np.minimum.reduce(np.broadcast_arrays(*fields))


def off(points, v):
    """distance from a set of points (a line sampled finely, or single points)"""
    return cKDTree(np.atleast_2d(points)).query(v)[0]


def dense(line, step=0.0005):
    a = np.asarray(line, dtype=np.float64); s = arc(a)
    t = np.linspace(0, s[-1], max(2, int(s[-1] / step) + 1))
    return np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1)


def arc(a):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])


# ------------------------------------------------------------------------------------------------ what lies round it
class Round:
    """the parts, of whatever system, and everything the rules ask for, made when first asked for"""

    def __init__(self, shapes=None):
        self._part, self._keep = {p: Part(p, s) for p, s in (shapes or {}).items()}, {}

    def part(self, pid):
        if pid not in self._part:
            self._part[pid] = Part(pid)
        return self._part[pid]

    def kept(self, key, make):
        if key not in self._keep:
            self._keep[key] = make()
        return self._keep[key]

    def gap(self, pid, other):
        """each point's distance from another part"""
        o = self.part(other)
        return self.kept(('gap', pid, other), lambda: sdf.distance(o.v, o.f)(self.part(pid).v))

    @property
    def curves(self):
        """Z-Anatomy's vessel lines [[x, y, z, width], ...], those of the heart moved with it (room.py)"""
        def make():
            from room import Fit
            fit = Fit(os.path.join(WORK, 'room.npz'))
            raw = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
            return {k: [fit.warp_line(l) for l in o['lines']] for k, o in raw.items()}
        return self.kept('curves', make)

    @property
    def fit(self):
        from room import Fit
        return self.kept('fit', lambda: Fit(os.path.join(WORK, 'room.npz')))

    @property
    def room(self):
        from cavity import Room
        return self.kept('room', lambda: Room(WORK))

    @property
    def firm(self):
        from neighbours import chest
        return self.kept('firm', lambda: chest(WORK))

    def neighbour(self, name):
        """the surface of the lungs' firm neighbours whose name holds `name` (neighbours.py)"""
        def make():
            f = self.firm; v, t = [], []; n = 0
            for a, b, g in zip(f._v, f._f, f._g):
                if name.lower() in f.groups[g[0]].lower():
                    v.append(a); t.append(b - len_before(f, a) + n); n += len(a)
            if not v:
                raise SystemExit(f'no neighbour called {name}: {f.groups}')
            return np.concatenate(v), np.concatenate(t)

        def len_before(f, a):
            n = 0
            for x in f._v:
                if x is a:
                    return n
                n += len(x)
        return self.kept(('neighbour', name), make)

    # ---- the heart
    HEART = (RA, LA, RV, LV)

    def outside(self, pid):
        """field: below 0 where the chamber's wall is the heart's outside (most rays of a cone round its normal leave the heart)"""
        def make():
            import trimesh
            vs, fs, n = [], [], 0
            for q in (*self.HEART, TV, MV, PV, AV):
                p = self.part(q); vs.append(p.v); fs.append(p.f + n); n += len(p.v)
            heart = trimesh.Trimesh(np.concatenate(vs), np.concatenate(fs), process=False)
            p = self.part(pid)
            nn = unit(p.even(p.n, 0.003))
            u = unit(np.cross(nn, np.where(np.abs(nn[:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]]))); w = np.cross(nn, u)
            free, lined = np.zeros(len(p.v)), np.zeros(len(p.v))
            own = trimesh.Trimesh(p.v, p.f, process=False).ray
            for tilt, turns in ((0, [0]), (25, range(0, 360, 60)), (50, range(30, 390, 60))):
                for turn in turns:
                    t, a = np.radians(tilt), np.radians(turn)
                    d = np.cos(t) * nn + np.sin(t) * (np.cos(a) * u + np.sin(a) * w)
                    free += ~heart.ray.intersects_any(p.v + 0.0006 * nn, d)
                    # (the lining just inside a vessel's mouth looks out of it too: behind the lining is a thin wall, then nothing
                    # more of the chamber; behind the outside are its wall, its room and the wall across)
                    at = p.v - 0.0004 * nn
                    hit, ray = own.intersects_location(at, -d)[:2]
                    deep = np.bincount(ray, np.linalg.norm(hit - at[ray], axis=1), len(p.v))
                    lined += (np.bincount(ray, minlength=len(p.v)) == 1) & (deep * np.cos(t) < 0.004)
            f = p.edge((free >= 7) & ((lined < 8) | self.far_from_mouths(pid)), 0.0025)
            lab = p.pieces(f < 0)                                                # (small spots seen through an opening are no outside)
            size = np.bincount(lab[lab >= 0], weights=p.area[lab >= 0])
            small = (lab >= 0) & (size[np.maximum(lab, 0)] < 0.0004)
            return np.where(small, 0.002, f)
        return self.kept(('outside', pid), make)

    def mouth(self, pid, name):
        """where a great vessel's line leaves the stub the chamber has for it: (the line, the index there)"""
        p, vein = self.part(pid), 'vena cava' in name
        line = dense(max(self.curves[name], key=len) if vein else self.curves[name][0], 0.0005)
        gap = p.tree.query(line[:, :3])[0]
        return line, int(gap.argmin()) if vein else int(np.flatnonzero(gap < line[:, 3] / 2 + 0.002).max())

    def far_from_mouths(self, pid):
        """the points more than 20 mm from the mouth of a vein (all of them on a ventricle)"""
        d = [np.linalg.norm(self.part(pid).v - line[k, :3], axis=1) for line, k in (self.mouth(pid, n) for n in VEINS.get(pid, ()))]
        return np.min(d, axis=0) > 0.020 if d else np.ones(len(self.part(pid).v), bool)

    def facing(self, pid, length=0.010):
        p = self.part(pid)
        return self.kept(('facing', pid, length), lambda: unit(p.even(p.n, length)))

    @property
    def axis(self):
        """(the middle of the left ventricle's base, the heart's tip, its index on the left ventricle)"""
        def make():
            base = (self.part(MV).v.mean(0) + self.part(AV).v.mean(0)) / 2
            lv = self.part(LV); d = np.linalg.norm(lv.v - base, axis=1)
            k = int(np.where(self.outside(LV) < 0, d, 0).argmax())
            return base, lv.v[k], k
        return self.kept('axis', make)

    def terminal_plane(self):
        """the plane of the sulcus terminalis: through the right side of the superior and the inferior vena cava's
        mouth, square to the atrium's wall between them -> (point, the direction toward the front, the two ends)"""
        def make():
            p = self.part(RA); out = self.outside(RA) < 0
            ends = []
            for top, name, turn in ((True, 'Superior vena cava', 0.55), (False, 'Inferior vena cava (thoracic part)', 0.0)):
                y = p.v[:, 1].max() - 0.012 if top else p.v[:, 1].min() + 0.012
                l = dense(max(self.curves[name], key=len)); c = l[np.abs(l[:, 1] - y).argmin(), :3]
                band = out & (np.abs(p.v[:, 1] - y) < 0.004) & (np.linalg.norm(p.v - c, axis=1) < 0.022)
                toward = unit(np.array([-1.0, 0, turn]))                         # (the front of the upper vena cava's right side; the lower one's right side)
                ends.append(p.v[np.flatnonzero(band)[(unit(p.v[band] - c) @ toward).argmax()]])
            a, b = ends
            near = out & (off(dense(np.array([a, b])), p.v) < 0.020)
            m = unit(p.n[near].mean(0))
            n = unit(np.cross(b - a, m)); n = n if n[2] > 0 else -n
            return a, n, a, b
        return self.kept('terminal', make)

    def vein(self, name):
        """the end of a pulmonary vein's line at the left atrium"""
        return self.curves[name][0][0, :3]

    def auricle(self, pid):
        """the auricle: the part of the outside beyond its root, seen from its tip"""
        def make():
            p = self.part(pid); out = self.outside(pid) < 0
            toward = unit(np.array([0.75, 0.35, 0.60]) if pid == RA else np.array([0.55, 0.0, 0.85]))
            tip = int(np.where(out, p.v @ toward, -1e9).argmax())
            way = p.way(tip, within=out)
            return tip, way
        return self.kept(('auricle', pid), make)

    def leaflet_names(self, pid):
        """the leaflet of every point of a valve"""
        def make():
            p = self.part(pid)
            if pid in (PV, AV):
                names = AORTIC if pid == AV else PULMONARY
                key = lambda n: n.split(' ')[0].split('-')[0]                    # noqa: E731
            else:
                names = ['Inferior leaflet of right atrioventricular valve', 'Septal leaflet of right atrioventricular valve'] if pid == TV else \
                    ['Posterior leaflet of left atrioventricular valve']
                key = lambda n: {'Inferior': 'posterior', 'Septal': 'septal', 'Posterior': 'posterior'}[n.split(' ')[0]]   # noqa: E731
            d = []
            for n in names:
                v, f, _ = load_src(n, WORK)
                d.append(sdf.distance(self.fit.warp(v), f)(p.v))
            names = [key(n) for n in names]
            if pid in (TV, MV):                                                  # (the front leaflet, which the sources lack: leaflets.py)
                new = np.load(os.path.join(WORK, 'leaflets.npz')); k = ('tricuspid' if pid == TV else 'mitral') + '_anterior'
                d.append(sdf.distance(new[k + '__v'], new[k + '__f'])(p.v)); names.append('anterior')
            return names, np.stack(d)
        return self.kept(('leaflets', pid), make)

    def sheet(self, pid):
        """field: below 0 on an atrioventricular valve's sheets, above 0 on its tendinous cords. Seen from inside the valve's own
        flesh, a sheet goes on for some way to most sides (at its edge to half of them), a cord only along itself. Sheet
        patches are of some size (where a bundle of cords runs together is a small one)"""
        def make():
            import trimesh
            p = self.part(pid); ray = trimesh.Trimesh(p.v, p.f, process=False).ray
            nn = unit(p.even(p.n, 0.0006))
            def reach(o, d):                                                     # how far the flesh goes on from o along d
                hit, i, _ = ray.intersects_location(o, d, multiple_hits=False)
                out = np.full(len(o), 0.02); out[i] = np.linalg.norm(hit - o[i], axis=1)
                return out
            deep = np.clip(reach(p.v - 0.00005 * nn, -nn), 0.0002, 0.0016)
            o = p.v - (0.00005 + deep / 2)[:, None] * nn
            u = unit(np.cross(nn, np.where(np.abs(nn[:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]]))); w = np.cross(nn, u)
            sides = np.stack([reach(o, np.cos(t) * u + np.sin(t) * w) > 0.0024 for t in np.arange(12) * np.pi / 6])
            core = p.even((sides.sum(0) >= 5).astype(float), 0.0008) > 0.5
            lab = p.pieces(core); size = np.bincount(lab[lab >= 0], weights=p.area[lab >= 0])
            core &= size[np.maximum(lab, 0)] > 0.00010
            f = p.even(np.minimum(p.way(core), 0.010), 0.0008) - 0.0010
            lab = p.pieces(f >= 0); size = np.bincount(lab[lab >= 0], weights=p.area[lab >= 0])
            return np.where((lab >= 0) & (size[np.maximum(lab, 0)] < 0.00006), -0.001, f)    # (a corner of a sheet at the ring)
        return self.kept(('sheet', pid), make)

    # ---- the lungs
    SISTERS = {RS: (RM, RI), RM: (RS, RI), RI: (RS, RM), LS: (LI,), LI: (LS,)}

    SIDES = {'W': ('ribs', 'costal cartilages', 'sternum', 'intercostal muscles', 'subcostal muscles', 'transversus thoracis', 'scalene muscles'),
             'V': ('thoracic vertebrae', 'longus colli', 'vessel: Hemi-azygos', 'vessel: Accessory hemi-azygos'), 'D': ('diaphragm',),
             'M': ('pericardium', 'oesophagus', 'trachea', 'vessel: ')}

    def side(self, key):
        """the lungs' firm neighbours on one side of them (neighbours.py), as a Firm of their own"""
        def make():
            from neighbours import Firm
            f, out, n = self.firm, Firm(), 0
            for v, t, g, w in zip(f._v, f._f, f._g, f._walls):
                own = next(k for k in 'WVDM' if f.groups[g[0]].startswith(self.SIDES[k]))
                if own == key:
                    out.solid(f.groups[g[0]], v, t - n, w)
                n += len(v)
            return out
        return self.kept(('side', key), make)

    def beside_spine(self, P):
        """which points lie at the side of the spine: no further out than the tips of the transverse processes at their height, no
        further forward than the front of the vertebral bodies; and how far inside those tips each point is"""
        def make():
            import trimesh
            g = trimesh.load(os.path.join(ROOT, 'models/vertebral_column/vertebral_column_full.glb'), process=False).geometry
            at = []
            for k in range(12, 0, -1):                                           # (from the lowest up)
                v = np.asarray(g[f'vertebra_t{k}'].vertices); a, b = v[v[:, 0].argmin()], v[v[:, 0].argmax()]
                front = v[v[:, 2].argmax()]
                at.append([(a[1] + b[1]) / 2, (b[0] - a[0]) / 2, front[1], front[2]])
            return np.array(at).T
        y, out, yf, front = self.kept('transverse processes', make)
        inside = np.interp(P[:, 1], y, out) - np.abs(P[:, 0])
        return (inside > 0) & (P[:, 2] < np.interp(P[:, 1], yf, front)), inside

    def surfaces(self, pid):
        """the surface of a lobe or a sac each point belongs to: 'W' chest wall, 'M' mediastinum, 'D' diaphragm, and on a lobe
        'F' another lobe, 'V' the spine -> (label, {surface: field}). Each point goes to the neighbour it lies on and faces.
        The spine's side belongs to the medial surface (Võ Trường Toản lecture, 8.2.5.2.2: its back part) and reaches out to
        the transverse processes, over which the posterior border runs (8.2.7.1.4; Y Hà Nội 2.5.1 says the same)"""
        def make():
            p = self.part(pid); nn = unit(p.even(p.n, 0.003)); lobe = pid in self.SISTERS
            keys = ['W', 'M', 'D', 'V']
            cost = []
            for k in keys:
                gap, away, _ = self.side(k).at(p.v)
                cost.append(np.maximum(gap, 0) + 0.006 * (1 + (away * nn).sum(1)))    # (the second: 0 where the lobe faces it straight on)
            if not lobe:                                                         # (between chest wall and diaphragm the sac is a sheet, pleura.py: one side of it is
                w, m, d = (self.room.at(k, p.v) for k in 'WMD')                  # the costal pleura and the other the diaphragmatic, down to the sheet's border)
                sheet = (beyond_lung(self, pid) > SHEET) & (d < m) & (w < 0.010); facing = (inward(self.room, 'W', p.v) * nn).sum(1)
                for k, x in zip(keys, (0.006 * (1 + facing), 1.0, 0.006 * (1 - facing), 1.0)):
                    cost[keys.index(k)] = np.where(sheet, x, cost[keys.index(k)])
            if lobe:
                keys.append('F')
                d = np.min([self.gap(pid, q) for q in self.SISTERS[pid]], axis=0)
                cost.append(np.where(d < 0.003, d - 0.002, 1.0))
            cost = np.stack(cost); lab = cost.argmin(0)
            if lobe:
                near, inside = self.beside_spine(p.v)
                back = p.v[:, 2] < self.part('organ.right_main_bronchus').v[:, 2].mean() + 0.005
                lab[(lab == 0) & (inside > 0) & back] = 1                        # (beside the heads and necks of the ribs the lobe faces the midline)
                lab[(lab == 1) & near & (cost[1] > np.minimum(cost[0], cost[3]))] = 3
                lab[(lab == 3) & ~near] = np.where(inside > 0, 1, 0)[(lab == 3) & ~near]
            else:                                                                # (the costal pleura lines the spine's sides too)
                lab[lab == 3] = 0
            lab = p.even(np.eye(len(keys))[lab], 0.0040).argmax(1)
            stray = np.zeros(len(lab), bool)                                     # each surface is one piece (a lobe may meet two others)
            for k, key in enumerate(keys):
                piece = p.pieces(lab == k); size = np.bincount(piece[piece >= 0], weights=p.area[piece >= 0])
                stray |= (piece > 0) & (key != 'F' or size[np.maximum(piece, 0)] < 0.0005)
            lab[stray] = lab[~stray][cKDTree(p.v[~stray]).query(p.v[stray])[1]]
            share = p.even(np.eye(len(keys))[lab], 0.0040); lab = share.argmax(1)
            field = {key: of_shares(share, k, 0.0040) for k, key in enumerate(keys)}
            self._keep['shares', pid] = keys, share
            return np.array(keys)[lab], field
        return self.kept(('surfaces', pid), make)

    def border(self, pid, one, others):
        """the line where the surface `one` of a lobe or a sac meets one of `others`, as points"""
        self.surfaces(pid)
        keys, share = self._keep['shares', pid]; p = self.part(pid)
        top = lambda ks: share[:, [keys.index(k) for k in ks]].max(1)            # noqa: E731
        a, b, rest = top(one), top(others), [k for k in keys if k not in one + others]
        line = p.level(b - a)
        if len(rest) and len(line):
            third = (top(rest) - np.maximum(a, b))[p.tree.query(line)[1]]
            line = line[third < 0.05]
        return line

    def patches(self, pid):
        """the source's segment patch of every point of a lobe (0 = the hilum) -> shares per patch"""
        def make():
            d = np.load(os.path.join(WORK, 'lungs.npz')); key = safe(LOBE_SOURCE[pid])
            v, f, m = d[key + '__v'], d[key + '__f'], d[key + '__m']
            p = self.part(pid)
            c = p.v[p.f].mean(1); lab = m[sdf.nearest_face(v, f)(c)]             # (a triangle is of one patch: the lobe is built along their borders)
            a = np.linalg.norm(np.cross(p.v[p.f[:, 1]] - p.v[p.f[:, 0]], p.v[p.f[:, 2]] - p.v[p.f[:, 0]]), axis=1)
            keys = np.unique(m); share = np.zeros((len(p.v), len(keys)))
            for i, k in enumerate(keys):
                for j in range(3):
                    np.add.at(share[:, i], p.f[lab == k, j], a[lab == k])
            return list(keys), p.even(share / np.maximum(share.sum(1, keepdims=True), 1e-20), 0.0015)
        return self.kept(('patches', pid), make)


LOBE_SOURCE = {RS: 'Superior lobe of right lung', RM: 'Middle lobe of right lung', RI: 'Inferior lobe of right lung',
               LS: 'Superior lobe of left lung', LI: 'Inferior lobe of left lung'}
LOBES_OF = {'organ.pleura_r': (RS, RM, RI), 'organ.pleura_l': (LS, LI)}
FRONT, DOWN, LEFT, BACK = unit(np.array([[-0.10, 0.25, 1.0], [0.0, -1.0, -0.30], [1.0, 0.05, -0.25], [-0.25, 0.20, -1.0]]))


def of_shares(share, k, scale):
    other = np.delete(share, k, 1).max(1)
    return (other - share[:, k]) * scale


# ------------------------------------------------------------------------------------------------ the rules
def heart_surface(R, pid, which):
    p, nn, out = R.part(pid), R.facing(pid), R.outside(pid)
    s = {'front': nn @ FRONT, 'down': nn @ DOWN, 'left': nn @ LEFT, 'back': nn @ BACK}
    can = {RV: ('front', 'down'), LV: ('front', 'down', 'left'), RA: ('front', 'down', 'back'), LA: ('front', 'down', 'left', 'back')}[pid]
    if which not in can:
        return None
    if pid == RA:                                                                # the sulcus terminalis parts the front from the base
        a, n, _, _ = R.terminal_plane()
        side = (p.v - a) @ n
        line, k = R.mouth(RA, VEINS[RA][1])                                      # the narrow atrial part of the lower surface: its floor
        high = p.v[:, 1] - line[k, 1] - 0.006                                    # round the inferior vena cava, behind the sulcus terminalis
        field = {'front': -side, 'back': both(side, -high), 'down': both(side, high)}[which]
    else:
        field = 0.012 * (np.max([s[k] for k in can if k != which], axis=0) - s[which])
    if pid == LA:                                                                # of the left atrium only the auricle reaches the front and
        ear = auricle(R, LA)                                                     # the left side; the veins' mouths belong to the base
        ahead = max(R.vein(n)[2] for n in ('Left superior pulmonary vein', 'Left inferior pulmonary vein')) + 0.012
        if which in ('front', 'left'):
            field = both(field, either(ear, ahead - p.v[:, 2]))
        else:
            left = 0.012 * (np.max([s[k] for k in can if k != which and k != 'left'], axis=0) - s[which])
            field = both(np.where(p.v[:, 2] < ahead, left, field), -ear)
    return both(p.even(field, 0.003), out)


def heart_apex(R, pid):
    p = R.part(pid)
    return both(p.way(R.axis[2]) - 0.011, R.outside(pid))


def groove(R, pid, others, half=0.0042):
    """the outside next to a neighbour chamber"""
    p = R.part(pid)
    return tidy(p, both(p.even(np.min([R.gap(pid, q) for q in others], axis=0), 0.0015) - half, R.outside(pid)))


def tidy(p, field, least=0.00002):
    """the field without its specks (pieces smaller than `least` square metres)"""
    lab = p.pieces(field < 0)
    if lab.max() < 1:
        return field
    size = np.bincount(lab[lab >= 0], weights=p.area[lab >= 0])
    speck = (lab >= 0) & (size[np.maximum(lab, 0)] < least)
    return np.where(speck, 0.001, field)


# how far the borders are evened out along the surface, metres, by the size of the part; a border follows what the rule measures (the gap
# to the next chamber, the way over the surface), which trembles by a millimetre or so from point to point
EVEN = (('valve', 0.0005), ('bronchus', 0.0008), ('trachea', 0.0008), ('oesophagus', 0.0012), ('pleura', 0.0020), ('pericardium', 0.0020), ('', 0.0015))
WIDER = {'pleura_surface': 0.0040, 'costodiaphragmatic_recess': 0.0050, 'costomediastinal_recess': 0.0030, 'hilum': 0.0030, 'pressed': 0.0025, 'lung_surface': 0.0025, 'segment': 0.0025}     # (large areas of the lungs)
SPECK = {'pleura_surface': 0.0005, 'costodiaphragmatic_recess': 0.0005, 'costomediastinal_recess': 0.0002}     # (loose bits and holes smaller than this go, square metres)
ON_RINGS = ('rings', 'between_rings')              # (their border is that of the rings' colour)
AS_THEY_ARE = ('cords', 'leaflet', 'cusp', 'nodules', 'rings', 'between_rings')   # (many small pieces by nature)


def evened(p, field, rule):
    """the field with a smooth border, without specks beside its area and without pinholes in it"""
    far = WIDER.get(rule) or next(d for k, d in EVEN if k in p.id)
    f = p.even(np.clip(field, -4 * far, 4 * far), far)
    if not (f < 0).any() or rule in AS_THEY_ARE:
        return f if (f < 0).any() else field
    for sign in (1, -1):
        lab = p.pieces(sign * f < 0)
        if lab.max() < 1:
            continue
        size = np.bincount(lab[lab >= 0], weights=p.area[lab >= 0])
        speck = (lab >= 0) & (size[np.maximum(lab, 0)] < min(SPECK.get(rule, 0.00002), size.max() * 0.05))
        f = np.where(speck, sign * 0.001, f)
    return f


def notch_point(R):
    """where the two interventricular grooves meet, right of the apex"""
    def make():
        p = R.part(RV); g = groove(R, RV, (LV,)) < 0
        return p.v[np.flatnonzero(g)[np.linalg.norm(p.v[g] - R.axis[1], axis=1).argmin()]]
    return R.kept('notch', make)


def apical_notch(R, pid):
    p = R.part(pid)
    return both(groove(R, pid, (LV if pid == RV else RV,), 0.0055), np.linalg.norm(p.v - notch_point(R), axis=1) - 0.009)


def interventricular_sulcus(R, pid, which):
    """the groove between the ventricles falls into its front and its lower part at the notch"""
    p, nn = R.part(pid), R.facing(pid, 0.006)
    field = both(groove(R, pid, (LV if pid == RV else RV,)), 0.0065 - np.linalg.norm(p.v - notch_point(R), axis=1))
    lab = p.pieces(field < 0)
    ahead = np.array([(nn[lab == k] @ (FRONT - DOWN)).mean() > 0 for k in range(lab.max() + 1)])
    other = (lab >= 0) & (ahead[np.maximum(lab, 0)] != (which == 'front'))
    return np.where(other, 0.001, field)


def coronary_sulcus(R, pid):
    """a band beside the line where the outer walls of the atria and the ventricles meet. The auricles lie over the ventricles: their edge
    is not the groove. The right ventricle meets the right atrium only (its cone passes the left auricle)"""
    p, out = R.part(pid), R.outside(pid)
    if pid in (RV, LV):
        g = []
        for q in (RA, LA) if pid == LV else (RA,):
            a = R.part(q); keep = auricle(R, q) > 0
            f = a.f[keep[a.f].all(1)]
            g.append(R.kept(('body gap', pid, q), lambda a=a, f=f: sdf.distance(a.v, f)(p.v)))
        return tidy(p, both(p.even(np.min(g, axis=0), 0.0015) - 0.0045, out))
    to_ventricle, to_atrium, ear = np.min([R.gap(pid, q) for q in (RV, LV)], axis=0), R.gap(pid, LA if pid == RA else RA), auricle(R, pid)
    at = p.edges[(out[p.edges] < 0).sum(1) == 1]
    near = to_ventricle[at].mean(1)
    line = p.v[at].mean(1)[(near < 0.0065) & (near < to_atrium[at].mean(1)) & (ear[at].mean(1) > 0.002)]
    band = both(off(line, p.v) - 0.0045, out, 0.002 - ear)
    lab = p.pieces(band < 0)
    return tidy(p, band, np.bincount(lab[lab >= 0], weights=p.area[lab >= 0]).max() / 3)


def interatrial_sulcus(R, pid):
    """a band beside the line where the outer walls of the two atria meet"""
    p, out = R.part(pid), R.outside(pid)
    at = p.edges[(out[p.edges] < 0).sum(1) == 1]
    line = p.v[at].mean(1)[R.gap(pid, LA if pid == RA else RA)[at].mean(1) < 0.006]
    return both(off(line, p.v) - 0.0035, out)


def auricle(R, pid):
    tip, way = R.auricle(pid)
    return both(np.where(np.isfinite(way), way, 1.0) - AURICLE[pid], R.outside(pid))


AURICLE = {RA: 0.037, LA: 0.053}


def sulcus_terminalis(R, pid):
    p = R.part(pid); a, n, top, low = R.terminal_plane()
    d = unit(low - top); s = (p.v - top) @ d; L = np.linalg.norm(low - top)
    return both(np.abs((p.v - a) @ n) - 0.0030, -s, s - L, R.outside(pid), 0.03 * (0.2 - p.n @ unit(np.cross(low - top, n) * np.sign(np.cross(low - top, n) @ [-1.0, 0, 0]))))


def opening(R, pid, names):
    """the rims of the vessels' mouths: the ends of the stubs the chamber has there"""
    out = []
    p = R.part(pid)
    for name in names.split('|'):
        if pid == LA:                                                            # (its veins' mouths are cut off flat where mouths.py says)
            at, into, (wide, _) = MOUTHS['_'.join(name.lower().split()[:2])]
            out.append(rim(p, np.array(at) + END * unit(np.array(into)), -unit(np.array(into)), reach=wide / 2 + 0.0035, depth=0.0045)); continue
        line, k = R.mouth(pid, name)
        a, b = line[max(k - 16, 0), :3], line[min(k + 16, len(line) - 1), :3]
        way = b - a if (b - a) @ (line[k, :3] - p.v.mean(0)) > 0 else a - b
        out.append(rim(p, line[k, :3], unit(way)))
    return either(*out)


def rim(p, a, way, reach=0.018, depth=0.020, width=0.0032):
    """the crest of the ring a tube-like stub ends in, near the point a on its axis, pointing along `way`: where its wall turns
    from its outer to its inner face"""
    s = (p.v - a) @ way; r = p.v - a - s[:, None] * way; d = np.linalg.norm(r, axis=1)
    near = (d < reach) & (np.abs(s) < depth)
    outer = np.where((p.n * r).sum(1) > 0, 1, 0); outer[~near] = -1
    crest = p.between(outer, 0, 1)
    # one ring round the axis: in each direction the crest's outermost point along the axis
    c = crest - a; h = c @ way; q = c - h[:, None] * way
    u = unit(np.cross(way, [0.0, 0.0, 1.0] if abs(way[2]) < 0.9 else [1.0, 0, 0])); w = np.cross(way, u)
    turn = np.floor((np.arctan2(q @ w, q @ u) + np.pi) / (2 * np.pi) * 24).astype(int) % 24
    ring = []
    for t in range(24):
        i = np.flatnonzero(turn == t)
        if len(i):
            ring.append(crest[i[h[i].argmax()]])
    ring = np.array(ring)
    mid = np.median((ring - a) @ way); ring = ring[np.abs((ring - a) @ way - mid) < 0.008]
    return off(dense(np.concatenate([ring, ring[:1]])), p.v) - width


def conus(R, pid):
    p = R.part(pid)
    return p.way(R.gap(pid, PV) < 0.0025) - 0.020


def valve_ring(R, valve, wall):
    """the ring a valve hangs on: its middle and the direction out of the heart, or into it (the plane its points lie in)"""
    p = R.part(valve); c = p.v.mean(0)
    n = np.linalg.svd(p.v - c, full_matrices=False)[2][2]
    return c, n if n @ (c - R.part(wall).v.mean(0)) > 0 else -n


def root(R, pid, which):
    """the rim of the ventricle where the great artery begins"""
    a, way = valve_ring(R, PV if which == 'pulmonary' else AV, pid)
    return rim(R.part(pid), a, way, reach=0.024, depth=0.022, width=0.0035)


def inlet(R, pid, which):
    """the rim of the ventricle's mouth toward the atrium, where the valve hangs"""
    valve, atrium = (TV, RA) if which == 'tricuspid' else (MV, LA)
    p, a = R.part(valve), R.part(atrium)
    ring = p.v[R.gap(valve, atrium) < 0.0030]                                    # (the valve's own edge on the atrium's side)
    c = ring.mean(0); n = np.linalg.svd(ring - c, full_matrices=False)[2][2]
    way = n if n @ (a.v.mean(0) - c) > 0 else -n
    return rim(R.part(pid), c, way, reach=0.030, depth=0.014, width=0.0035)


def leaflet(R, pid, which):
    p = R.part(pid); names, d = R.leaflet_names(pid)
    share = p.even(np.eye(len(names))[d.argmin(0)], 0.0015)
    return both(of_shares(share, names.index(which), 0.0015), R.sheet(pid))


def cords(R, pid):
    return -R.sheet(pid)


def cusp(R, pid, which):
    p = R.part(pid); names, d = R.leaflet_names(pid)
    share = p.even(np.eye(len(names))[d.argmin(0)], 0.0010)
    return of_shares(share, names.index(which), 0.0015)


def nodules(R, pid):
    """the middle of each cusp's free edge: in the closed valve the three of them touch where the three edges run together, at the
    artery's end of the line along which the cusps lie against one another"""
    p = R.part(pid); names, d = R.leaflet_names(pid); lab = d.argmin(0)
    cusps = [cKDTree(p.v[lab == k]) for k in range(len(names))]
    apart = np.max([t.query(p.v)[0] for t in cusps], axis=0)
    line = p.v[apart < max(0.0015, np.sort(apart)[20])]
    c = p.v.mean(0); way = np.linalg.svd(p.v - c, full_matrices=False)[2][2]
    way = way if way[1] > 0 else -way                                            # (both arteries leave the heart upward)
    end = line[((line - line.mean(0)) @ way).argmax()]
    return off(np.array([t.data[t.query(end)[1]] for t in cusps]), p.v) - 0.0016


def pericardium_outside(R, pid):
    return np.full(len(R.part(pid).v), -0.002)


def transverse_sinus(R, pid):
    """where the passage lies behind the sac's wall: along the seam between the great arteries in front (ascending aorta, pulmonary
    trunk) and the superior vena cava and the left atrium with its upper left vein behind them, from its right mouth to its left"""
    p = R.part(pid); c = R.curves
    def tubes(lines):
        l = np.concatenate([dense(x) for x in lines])
        d, i = cKDTree(l[:, :3]).query(p.v, k=12)
        return (d - l[i, 3] / 2).min(1)
    art = tubes([c['Ascending aorta'][0], c['Bifurcation of pulmonary trunk'][0]])
    ven = np.minimum(tubes([c['Superior vena cava'][0], *c['Left superior pulmonary vein'][:1]]), R.gap(pid, LA))
    back = p.even(p.v[:, 2], 0.004) - (dense(c['Ascending aorta'][0])[:, 2].mean() + 0.004)          # (not the seam's end on the front)
    f = both(np.abs(p.even(art - ven, 0.003)) - 0.0040, np.maximum(art, ven) - 0.016, back, p.v[:, 1] - p.v[:, 1].max() + 0.008)
    return tidy(p, f, 0.00003)


def oblique_sinus(R, pid):
    """the back wall of the sac behind the left atrium, between the pulmonary veins and the inferior vena cava"""
    p = R.part(pid); c = R.curves
    P = {k: c[n][0][0, :3] for k, n in (('rs', 'Right superior pulmonary vein'), ('ri', 'Right inferior pulmonary vein'),
                                        ('ls', 'Left superior pulmonary vein'), ('li', 'Left inferior pulmonary vein'))}
    la = R.part(LA)
    low = la.v[:, 1].min() + 0.004
    poly = np.array([P['rs'][:2], P['ls'][:2], P['li'][:2], [P['li'][0] - 0.004, low], [P['ri'][0] + 0.006, low], P['ri'][:2]])
    return both(polygon(poly, p.v[:, :2]), 0.03 * (0.25 - R.facing(pid) @ BACK), R.gap(pid, LA) - 0.010)


def polygon(poly, q):
    """distance to a polygon's edge, below 0 inside"""
    d, inside = np.full(len(q), np.inf), np.zeros(len(q), bool)
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - a - t[:, None] * (b - a), axis=1))
        with np.errstate(divide='ignore', invalid='ignore'):
            inside ^= ((a[1] > q[:, 1]) != (b[1] > q[:, 1])) & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(inside, -d, d)


# ---- trachea
def tube_frame(R, pid):
    """the windpipe's own frame: the angle of each point from the back, the relief of its outer wall (metres)"""
    def make():
        p = R.part(pid); y = p.v[:, 1]
        ys = np.arange(y.min(), y.max() + 0.002, 0.002)
        mid = []
        for h in ys:
            m = np.abs(y - h) < 0.003
            q = p.v[m] if m.any() else p.v
            mid.append([(q[:, 0].min() + q[:, 0].max()) / 2, h, (q[:, 2].min() + q[:, 2].max()) / 2])
        mid = np.array(mid)
        c = np.stack([np.interp(y, ys, mid[:, k]) for k in range(3)], 1)
        r = p.v - c; r[:, 1] = 0
        out = (p.n * unit(r)).sum(1) > 0                                         # the outer face (the inner one looks at the middle)
        out = p.even(out.astype(float), 0.001) > 0.5
        back = unit(r) @ np.array([0, 0, -1.0])
        smooth = p.even(p.v, 0.0035)
        relief = ((p.v - smooth) * p.n).sum(1)                                   # (a round tube stands out of its smoothed self everywhere:
        return out, back, relief - p.even(relief, 0.006), c                      # the rings are what stands out more than its surroundings)
    return R.kept(('tube', pid), make)


def flat_back(R, pid):
    p = R.part(pid); out, back, _, c = tube_frame(R, pid)
    nn = unit(p.even(p.n * np.where(out, 1, -1)[:, None], 0.002))
    return 0.012 * (0.80 - p.even(nn @ np.array([0, 0, -1.0]), 0.002))


def ring_field(R, pid):
    """below 0 on the cartilage rings: metres from a ring's border. Airway.py knows where each of them lies, also at its tips, where it
    runs out into the wall: on the trachea between two planes, on a main bronchus by the way along it"""
    p = R.part(pid)
    if 'trachea' in pid:
        return airway.between_grooves(p.v)
    key = pid.split('.')[1].replace('_bronchus', ''); d = np.load(os.path.join(WORK, 'airway_pieces', '_surface.npz'))
    return airway.ring_border(key, p.v, d['V'][np.unique(d['F'][d['part'] == airway.PARTS.index(key)])], d['cut_' + key])


def ringed_wall(R, pid):
    """below 0 on the part of the outside that has rings and bands: not on the membranous wall, not past the fork"""
    p = R.part(pid); out, *_ = tube_frame(R, pid)
    return both(-flat_back(R, pid), fork(R, pid), p.edge(out, 0.001))


def rings(R, pid):
    return both(ring_field(R, pid), ringed_wall(R, pid))


def between_rings(R, pid):
    return both(-ring_field(R, pid), ringed_wall(R, pid))


def on_rings(R, p, rule, lv='full'):
    """the rings, or the bands between them, on a level's own points: they end where the rings' colour ends there (finer.py: 0 on a ring, 1
    beside it), so that the two borders are one line"""
    m = SL.meshes(p.rid, lv)[p.id]; ring = (np.asarray(m['mesh'].visual.vertex_attributes['color'])[:, 3] / 65535 - 0.5) * 2 * MM
    if rule == 'rings':
        return ring
    room = R.kept(('ringed wall', p.id), lambda: p.even(np.clip(ringed_wall(R, p.id), -3 * MM, 3 * MM), 0.8 * MM))
    return both(-ring, carried(p, m, room))


def carried(p, m, field):
    """a field of the detailed level at the points of another level: from the nearest places that face the same way (a thin wall's other
    side lies nearer than many of them)"""
    d, i = p.tree.query(m['v'], k=12); w = ((p.n[i] * unit(m['n'])[:, None]).sum(2) > 0.2) / (d + 1e-4) ** 2
    w[w.sum(1) == 0, 0] = 1; return (w * field[i]).sum(1) / w.sum(1)


def fork(R, pid):
    """below 0 on the trachea above its fork, and on a main bronchus up to where it divides: the wall widens there and shows no ring. The
    ends lie between two rings, so that the last one is whole (RINGS_END: metres before the fork)"""
    p = R.part(pid)
    if pid.endswith('trachea_cervical'):
        return np.full(len(p.v), -0.01)
    if pid.endswith('trachea_thoracic'):                                         # (under its lowest ring)
        planes, half = airway.trachea_grooves(); return planes[-1, 0] + p.v[:, [0, 2]] @ planes[-1, 1:] + half - p.v[:, 1]
    side = 'left' if 'left' in pid else 'right'
    joint = lambda *names: p.v[np.min([R.gap(pid, f'organ.{q}') for q in names], axis=0) < 0.0006].mean(0)      # noqa: E731
    a = joint('trachea_thoracic')
    b = joint(f'{side}_inferior_lobar_bronchus', f'{side}_{"superior" if side == "left" else "middle"}_lobar_bronchus')
    along = (p.v - b) @ unit(b - a) + RINGS_END[pid]
    if side == 'left':
        return along
    return both(along, 0.0040 - p.even(R.gap(pid, 'organ.right_superior_lobar_bronchus'), 0.0015))


RINGS_END = {'organ.left_main_bronchus': 0.0107, 'organ.right_main_bronchus': 0.0080}


def membranous_wall(R, pid):
    p = R.part(pid); out, *_ = tube_frame(R, pid)
    return both(flat_back(R, pid), p.edge(out, 0.001))


def carina(R, pid):
    """the ridge between the two main bronchi: from the outside the crotch, from the inside the keel over it"""
    p = R.part(pid)
    a, b = R.part('organ.right_main_bronchus'), R.part('organ.left_main_bronchus')
    low = p.v[:, 1].min()
    mid = np.abs(p.v[:, 0] - 0.0) < 0.006
    q = p.v[mid & (p.v[:, 1] < low + 0.012)]
    x = np.median(q[np.argsort(q[:, 1])[:40], 0]) if len(q) else 0.0
    z0, z1 = q[:, 2].min() + 0.002, q[:, 2].max() - 0.002
    # the keel: the highest inner points between the two mouths, from the back to the front
    line = []
    for z in np.linspace(z0, z1, 12):
        m = (np.abs(p.v[:, 2] - z) < 0.0025) & (np.abs(p.v[:, 0] - x) < 0.005) & (p.v[:, 1] < low + 0.012)
        if m.any():
            line.append(p.v[m][p.v[m][:, 1].argmin()] + [0, 0.0008, 0])
    return off(dense(np.array(line)), p.v) - 0.0030


def bronchus(R, pid, number):
    p = R.part(pid)
    def make():
        d = np.load(os.path.join(WORK, 'airway_names.npz'))
        face = sdf.nearest_face(d['v'], d['f'])(p.v)
        return np.array([str(x) for x in d['numbers']])[d['face_object'][face]]
    names = R.kept(('bronchus', pid), make)
    keys = sorted(set(names)); share = R.kept(('bronchus share', pid), lambda: p.even(np.array([[n == k for k in keys] for n in names], dtype=float), 0.002))
    if number not in keys:
        raise SystemExit(f'{pid}: no {number} among {keys}')
    return of_shares(share, keys.index(number), 0.002)


# ---- lungs
def lung_surface(R, pid, key):
    """key: one surface, or two that make one ('MV': the mediastinal surface, its mediastinal and its vertebral part)"""
    lab, field = R.surfaces(pid)
    if len(key) == 1:
        return field.get(key) if (lab == key).any() else None
    p = R.part(pid)
    return p.edge(np.isin(lab, list(key)), 0.0025)


def above_first_rib(R, pid):
    """how far below the first rib a point lies (metres, below 0 above it): below the plane of that rib's lower face, 5 mm under
    the plane through its middle"""
    side = 'r' if pid in (RS, 'organ.pleura_r') else 'l'
    def make():
        import trimesh
        g = trimesh.load(os.path.join(ROOT, 'models/thorax/thorax_full.glb'), process=False).geometry['rib_1_' + side]
        v = np.asarray(g.vertices); c = v.mean(0)
        n = np.linalg.svd(v - c, full_matrices=False)[2][2]
        n = n if n[1] > 0 else -n
        return c - 0.005 * n, n
    c, n = R.kept(('first rib', side), make)
    return -((R.part(pid).v - c) @ n)


def lung_apex(R, pid):
    """the top: round the highest point, and all that rises over the first rib in front of it"""
    p = R.part(pid); way = p.way(int(p.v[:, 1].argmax()))
    f = p.even(either(both(above_first_rib(R, pid), way - 0.045), way - 0.020), 0.004)
    return np.where(p.pieces(f < 0) > 0, 0.001, f)


def upright(line, share):
    """which points of a line lie where it runs up and down (share: the upright part of its direction)"""
    return np.array([abs(np.linalg.svd(line[near] - line[near].mean(0), full_matrices=False)[2][0, 1]) if len(near) > 3 else 0 for near in cKDTree(line).query_ball_point(line, 0.007)]) > share


def lung_border(R, pid, which):
    p = R.part(pid)
    line = {'low': lambda: R.border(pid, 'D', 'WMV'), 'back': lambda: R.border(pid, 'W', 'V'), 'front': lambda: front_line(R, pid)}[which]()
    if which == 'back' and len(line):                                            # (its upright part: not the upper end of the spine's side)
        line = line[upright(line, 0.7)]
    return tidy(p, off(line, p.v) - 0.0030, 0.00006) if len(line) else None


def fissure(R, pid, which):
    p = R.part(pid)
    pairs = {'horizontal': {RS: (RM,), RM: (RS,)}, 'oblique': {RS: (RI,), RM: (RI,), RI: (RS, RM), LS: (LI,), LI: (LS,)}}[which]
    if pid not in pairs:
        return None
    line = R.border(pid, 'F', 'WMDV')
    sis = R.SISTERS[pid]
    near = np.stack([cKDTree(R.part(q).v).query(line)[0] for q in sis])
    mine = np.isin(near.argmin(0), [sis.index(q) for q in pairs[pid]])
    return off(line[mine], p.v) - 0.0030 if mine.any() else None


def patch(R, pid, k):
    keys, share = R.patches(pid)
    return of_shares(share, keys.index(k), 0.0015)


def segment(R, pid, which):
    if which == 'medial':                                                        # S VII on the left: the mediastinal side of the anteromedial patch
        return both(patch(R, pid, 3), lung_surface(R, pid, 'M'))
    f = patch(R, pid, int(which))
    if pid == LI and which == '3':
        f = both(f, -lung_surface(R, pid, 'M'))
    return f


def hilum(R, pid):
    p = R.part(pid); f = patch(R, pid, 0)
    return both(f, ligament_top(R, pid) - p.v[:, 1])


def pulmonary_ligament(R, pid):
    p = R.part(pid); f = patch(R, pid, 0)
    return both(f, p.v[:, 1] - ligament_top(R, pid))


def ligament_top(R, pid):
    """the height where the racket-shaped hilum patch narrows into its handle: below the inferior pulmonary vein"""
    right = pid in (RS, RM, RI)
    ends = R.curves['Right inferior pulmonary vein' if right else 'Left inferior pulmonary vein']
    return min(l[:, 1].min() for l in ends) - 0.006


def pressed(R, pid, name):
    """the hollow a neighbour leaves in a lobe: where the lobe comes as near to it as anywhere, and a little further (the lobes keep
    off thin and deep neighbours by the smooth walls of their room, so the nearest is not the same for each)"""
    p = R.part(pid)
    v, f = R.neighbour(name)
    d = R.kept(('pressed', pid, name), lambda: sdf.distance(v, f)(p.v))
    if d.min() > PRESSED_FAR:
        return None
    f = both(p.even(d, 0.0015) - max(PRESSED.get((pid, name), PRESSED.get(name, 0.0040)), d.min() + 0.0025), -lung_surface(R, pid, 'F'), -lung_surface(R, pid, 'W'))
    return tidy(p, f, 0.00005)


PRESSED = {'pericardium': 0.0035, 'oesophagus': 0.0045, (LS, 'brachiocephalic vein'): 0.0110}
PRESSED_FAR = 0.0080


def front_line(R, pid):
    """the front border from the lung's highest point down, as points"""
    p = R.part(pid); top = p.v[p.v[:, 1].argmax()]
    line = R.border(pid, 'W', 'M')
    ahead = p.v[:, 2].mean() if pid == RM else np.interp(line[:, 1], [top[1] - 0.060, top[1] - 0.004], [p.v[:, 2].mean(), top[2] + 0.004])
    line = line[line[:, 2] > ahead]
    return line[np.argsort(-line[:, 1])]


def notch_ends(R):
    """the cardiac notch on the left lung's front border: its upper corner (where the border stands nearest the midline), its
    deepest point, and the tip of the lingula under it"""
    def make():
        line = front_line(R, LS)
        top = line[line[:, 0].argmin()]
        below = line[line[:, 1] < top[1]]; deep = below[below[:, 0].argmax()]
        low = line[line[:, 1] < deep[1]]
        return top, deep, low[low[:, 0].argmin()]
    return R.kept('notch ends', make)


def cardiac_notch(R, pid):
    line = front_line(R, pid); top, deep, tip = notch_ends(R)
    m = (line[:, 1] < top[1]) & (line[:, 1] > tip[1]) & (line[:, 0] > top[0] + 0.15 * (deep[0] - top[0]))
    return off(line[m], R.part(pid).v) - 0.0045


def lingula(R, pid):
    p = R.part(pid)
    return p.way(int(p.tree.query(notch_ends(R)[2])[1])) - 0.024


# ---- pleura
SHEET = 0.0045               # this far from the lung the sac is a recess: its two walls lie on each other


def inward(room, key, P, step=0.001):
    """the direction away from one of the smooth walls of the lungs' room"""
    return unit(np.stack([room.at(key, P + step * e) - room.at(key, P - step * e) for e in np.eye(3)], 1))


def pleura_surface(R, pid, key):
    return both(R.surfaces(pid)[1][key], 0.0002 - cupula(R, pid))


def cupula(R, pid):
    return lung_apex(R, pid)


def beyond_lung(R, pid):
    return np.min([R.gap(pid, q) for q in LOBES_OF[pid]], axis=0)


def costodiaphragmatic_recess(R, pid):
    p = R.part(pid); lobes = [R.part(q) for q in LOBES_OF[pid]]
    low = np.concatenate([q.v[R.surfaces(q.id)[0] == 'D'] for q in lobes])
    top = low[:, 1].max()
    return both(SHEET - p.even(beyond_lung(R, pid), 0.006), p.v[:, 1] - top, front_of_recess(R, pid))


def front_of_recess(R, pid):
    p = R.part(pid); w, d = R.room.at('W', p.v), R.room.at('D', p.v)
    return p.even(np.maximum(w, d), 0.004) - 0.010


def costomediastinal_recess(R, pid):
    """along the front border of the sac, where the costal pleura turns into the mediastinal pleura behind the sternum: a band on both sides
    of that border, from the sternal angle down to the costodiaphragmatic recess, and what the sac has beyond the lung beside it (the left
    lung's cardiac notch)"""
    p = R.part(pid); w, m = R.room.at('W', p.v), R.room.at('M', p.v)
    line = R.border(pid, 'W', 'M'); line = line[line[:, 2] > np.median(p.v[:, 2]) + 0.02]
    line = line[upright(line, 0.5)]                                              # (the front border itself: not where the line turns back at its upper end)
    f = off(line, p.v) - 0.007
    if pid.endswith('_l'):                                                       # (the left lung's cardiac notch: the sac has no lung there)
        f = np.minimum(f, both(SHEET - p.even(beyond_lung(R, pid), 0.003), p.even(np.maximum(w, m), 0.003) - 0.008, off(line, p.v) - 0.025))
    return both(f, p.v[:, 1] - sternal_angle(R), 0.0004 - costodiaphragmatic_recess(R, pid))


def sternal_angle(R):
    """the height where the manubrium meets the body of the sternum"""
    def make():
        import trimesh
        g = trimesh.load(os.path.join(ROOT, 'models/thorax/thorax_full.glb'), process=False).geometry
        return (np.asarray(g['manubrium'].vertices)[:, 1].min() + np.asarray(g['sternum_body'].vertices)[:, 1].max()) / 2
    return R.kept('sternal angle', make)


# ---- oesophagus, thymus
def constriction(R, pid, which):
    p = R.part(pid)
    if which == 'cricoid':
        return p.v[:, 1].max() - 0.010 - p.v[:, 1]
    heights = np.arange(1.20, 1.26, 0.002) if which == 'hiatus' else np.arange(1.33, 1.41, 0.002)
    mid = np.array([[*p.v[np.abs(p.v[:, 1] - y) < 0.004].mean(0)] for y in heights])
    if which == 'hiatus':                                                        # (where the diaphragm's opening closes nearest round it)
        import trimesh
        g = trimesh.load(os.path.join(ROOT, 'models/thorax_muscles/muscles_full.glb'), process=False).geometry['muscle.diaphragm']
        y = mid[sdf.distance(g.vertices, g.faces)(mid).argmin(), 1]
        return np.abs(p.v[:, 1] - y) - 0.007
    l = dense(R.curves['Aortic arch'][0])                                        # (from where the left main bronchus crosses it up to the arch)
    d = (np.linalg.norm(mid[:, None] - l[None, :, :3], axis=2) - l[None, :, 3] / 2).min(1)
    hi = mid[d < d.min() + 0.001, 1].mean()
    lo = p.v[R.gap(pid, 'organ.left_main_bronchus').argmin(), 1]
    return both(lo - 0.005 - p.v[:, 1], p.v[:, 1] - hi - 0.005)


def thymus(R, pid, which):
    p = R.part(pid); d = np.load(os.path.join(WORK, 'thymus.npz'))
    g = {k: sdf.distance(d[k + '__v'], d[k + '__f'])(p.v) for k in {n[:-3] for n in d.files if n.endswith('__v')}}
    mine, other = ('thymus_r', 'thymus_l') if which == 'right' else ('thymus_l', 'thymus_r')
    return p.edge(g[mine] < g[other], 0.0015)


RULES = {n: globals()[n] for n in (
    'heart_surface', 'heart_apex', 'apical_notch', 'interventricular_sulcus', 'coronary_sulcus', 'interatrial_sulcus', 'auricle', 'sulcus_terminalis', 'opening',
    'conus', 'root', 'inlet', 'leaflet', 'cords', 'cusp', 'nodules', 'pericardium_outside', 'transverse_sinus', 'oblique_sinus', 'rings', 'between_rings', 'membranous_wall',
    'carina', 'bronchus', 'lung_surface', 'lung_apex', 'lung_border', 'fissure', 'segment', 'hilum', 'pulmonary_ligament', 'pressed', 'cardiac_notch', 'lingula',
    'pleura_surface', 'cupula', 'costodiaphragmatic_recess', 'costomediastinal_recess', 'constriction', 'thymus')}


# ------------------------------------------------------------------------------------------------ storing
def covered(v, f, field):
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    return float((a * (field[f] < 0).mean(1)).sum())


def levels(p, field, R=None, rule=None):
    """the field on every level's own points; on the light ones widened until it covers as much as on the detailed one"""
    if rule in ON_RINGS:
        return {lv: on_rings(R, p, rule, lv) for lv in SL.LEVELS}
    out = {'full': field[p.corner]}
    want = covered(p.v, p.f, field)
    for lv in SL.LEVELS[1:]:
        m = SL.meshes(p.rid, lv)[p.id]; g = carried(p, m, field)
        for wider in np.arange(0, 0.0061, 0.0005):
            if covered(m['v'], m['f'], g - wider) >= 0.8 * want:
                break
        out[lv] = g - wider
    return out


def scaled(p, by_level):
    """the fields as SL.store takes them: it keeps a value up to 1 mm from the border, which on a triangle longer than that pulls the
    border to the middle of its edge; only the ratio of the values counts, so they are shared out over the mesh's own edge length"""
    out = {}
    for lv, f in by_level.items():
        m = SL.meshes(p.rid, lv)[p.id]
        d = np.linalg.norm(m['v'][m['f'][:, 0]] - m['v'][m['f'][:, 1]], axis=1)
        out[lv] = f / np.clip(np.quantile(d, 0.9) / MM, 1, 8)
    return out


def fields(R, place, only=None, trial=False):
    """every row's field on each of its parts: [(row, part, field), ...]"""
    out = []
    for row in ROWS[place]:
        if only and only not in row[0]:
            continue
        cid, parts, rule = row[0], row[1], row[8]
        name, _, arg = rule.partition(':')
        for pid in ([parts] if isinstance(parts, str) else parts):
            try:
                f = RULES[name](R, pid, arg) if arg else RULES[name](R, pid)
            except Exception as e:
                if not trial:
                    raise
                log('!!', cid, pid, repr(e)); continue
            if f is None or not (f < 0).any():
                log('--', cid, pid, 'nothing there')
                continue
            p = R.part(pid); f = p.welded(on_rings(R, p, name)) if name in ON_RINGS and p.packed else evened(p, f, name)
            out.append((row, R.part(pid), f))
            log(cid, pid, round(covered(R.part(pid).v, R.part(pid).f, f) * 1e6, 1), 'mm2')
    return out


APART, NEAR = 25 * MM, 14 * MM


def lab(rgb):
    """red, green, blue (0 to 255) as Lab numbers, whose distances follow the eye"""
    x = np.atleast_2d(np.asarray(rgb, float)) / 255
    x = np.where(x > 0.04045, ((x + 0.055) / 1.055) ** 2.4, x / 12.92)
    x = x @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / (0.9505, 1, 1.089)
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def colours(found, palette, own):
    """a colour number for every area. An item that lies on several parts has one colour on them all, as everywhere in the app (the joints
    on the bones). Areas within NEAR of each other differ as clearly as can be, none is much like its part's own colour (own: {part:
    '#rrggbb'}), and one colour comes twice on a part only when there are not enough, and then more than APART away (the page has twelve
    colours, a lobe of the lung up to eighteen areas)"""
    tone = lambda c: lab([int(c[i:i + 2], 16) for i in (1, 3, 5)])               # noqa: E731
    P = np.vstack([tone(c) for c in palette]); m = len(P); unlike = np.linalg.norm(P[:, None] - P[None], axis=2)
    like = np.maximum(0, 75 - unlike) + np.where(unlike == 0, 60, 0)
    cards = list(dict.fromkeys(row[0] for row, *_ in found)); whose = [cards.index(row[0]) for row, *_ in found]; n = len(cards)
    alone, W = np.zeros((n, m)), np.zeros((n, n, m, m)); trees = [cKDTree(p.v[f < 0]) for _, p, f in found]
    for i, (_, p, _) in enumerate(found):
        wall = np.linalg.norm(P - tone(own[p.id]), axis=1); alone[whose[i]] += np.where(wall < 32, 500, np.maximum(0, 60 - wall))
        for j in range(i):
            a, b = whose[i], whose[j]
            if a == b:
                continue
            d = trees[j].query(trees[i].data[::max(len(trees[i].data) // 400, 1)])[0].min(); same = p.id == found[j][1].id
            w = like * max(0, 1 - d / NEAR) + np.eye(m) * ((270 if d < APART else 70 * APART / d) if same else 3); W[a, b] += w; W[b, a] += w.T
    best, rng, e = None, np.random.default_rng(3), np.arange(n)
    for _ in range(40):                                                          # (single changes and swaps until nothing gets better, from 40 beginnings)
        c = rng.integers(0, m, n)
        while True:
            S = alone + W[e[:, None], e[None], :, c[None]].sum(1)                 # (what each colour would cost each card, the others as they are)
            now = S[e, c]; one = S - now[:, None]; i, k = np.unravel_index(one.argmin(), one.shape)
            ci, cj = c[:, None], c[None]; ei, ej = e[:, None], e[None]
            two = S[ei, cj] + S[ej, ci] - W[ei, ej, cj, cj] - W[ei, ej, ci, ci] + W[ei, ej, cj, ci] - now[:, None] - now[None] + W[ei, ej, ci, cj]; np.fill_diagonal(two, 0)
            a, b = np.unravel_index(two.argmin(), two.shape)
            if min(one[i, k], two[a, b]) > -1e-6:
                break
            if one[i, k] <= two[a, b]:
                c[i] = k
            else:
                c[a], c[b] = c[b], c[a]
        cost = alone[e, c].sum() + W[e[:, None], e[None], c[:, None], c[None]].sum() / 2
        if best is None or cost < best[0] - 1e-6:
            best = cost, c.copy()
    return [int(best[1][k]) for k in whose]


# What stands round a landmark when it is looked at: the rest of its organ (the page takes the other organs away when they lie
# over it, js/feat_landmarks.js organOf)
BRONCHI = tuple(dict.fromkeys(r[1] for r in ROWS['thorax'] if 'bronchus' in r[1]))
ORGANS = ((RA, LA, RV, LV), (TV, MV, PV, AV), (RS, RM, RI), (LS, LI), BRONCHI)
WAYS = unit(np.array([w for w in np.ndindex(3, 3, 3) if w != (1, 1, 1)], dtype=float) - 1)
STRAIGHT = 1.2                                       # front, back, the sides, above and below count this much more: the views of the books


def seen_from(R, p, field):
    """(point, direction) for the record of a painted place. The page looks at a landmark along the record's direction and writes its
    name at the record's point: the direction is the one of WAYS from which most of the paint shows with the rest of the organ in
    place (when none shows a fair part of it, with the part alone), the point the middle of what shows from there"""
    import trimesh
    inside = (field[p.f] < 0).all(1) if (field[p.f] < 0).all(1).any() else (field[p.f] < 0).any(1)
    a, b, c = (p.v[p.f[inside, k]] for k in range(3))
    n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1) / 2; mid = (a + b + c) / 3
    ok = area > 0; n, area, mid = n[ok] / (2 * area[ok, None]), area[ok], mid[ok]
    if len(mid) > 900:                                                                          # (evenly over the area, always the same ones)
        i = np.searchsorted(np.cumsum(area) / area.sum(), (np.arange(900) + 0.5) / 900)
        n, mid, area = n[i], mid[i], np.full(len(i), area.sum() / len(i))
    company = next((o for o in ORGANS if p.id in o), (p.id,))

    def shown(parts):
        def make():
            vs, fs, k = [], [], 0
            for q in parts:
                vs.append(R.part(q).v); fs.append(R.part(q).f + k); k += len(vs[-1])
            return trimesh.Trimesh(np.concatenate(vs), np.concatenate(fs), process=False)
        mesh = R.kept(('company', parts), make)
        faces = np.clip(n @ WAYS.T, 0, None)
        i, w = np.nonzero(faces > 0.05)
        free = np.zeros(faces.shape, bool)
        free[i, w] = ~mesh.ray.intersects_any(mid[i] + 0.0003 * n[i], WAYS[w])
        return free, (faces * free * area[:, None]).sum(0)
    free, much = shown(company)
    alone, most = shown((p.id,)) if company != (p.id,) else (free, much)
    if much.max() < 0.3 * most.max():
        free, much = alone, most
    w = int((much * np.where(np.abs(WAYS).max(1) > 0.99, STRAIGHT, 1)).argmax()); d = WAYS[w]
    m = free[:, w]
    if not m.any():
        return None
    middle = np.average(mid[m], axis=0, weights=area[m]); off_ = mid[m] - middle; off_ -= np.outer(off_ @ d, d)
    return mid[m][np.linalg.norm(off_, axis=1).argmin()], d


def main(place, only=None, dump=None):
    R = Round()
    found = fields(R, place, only, trial=bool(only or dump))
    if dump:
        rings = {f'{row[0]}@{p.id}@{lv}': on_rings(R, p, row[8], lv).astype(np.float32) for row, p, f in found if row[8] in ON_RINGS and p.packed for lv in SL.LEVELS}      # (these on every level, as they are)
        np.savez_compressed(dump, **{f'{row[0]}@{p.id}': f[p.corner].astype(np.float32) for row, p, f in found}, **rings)
    if only or dump:
        return
    own = {q['id']: q['natural'] for rid in members_at(place) for q in SL.read(SL.REG[rid]['manifest'])['parts'] if q.get('natural')}
    found = [(*x, colour) for x, colour in zip(found, colours(found, SL.read('models/thorax/landmark_regions.json')['palette'], own))]
    for row, *_ in found:                                                        # (a landmark is one member's own)
        if len({MEMBER[q] for q in ([row[1]] if isinstance(row[1], str) else row[1])}) != 1:
            raise SystemExit(f'{row[0]}: its parts belong to several body systems')
    for rid in members_at(place):
        write_member(R, rid, [x for x in found if x[1].rid == rid], place)


def write_member(R, rid, found, place):
    """one member's landmarks, their areas and their cards"""
    reg = SL.REG[rid]; folder = os.path.dirname(reg['manifest']); man = SL.read(reg['manifest'])
    Cf = SL.read(f'content/{rid}/cards.json'); Cf['cards'] = [c for c in Cf['cards'] if c.get('source') != TAG]
    own = {c['id']: c for c in Cf['cards']}
    facts = SL.read(f'content/{rid}/facts.json')['facts']                         # (their lines: landmark_facts.py)
    L = SL.read(os.path.join(folder, 'landmarks.json')); G = SL.read(os.path.join(folder, 'landmark_regions.json'))
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    G['marks'] = {}
    cards = {}
    for row, p, f, colour in found:
        cid, parts, vi, alt, en, en_alt, la, depth, rule, opt = row
        mark, pn = SL.store(rid, p.id, scaled(p, levels(p, f, R, rule)), colour)
        if mark is None:
            raise SystemExit(f'{cid} on {p.id}: empty on a level')
        pn = seen_from(R, p, f) or pn
        mark['a'] = [[*SL.r5(pn[0]), *[round(float(x), 3) for x in pn[1]]]]
        if opt.get('zone'):
            mark['k'], mark['z'] = 0, 0.2
        several = not isinstance(parts, str)
        first = not any(l['card'] == cid for l in L['landmarks'])
        lid = cid if not several or (opt.get('pair') and first) else f'{cid}@{p.id}'
        G['marks'][lid] = mark
        L['landmarks'].append({'id': lid, 'card': cid, 'part': p.id, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                               'p': SL.r5(pn[0]), 'n': [round(float(x), 3) for x in pn[1]], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
        if cid not in cards:
            fs = [x for x in facts if x['about'] == cid]
            entity = p.id[:-2] if opt.get('pair') else p.id
            card = {'id': cid, 'type': 'landmark', 'part': entity, 'kind': 'area', 'depth': depth, 'regions': own[entity].get('regions') or [],
                    'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': False},
                    'text': {'core': [SL.said(x) for x in fs], 'extra': []}, 'facts': [x['id'] for x in fs], 'source': TAG}
            if several and not opt.get('pair'):
                card['whole'], card['frame'] = True, 'own'
            if opt.get('contains'):
                card['contains'] = opt['contains']
            cards[cid] = card
    Cf['cards'] += list(cards.values())
    SL.write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    SL.write(G, os.path.join(folder, 'landmark_regions.json'))
    if place == 'neck':                                                          # (the skull reads one regions file per level; its layers' members too)
        for lv in SL.LEVELS:
            SL.write(dict(G, level=lv), os.path.join(folder, f'landmark_regions_{lv}.json'))
    SL.write(Cf, f'content/{rid}/cards.json')
    man['landmarks']['count'] = len(L['landmarks'])
    SL.write_pretty(man, reg['manifest'])
    bare = [q['id'] for q in man['parts'] if not any(l['part'] == q['id'] for l in L['landmarks'])]
    log(rid, len(cards), 'cards,', len(L['landmarks']), 'marks; parts without one:', bare or 'none')


if __name__ == '__main__':
    A = sys.argv[1:]
    opt = {k: A[A.index(k) + 1] for k in ('--only', '--dump') if k in A}
    main(A[0], opt.get('--only'), opt.get('--dump'))
