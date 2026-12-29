"""The landmarks of the belly's organs ("Mốc" tab), painted on the finished models; nothing card-only.

landmark_data.py says which landmarks there are; the rule that finds each one is here, under the name of its card (the card's
id without "organ."). The engine, the storing and the cards are those of the chest's organs (tools/organs/landmarks.py):
a field in metres, below 0 inside, worked out on the detailed model and carried to the lighter ones.

How a place is found, never by a free hand:
  tubes      stomach, duodenum, colon, rectum, bile ducts: by the way along their middle line (lines.json) and round it
  sheets     peritoneum: by the lines they were built between (their roots and the organs they reach)
  glands     by the neighbour that lies against them (spleen, liver), by their own edges (borders) and by the lines of the
             ligaments and fissures that part their lobes

Run: /tmp/bvenv/bin/python tools/organs/belly/landmarks.py abdomen|pelvis [--only text] [--dump out.npz]"""
import sys, os, json, importlib.util
import numpy as np
import igl

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
sys.path.insert(0, UP)
import landmarks as E  # noqa: E402  (tools/organs/landmarks.py: the engine; its own tables stay as they are)
from landmarks import SL, MM, both, either, off, dense, arc, unit  # noqa: E402,F401
from scipy.spatial import cKDTree  # noqa: E402
from scipy import ndimage, sparse  # noqa: E402
from scipy.sparse import csgraph  # noqa: E402
from scipy.sparse.linalg import splu  # noqa: E402


def _own(name):
    """a module of this folder, under its own name, beside the chest's module of the same name"""
    spec = importlib.util.spec_from_file_location('belly_' + name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


chest = {n: sys.modules.get(n) for n in ('pieces', 'refs')}
PIECES_ = sys.modules['pieces'] = _own('pieces'); sys.modules['refs'] = _own('refs'); DATA = _own('landmark_data')
for _n, _m in chest.items():
    if _m is not None:
        sys.modules[_n] = _m
    else:
        del sys.modules[_n]

E.TAG = TAG = 'made by tools/organs/belly/landmarks.py'
E.ROWS, E.MEMBER, E.members_at = DATA.ROWS, {p[0]: p[1] for p in PIECES_.PIECES}, PIECES_.members_at
SL.said = lambda f: {**f['text'], **({'langs': f['langs']} if f.get('langs') else {}), 'facts_in_text': [f['id']]}      # (a fact of one language)
WORK = os.environ.get('BELLY_WORK', '/tmp/belly_build')                          # (the shapes the parts were built from: build_raw.py)
LINES = json.load(open(os.path.join(HERE, 'lines.json')))['lines']
O = 'organ.'
RULES = E.RULES = {}


def rule(name):
    def put(f):
        RULES[name] = f; return f
    return put


def line(name, cols=3):
    """a line of lines.json in metres, sampled finely"""
    return dense(np.asarray(LINES[name], float)[:, :cols] * MM)


def at(*xyz):
    return np.asarray(xyz, float) * MM


# ------------------------------------------------------------------------------------------------ along a tube
class Tube:
    """where each point of a part lies along a middle line: s (the way along it, metres) and the frame there"""

    def __init__(self, v, mid, smooth=0.004, n=None):
        self.mid = m = dense(mid, 0.001); self.along = arc(m); k = max(1, int(smooth / 0.001))
        t = np.gradient(ndimage.gaussian_filter1d(m, k, axis=0, mode='nearest'), axis=0); self.t = unit(t)
        d, i = cKDTree(m).query(v, k=1)
        if n is not None:                                                        # (a wall point belongs to the piece of the line it faces away from)
            d2, i2 = cKDTree(m).query(v, k=min(60, len(m)))
            away = v[:, None] - m[i2]; way = np.einsum('ijk,ik->ij', away, n) / np.maximum(d2, 1e-9)
            cost = d2 + 0.010 * (1 - way); i = i2[np.arange(len(v)), cost.argmin(1)]
        self.i, self.s = i, self.along[i] + np.einsum('ij,ij->i', v - m[i], self.t[i]).clip(-0.003, 0.003)
        self.r = np.linalg.norm(v - m[i], axis=1)

    @property
    def length(self):
        return self.along[-1]

    def of(self, p):
        """the way along the line of the point nearest to p"""
        return float(self.along[np.linalg.norm(self.mid - p, axis=1).argmin()])


def span(s, a, b):
    """inside between a and b along s"""
    return np.maximum(a - s, s - b)


def plane(v, point, normal):
    """metres on the side the normal points to (below 0 on the other)"""
    n = np.asarray(normal, float); return (v - np.asarray(point, float)) @ (n / np.linalg.norm(n))


# ------------------------------------------------------------------------------------------------ fields spread over a surface
def _stiff(p):
    """the surface's cotangent weights (Laplace)"""
    if not hasattr(p, '_L'):
        n = len(p.v); w = np.zeros((3, len(p.f)))
        for k in range(3):
            i, j, o = p.f[:, (k + 1) % 3], p.f[:, (k + 2) % 3], p.f[:, k]
            a, b = p.v[i] - p.v[o], p.v[j] - p.v[o]
            w[k] = np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(np.cross(a, b), axis=1), 1e-14), 0.02, 20) / 2
        i = np.concatenate([p.f[:, (k + 1) % 3] for k in range(3)]); j = np.concatenate([p.f[:, (k + 2) % 3] for k in range(3)]); w = w.reshape(-1)
        W = sparse.coo_matrix((np.concatenate([w, w]), (np.concatenate([i, j]), np.concatenate([j, i]))), shape=(n, n)).tocsr()
        p._L = (sparse.diags(np.asarray(W.sum(1)).ravel()) - W).tocsr()
    return p._L


def spread(p, fixed, value):
    """the smoothest field over the surface that has `value` at the points `fixed` (a mask)"""
    L = _stiff(p); free = ~fixed; x = np.where(fixed, value, 0.0)
    A = L[free][:, free] + 1e-9 * sparse.identity(int(free.sum())); x[free] = splu(A.tocsc()).solve(-L[free][:, fixed] @ x[fixed]); return x


def across(p, loop, reach=0.007):
    """the signed way from a closed line on the surface: below 0 on its left as it is walked, seen from outside; far from the line spread smoothly"""
    q = dense(np.vstack([loop, loop[:1]]), 0.001); t = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)); n = p.n[p.tree.query(q)[1]]
    d, i = cKDTree(q).query(p.v); b = unit(np.cross(t, n)); s = np.einsum('ij,ij->i', p.v - q[i], b[i]); near = d < reach
    return spread(p, near, np.sign(s) * np.minimum(np.abs(s), d))


def on(p, pts):
    """points moved on to the surface (its nearest corner)"""
    return p.v[p.tree.query(np.atleast_2d(pts))[1]]


def walk(p, *through, near=None, pull=0.0):
    """the shortest way over the surface through the given points (indices or places), as points; near: a line it is drawn to"""
    ids = [int(x) if np.ndim(x) == 0 else int(p.tree.query(np.asarray(x, float))[1]) for x in through]; G = p.graph
    if near is not None:
        c = G.tocoo(); g = off(near, p.v); w = c.data * (1 + pull * (g[c.row] + g[c.col]) / 2 / 0.010); G = sparse.coo_matrix((w, (c.row, c.col)), shape=G.shape).tocsr()
    out = []
    for a, b in zip(ids[:-1], ids[1:]):
        _, back = csgraph.dijkstra(G, directed=False, indices=a, return_predecessors=True); k = b; one = [b]
        while k != a and k >= 0:
            k = int(back[k]); one.append(k)
        out += one[::-1] if not out else one[::-1][1:]
    return p.v[out]


def soft(P, k=3, closed=False):
    """a line of points, its corners rounded"""
    return ndimage.gaussian_filter1d(np.asarray(P, float), k, axis=0, mode='wrap' if closed else 'nearest')


def by_length(p, h, n=60):
    """a field from 0 to 1 along a tube as the way along its middle line in metres, and that line"""
    hs = np.linspace(0.01, 0.99, n); mid = []
    for x in hs:
        q = p.level(h - x); mid.append(q.mean(0) if len(q) else mid[-1])
    mid = soft(mid, 1.5); a = arc(mid); return np.interp(h, hs, a), mid


# ================================================================================================ the stomach
STOMACH = O + 'stomach'
CARDIA, PYLORUS = at(5.5, 1214.2, 10.5), at(-20.5, 1134.7, 54.1)
PYLORUS_WAY = np.array([-.76, .29, -.58])


class Stomach:
    def __init__(self, R):
        p = self.p = R.part(STOMACH); v = p.v
        self.top = (np.abs(v[:, 1] - CARDIA[1]) < 0.0008) & (np.linalg.norm(v - CARDIA, axis=1) < 0.016) & (v[:, 0] < 0.0145)                       # (the cut ends, closed by a lid)
        self.end = (np.abs(plane(v, PYLORUS, PYLORUS_WAY)) < 0.0012) & (np.linalg.norm(v - PYLORUS, axis=1) < 0.020)
        h = self.h = spread(p, self.top | self.end, np.where(self.end, 1.0, 0.0))
        # the two curvatures: the lines the omenta were built from, the greater one between them along the left border of the body
        les = line('lesser_omentum_stomach'); les = les[np.argsort(-les[:, 1])] if les[0, 1] < les[-1, 1] else les
        rim = v[self.top]; right = rim[rim[:, 0].argmin()]
        up = v[self.end][np.argmax(v[self.end] @ [0, 1, 0])]; low = v[self.end][np.argmin(v[self.end] @ [0, 1, 0])]
        self.lesser = on(p, soft(walk(p, right, near=les, *[up], pull=8.0), 2))
        phr, gc = line('gastrophrenic_stomach'), np.array([(102, 1143, 55), (92, 1136, 60), (82, 1129, 66), (72, 1123, 72), (62, 1119, 84), (49, 1115, 88), (35, 1113, 88), (23, 1112, 85), (6, 1114, 84),
                                                           (-1, 1114.5, 82), (-7, 1120, 68), (-13, 1124.5, 60), (-23, 1127, 50)]) * MM
        phr = phr if phr[0, 0] < phr[-1, 0] else phr[::-1]; side = []; left = at(14.5, 1212.6, 12)          # (the bottom of the notch beside the gullet)
        for y in np.arange(1.216, 1.150, -0.006):                                                          # (the left border, seen from in front)
            m = np.abs(v[:, 1] - y) < 0.004; w = v[m]; k = w[:, 0] > w[:, 0].max() - 0.0015; side.append(w[k].mean(0))
        side = soft(side, 2); self.notch = left
        great = np.vstack([left[None], phr[8:-4], side, gc, low[None]])
        self.greater = on(p, soft(dense(great, 0.002), 3))
        self.round = np.vstack([self.lesser, self.greater[::-1]])                                          # (from the cardia down the lesser, back up the greater one)
        self.front = across(p, self.round)
        self.s, self.mid = by_length(p, h)                                                                 # the way along the stomach, metres
        self.end_s = self.s.max()
        # body and pyloric part meet in the plane from the notch of the lesser curvature to the left end of the bulge opposite on the greater one (Gray)
        self.turn, bulge = at(30.5, 1168, 53), at(66, 1121, 79); a = unit(bulge - self.turn)
        i = np.linalg.norm(self.mid - (self.turn + bulge) / 2, axis=1).argmin(); t = unit(self.mid[i + 2] - self.mid[i - 2])
        n = unit(t - (t @ a) * a); self.before = np.where(self.s < 0.075, 0.03, -plane(v, self.turn, n))   # (metres before that plane, along the stomach)


def stomach(R):
    return R.kept('stomach', lambda: Stomach(R))


@rule('stomach.anterior_wall')
def _(R, pid):
    return stomach(R).front


@rule('stomach.posterior_wall')
def _(R, pid):
    return -stomach(R).front


@rule('stomach.lesser_curvature')
def _(R, pid):
    return off(dense(stomach(R).lesser), R.part(pid).v) - 0.0045


@rule('stomach.greater_curvature')
def _(R, pid):
    return off(dense(stomach(R).greater), R.part(pid).v) - 0.0045


@rule('stomach.cardia')                                                          # round the orifice, up to the notch
def _(R, pid):
    S = stomach(R); return both(S.p.way(S.top) - 0.016, S.p.v[:, 1] - S.notch[1] + 0.0005)


@rule('stomach.cardiac_orifice')                                                 # the ring in which gullet and stomach meet
def _(R, pid):
    p = R.part(pid); S = stomach(R); return off(S.p.v[S.top], p.v) - 0.0032


@rule('stomach.cardiac_notch')
def _(R, pid):
    S = stomach(R); return off(S.notch, S.p.v) - 0.0075


@rule('stomach.fundus')                                                          # above the level of the cardiac orifice
def _(R, pid):
    S = stomach(R); return both(S.notch[1] + 0.0005 - S.p.v[:, 1], S.notch[0] - 0.002 - S.p.v[:, 0])


@rule('stomach.body')                                                            # from there to the angular notch
def _(R, pid):
    S = stomach(R); return both(S.p.v[:, 1] - S.notch[1] - 0.0005, -S.before, 0.016 - S.p.way(S.top))


@rule('stomach.angular_notch')
def _(R, pid):
    S = stomach(R); return off(S.turn, S.p.v) - 0.0085


@rule('stomach.pyloric_part')
def _(R, pid):
    S = stomach(R); return S.before


CANAL, RING = 0.027, 0.008                                                       # (the canal is 2 to 3 cm long; the pylorus: its end)


@rule('stomach.pyloric_antrum')
def _(R, pid):
    S = stomach(R); return both(S.before, S.s - (S.end_s - CANAL))


@rule('stomach.pyloric_canal')
def _(R, pid):
    S = stomach(R); return span(S.s, S.end_s - CANAL, S.end_s - RING)


@rule('stomach.pylorus')
def _(R, pid):
    S = stomach(R); return S.end_s - RING - S.s


# ================================================================================================ the duodenum
DUODENUM = O + 'duodenum'
FLEXURE = at(42, 1094.2, 40.3)                                                   # (duodenum and jejunum meet here)


def tube(R, pid, name):
    """the part's place along a middle line of lines.json"""
    return R.kept(('tube', pid, name), lambda: Tube(R.part(pid).v, line(name), n=R.part(pid).n))


def bend(T, a, b):
    """the middle of a bend: where the middle line has turned by half between the two ways along it"""
    k = (T.along >= T.of(at(*a))) & (T.along <= T.of(at(*b))); t = T.t[k]; turn = np.degrees(np.arccos(np.clip(t @ t[0], -1, 1))); end = turn[-1]
    return float(T.along[k][np.argmax(turn > end / 2)])


def duodenum(R):
    def make():
        T = tube(R, DUODENUM, 'duodenum')
        return T, bend(T, (-32, 1138, 35), (-56, 1106, 20)), bend(T, (-55, 1088, 26), (-14, 1062, 52)), T.of(at(16, 1076, 50))
    return R.kept('duodenum', make)


@rule('duodenum.superior_part')
def _(R, pid):
    T, a, b, c = duodenum(R); return T.s - a


@rule('duodenum.cap')                                                            # the first 2 cm or so
def _(R, pid):
    return about_seam(R, pid, DUODENUM, STOMACH, 0.020, PYLORUS)


@rule('duodenum.descending_part')
def _(R, pid):
    T, a, b, c = duodenum(R); return span(T.s, a, b)


@rule('duodenum.horizontal_part')                                                # up to the left side of the aorta
def _(R, pid):
    T, a, b, c = duodenum(R); return span(T.s, b, c)


@rule('duodenum.ascending_part')
def _(R, pid):
    T, a, b, c = duodenum(R); return c - T.s


@rule('duodenum.superior_flexure')
def _(R, pid):
    T, a, b, c = duodenum(R); return np.abs(T.s - a) - 0.0085


@rule('duodenum.inferior_flexure')
def _(R, pid):
    T, a, b, c = duodenum(R); return np.abs(T.s - b) - 0.0085


def about_seam(R, pid, a, b, half, near, reach=0.0012):
    """within `half` of the place where two parts go over into each other, over the surface"""
    p = R.part(pid); start = (R.gap(pid, b if pid == a else a) < reach) & (np.linalg.norm(p.v - near, axis=1) < 0.035); return p.way(start) - half


@rule('duodenum.duodenojejunal_flexure')
def _(R, pid):
    return about_seam(R, pid, DUODENUM, O + 'jejunum', 0.011, FLEXURE)


# ================================================================================================ the large intestine
COLON = [O + n for n in ('caecum', 'ascending_colon', 'transverse_colon', 'descending_colon')]
BAND = 0.0036                                                                    # (half the width of a taenia)


def bands(R, pid, tail=''):
    """each point's distance from the nearest of the three bands"""
    v = R.part(pid).v; return R.kept(('bands', pid), lambda: np.min([off(line('band_' + k + tail), v) for k in ('free', 'omental', 'mesocolic')], axis=0))


def tags(R, pid):
    """below 0 on the fat tags of a colon: what stands out of the wall the tags were set on (WORK/bare), near a tag's line"""
    def make():
        n = pid.split('.')[1]; v = R.part(pid).v; d = np.load(os.path.join(WORK, 'bare', n + '.npz')); w, f = d['v'].astype(float) * MM, d['f'].astype(np.int64)
        out = igl.signed_distance(np.ascontiguousarray(v), w, f)[0]; near = np.min([off(dense(np.array(t['line']) * MM), v) - (t['wide'] / 2 + 5) * MM for t in LINES['fat_tags_' + n]], axis=0)
        return both(0.0009 - out, near)
    return R.kept(('tags', pid), make)


def tagged(pid):
    return 'fat_tags_' + pid.split('.')[1] in LINES


def taeniae(R, pid, tail=''):
    b = bands(R, pid, tail) - BAND; return both(b, 0.0002 - tags(R, pid)) if tagged(pid) else b


@rule('colon.taeniae')
def _(R, pid):
    return taeniae(R, pid)


@rule('colon.haustra')                                                           # the wall between the bands where it bulges out of the furrows
def _(R, pid):
    p = R.part(pid); flat = np.stack([p.even(p.v[:, k], 0.007) for k in range(3)], 1); out = ((p.v - flat) * p.n).sum(1)
    f = both(p.even(p.even(out, 0.012) - out, 0.001) - 0.0003, BAND + 0.0008 - bands(R, pid)); return both(f, 0.0006 - tags(R, pid)) if tagged(pid) else f


@rule('colon.omental_appendices')
def _(R, pid):
    return tags(R, pid)


@rule('colon.right_flexure')
def _(R, pid):
    return about_seam(R, pid, COLON[1], COLON[2], 0.018, at(-71, 1098, 38))


@rule('colon.left_flexure')
def _(R, pid):
    return about_seam(R, pid, COLON[2], COLON[3], 0.018, at(90, 1107, 17))


@rule('ileum.ileocaecal_junction')
def _(R, pid):
    c = at(-66.5, 964.2, 32.8); p = R.part(pid); near = np.linalg.norm(p.v - c, axis=1) < 0.030
    g = R.gap(pid, O + ('caecum' if 'ileum' in pid else 'ileum')); return p.way(near & (g < 0.0012)) - (0.010 if 'ileum' in pid else 0.008)


# ------------------------------------------------------------------------------------------------ the appendix
def appendix(R):
    return R.kept('appendix', lambda: (Tube(R.part(O + 'appendix').v, line('appendix')), dense(line('appendix'))))


def fold(R):
    """below 0 on the appendix's mesentery, above 0 on the appendix itself"""
    T, _ = appendix(R); return 0.0054 - T.r


@rule('appendix.base')
def _(R, pid):
    T, _ = appendix(R); return both(T.s - 0.009, -fold(R))


@rule('appendix.tip')
def _(R, pid):
    T, _ = appendix(R); return both(T.length - 0.010 - T.s, -fold(R))


@rule('appendix.mesoappendix')
def _(R, pid):
    return fold(R)


# ================================================================================================ the peritoneum
@rule('lesser_omentum.hepatoduodenal_ligament')                                  # from the porta hepatis to the duodenum: right of the pylorus
def _(R, pid):
    v = R.part(pid).v; low, top = at(-21, 1144, 59), at(-6, 1176, 44); a = unit(top - low); n = np.cross(a, [0, 0, 1.0]); return -plane(v, low, -n)


@rule('lesser_omentum.hepatogastric_ligament')
def _(R, pid):
    return -RULES['lesser_omentum.hepatoduodenal_ligament'](R, pid)


@rule('lesser_omentum.free_border')
def _(R, pid):
    return off(line('lesser_omentum_free'), R.part(pid).v) - 0.0045


def between_lines(a, b, n=40):
    """points of the sheet ruled between two lines"""
    A, B = (np.asarray(LINES[k], float)[:, :3] * MM for k in (a, b)); t = np.linspace(0, 1, 200)
    A, B = (np.stack([np.interp(t, np.linspace(0, 1, len(x)), x[:, k]) for k in range(3)], 1) for x in (A, B)); s = np.linspace(0, 1, n)[None, :, None]
    return (A[:, None] * (1 - s) + B[:, None] * s).reshape(-1, 3)


def omentum(R):
    """each point's distance from the fold to the spleen and from the one to the diaphragm"""
    v = R.part(O + 'greater_omentum').v
    return R.kept('omentum', lambda: (off(between_lines('gastrosplenic_stomach', 'gastrosplenic_spleen'), v), off(between_lines('gastrophrenic_stomach', 'gastrophrenic_diaphragm'), v)))


@rule('greater_omentum.gastrosplenic_ligament')
def _(R, pid):
    return omentum(R)[0] - 0.0030


@rule('greater_omentum.gastrophrenic_ligament')
def _(R, pid):
    return omentum(R)[1] - 0.0030


@rule('greater_omentum.gastrocolic_ligament')
def _(R, pid):
    a, b = omentum(R); return both(0.0030 - a, 0.0030 - b)


@rule('transverse_mesocolon.root')
def _(R, pid):
    return off(line('transverse_mesocolon_root'), R.part(pid).v) - 0.0045


@rule('mesentery.root')
def _(R, pid):
    return off(line('mesentery_root'), R.part(pid).v) - 0.0045


def mesentery(R):
    """how far each point of the mesentery is from the edge at the bowel, along the way of the arteries"""
    def make():
        X = np.asarray(LINES['mesentery_net'], float) * MM; nu, nt = X.shape[:2]; k = 6
        fu, ft = np.linspace(0, nu - 1, (nu - 1) * k + 1), np.linspace(0, nt - 1, (nt - 1) * 4 + 1)
        g = np.stack([ndimage.map_coordinates(X[..., c], np.meshgrid(fu, ft, indexing='ij'), order=1) for c in range(3)], -1)
        left = np.linalg.norm(np.diff(g, axis=1), axis=2)[:, ::-1].cumsum(1)[:, ::-1]; left = np.concatenate([left, np.zeros((len(g), 1))], 1)      # (metres to the bowel's middle line)
        i = cKDTree(g.reshape(-1, 3)).query(R.part(O + 'mesentery').v)[1]; u, w = i // g.shape[1], left.reshape(-1)[i]
        edge = np.full(len(g), np.inf); np.minimum.at(edge, u, w); edge = ndimage.minimum_filter1d(np.where(np.isfinite(edge), edge, 0.020), 15); edge = ndimage.gaussian_filter1d(edge, 6)
        return w - edge[u]
    return R.kept('mesentery', make)


@rule('mesentery.intestinal_border')
def _(R, pid):
    return mesentery(R) - 0.0040


def gutter(R, bowel, side, low, top):
    """the bottom of the groove beside the ascending or the descending colon: at each level the hindmost point of the lining beyond the bowel's widest place"""
    v, c, out = R.part(O + 'parietal_peritoneum').v, R.part(bowel).v, []
    for y in np.arange(low, top, 3) * MM:
        k = np.abs(c[:, 1] - y) < 0.002; w = v[(np.abs(v[:, 1] - y) < 0.003) & (side * v[:, 0] > np.quantile(side * c[k, 0], 0.97) - 0.004)]
        if len(w):
            out.append(w[w[:, 2].argmin()])
    return dense(soft(out, 1.5))


@rule('parietal_peritoneum.right_paracolic_gutter')
def _(R, pid):
    return off(gutter(R, COLON[1], -1, 988, 1080), R.part(pid).v) - 0.0145


@rule('parietal_peritoneum.left_paracolic_gutter')
def _(R, pid):
    return off(gutter(R, COLON[3], 1, 990, 1088), R.part(pid).v) - 0.0145


# ------------------------------------------------------------------------------------------------ what lies against a gland
def neighbour(R, name):
    """a neighbour's surface: a part of the app ("organ.stomach", "muscle.diaphragm@thorax_muscles") or a fitted organ the app does not
    have yet (WORK/around: kidneys, suprarenal glands, great vessels)"""
    def make():
        if '@' in name:
            q = E.Part(name.split('@')[0], rid=name.split('@')[1]); return q.v, q.f
        if name.startswith(O):
            q = R.part(name); return q.v, q.f
        d = np.load(os.path.join(WORK, 'around', name + '.npz')); return d['v'].astype(float) * MM, d['f'].astype(np.int64)
    return R.kept(('neighbour', name), make)


def away(R, pid, name):
    """each point's distance from a neighbour"""
    def make():
        v, f = neighbour(R, name); return np.sqrt(igl.point_mesh_squared_distance(np.ascontiguousarray(R.part(pid).v), np.ascontiguousarray(v), np.ascontiguousarray(f).astype(np.int64))[0])
    return R.kept(('away', pid, name), make)


def against(R, pid, groups, smooth=0.003):
    """{group: a field, below 0 where that group of neighbours lies nearest}, their borders evened out"""
    p = R.part(pid); D = {g: np.min([away(R, pid, n) for n in ns], axis=0) for g, ns in groups.items()}; M = np.array(list(D.values())); k = M.argmin(0)
    share = np.stack([p.even((k == i).astype(float), smooth) for i in range(len(D))], 1)
    return {g: (np.delete(share, i, 1).max(1) - share[:, i]) * smooth * 2 for i, g in enumerate(D)}


def largest(q, step):
    """the largest group of points that hang together, with steps of at most `step`"""
    T = cKDTree(q); i, j = T.query_pairs(step, output_type='ndarray').T; n, k = csgraph.connected_components(sparse.coo_matrix((np.ones(len(i)), (i, j)), shape=(len(q),) * 2), directed=False)
    return q[k == np.bincount(k).argmax()]


def border(p, a, b, half):
    """a band along the line in which two areas (fields) meet"""
    e = p.level(a); return off(e[cKDTree(p.level(b)).query(e)[0] < 0.0015], p.v) - half


# ================================================================================================ the spleen
SPLEEN = O + 'spleen'


def spleen(R):
    return R.kept('spleen', lambda: against(R, SPLEEN, {'diaphragm': ['muscle.diaphragm@thorax_muscles'], 'stomach': [STOMACH], 'colon': [COLON[2], COLON[3], O + 'pancreas'], 'kidney': ['kidney_l', 'adrenal_l']}))


SPLEEN_TIP = at(103.5, 1131, 48.5)
HILUM = np.array([(58, 1168, -3), (66, 1157, -4), (76, 1151, -4), (82, 1146, 0), (88, 1143, 6)]) * MM


def spleen_far(R):
    v = R.part(SPLEEN).v; return R.kept('spleen_far', lambda: v[np.linalg.norm(v - SPLEEN_TIP, axis=1).argmax()])


for _name, _who in (('diaphragmatic_surface', 'diaphragm'), ('gastric_surface', 'stomach'), ('renal_surface', 'kidney'), ('colic_surface', 'colon')):
    RULES['spleen.' + _name] = lambda R, pid, w=_who: spleen(R)[w]


@rule('spleen.hilum')
def _(R, pid):
    return off(dense(HILUM), R.part(pid).v) - 0.0058


@rule('spleen.superior_border')
def _(R, pid):
    S = spleen(R); return border(R.part(pid), S['diaphragm'], S['stomach'], 0.0036)


@rule('spleen.inferior_border')
def _(R, pid):
    S = spleen(R); return border(R.part(pid), S['diaphragm'], S['kidney'], 0.0036)


@rule('spleen.anterior_end')
def _(R, pid):
    return off(SPLEEN_TIP, R.part(pid).v) - 0.016


@rule('spleen.posterior_end')
def _(R, pid):
    return off(spleen_far(R), R.part(pid).v) - 0.018


# ================================================================================================ the pancreas
PANCREAS = O + 'pancreas'
NOTCH = at(-4.5, 1105, 44)


class Pancreas:
    """body and tail along a middle line: s along it, and the angle round it (0 forwards, 90 up, 180 back) in a section made round"""

    def __init__(self, R):
        p = self.p = R.part(PANCREAS); v = p.v; mid = []
        for x in np.arange(-8, 62, 2) * MM:
            m = (np.abs(v[:, 0] - x) < 0.003) & ((v[:, 1] > 1.105) | (x > 0.011)) & ((v[:, 1] > 1.1045 + 0.1 * (x - 0.004)) | (x < 0.004)); w = v[m]; mid.append((w.max(0) + w.min(0)) / 2)
        T = self.T = Tube(v, soft(np.array(mid), 1.5), smooth=0.008); t = T.t[T.i]; up = unit(np.array([0, 1.0, 0]) - t * t[:, 1:2]); front = np.cross(t, up); d = v - T.mid[T.i]
        u, w = (d * up).sum(1), (d * front).sum(1); k = np.clip((T.s / 0.004).astype(int), 0, None); n = k.max() + 1; body = (v[:, 0] > -0.008) & (v[:, 1] > 1.104)
        half = lambda q: ndimage.gaussian_filter1d(np.interp(np.arange(n), *zip(*[(i, np.quantile(np.abs(q[body & (k == i)]), 0.97)) for i in range(n) if (body & (k == i)).sum() > 6])), 1.2)[k]      # noqa: E731
        self.turn = np.degrees(np.arctan2(u / half(u), w / half(w))); self.x = v[:, 0]
        root = line('transverse_mesocolon_root'); root = root[(root[:, 0] > 0.002) & (root[:, 0] < 0.058)]; i = p.tree.query(root)[1]
        o = np.argsort(T.s[i]); self.front_edge = np.interp(T.s, T.s[i][o], ndimage.gaussian_filter1d(self.turn[i][o], 12)); self.root = root
        a = at(-8, 1104, 0), at(-15, 1130, 0); e = unit(a[1] - a[0]); self.head = -((v - a[0]) @ np.array([-e[1], e[0], 0]) * 1.0)        # (below 0 right of the neck)
        self.under = np.where(v[:, 1] < 1.1045, v[:, 0] - 0.0095, 0.02)                                       # (the uncinate process, below the notch)
        self.tail = 0.0395 - v[:, 0]; self.body = both(0.003 - v[:, 0], v[:, 0] - 0.0395, 1.1045 + np.clip(0.55 * (v[:, 0] - 0.010), -0.0, 0.02) - 0.0045 - v[:, 1])


def pancreas(R):
    return R.kept('pancreas', lambda: Pancreas(R))


@rule('pancreas.head')
def _(R, pid):
    P = pancreas(R); return either(P.head, P.under)


@rule('pancreas.uncinate_process')
def _(R, pid):
    P = pancreas(R); v = P.p.v; return both(P.under, v[:, 1] - 1.1035, -0.017 - v[:, 0])


@rule('pancreas.notch')
def _(R, pid):
    return off(NOTCH, R.part(pid).v) - 0.0072


@rule('pancreas.neck')
def _(R, pid):
    P = pancreas(R); v = P.p.v; return both(-P.head, v[:, 0] - 0.003, 1.1045 - v[:, 1])


@rule('pancreas.body')
def _(R, pid):
    return pancreas(R).body


@rule('pancreas.tail')
def _(R, pid):
    return pancreas(R).tail


ROUND = 0.009 / 57.3                                                             # (metres for a degree round the body)


@rule('pancreas.anterior_surface')
def _(R, pid):
    P = pancreas(R); return both(P.body, np.maximum(P.front_edge - P.turn, P.turn - 95) * ROUND)


@rule('pancreas.posterior_surface')
def _(R, pid):
    P = pancreas(R); t = np.where(P.turn < 0, P.turn + 360, P.turn); return both(P.body, np.maximum(95 - t, t - 222) * ROUND)


@rule('pancreas.inferior_surface')
def _(R, pid):
    P = pancreas(R); t = np.where(P.turn > 90, P.turn - 360, P.turn); return both(P.body, np.maximum(t - P.front_edge, -138 - t) * ROUND)


def pancreas_edge(P, degrees):
    t = (P.turn - degrees + 180) % 360 - 180; return both(P.body, np.abs(t) * ROUND - 0.0028)


@rule('pancreas.superior_border')
def _(R, pid):
    return pancreas_edge(pancreas(R), 95)


@rule('pancreas.anterior_border')
def _(R, pid):
    P = pancreas(R); return both(P.body, np.abs(P.turn - P.front_edge) * ROUND - 0.0028)


@rule('pancreas.inferior_border')
def _(R, pid):
    return pancreas_edge(pancreas(R), -138)


@rule('pancreas.omental_tuber')
def _(R, pid):
    return off(at(11, 1133, 44), R.part(pid).v) - 0.0085


# ================================================================================================ the ligaments of the liver, gallbladder and bile ducts
@rule('falciform_ligament.round_ligament')                                       # the cord in the free border
def _(R, pid):
    return off(line('round_ligament'), R.part(pid).v) - 0.0036


def coronary(R):
    """each point's distance from the lines of the two layers and of the two triangular ligaments"""
    v = R.part(O + 'coronary_ligament').v
    return R.kept('coronary', lambda: {k: np.minimum(off(line('coronary_' + k), v), off(line('coronary_' + k + '_wall'), v)) for k in ('up', 'lo', 'rt', 'lt')})


for _name, _k in (('anterior_layer', 'up'), ('posterior_layer', 'lo'), ('right_triangular_ligament', 'rt'), ('left_triangular_ligament', 'lt')):
    RULES['coronary_ligament.' + _name] = lambda R, pid, k=_k: coronary(R)[k] - np.min([d for q, d in coronary(R).items() if q != k], axis=0)


GALLBLADDER = O + 'gallbladder'
GALL = np.array([(-60, 1108.5, 75.5), (-59.4, 1115.6, 68), (-59.4, 1124, 55.7), (-56, 1129.6, 46.3), (-52.9, 1134.9, 41.5), (-48.8, 1142.9, 38.9), (-44.2, 1150.3, 39.4)]) * MM      # (its middle line, from the fundus to the neck)
FUNDUS_END, NECK_START = at(-59.4, 1116.5, 67), at(-50.6, 1139.3, 39.8)          # (where the rounded end has reached its full width; where the body has narrowed to a tube)


def gallbladder(R):
    return R.kept('gallbladder', lambda: Tube(R.part(GALLBLADDER).v, soft(dense(GALL, 0.001), 4), n=R.part(GALLBLADDER).n))


@rule('gallbladder.fundus')
def _(R, pid):
    T = gallbladder(R); return T.s - T.of(FUNDUS_END)


@rule('gallbladder.body')
def _(R, pid):
    T = gallbladder(R); return span(T.s, T.of(FUNDUS_END), T.of(NECK_START))


@rule('gallbladder.neck')
def _(R, pid):
    T = gallbladder(R); return T.of(NECK_START) - T.s


@rule('bile_ducts.hepatic_union')                                                # where the three ducts meet
def _(R, pid):
    return off(line('duct_common_hepatic')[0], R.part(pid).v) - 0.0062


@rule('bile_ducts.cystic_union')
def _(R, pid):
    return off(line('duct_bile')[0], R.part(pid).v) - 0.0062


def bile_duct(R):
    """the way along the duct, and where it goes behind the duodenum's first part and comes out from behind it again below"""
    def make():
        T = Tube(R.part(O + 'bile_duct').v, line('duct_bile')); v = neighbour(R, DUODENUM)[0]; d, i = cKDTree(v[:, :2]).query(T.mid[:, :2], k=12)
        k = np.flatnonzero(((d < 0.0015) & (v[i, 2] > T.mid[:, 2:3])).any(1)); k = k[T.along[k] < 0.6 * T.length]; return T, T.along[k[0]], T.along[k[-1]]
    return R.kept('bile_duct', make)


@rule('bile_duct.supraduodenal_part')
def _(R, pid):
    T, a, b = bile_duct(R); return T.s - a


@rule('bile_duct.retroduodenal_part')
def _(R, pid):
    T, a, b = bile_duct(R); return span(T.s, a, b)


@rule('bile_duct.pancreatic_part')
def _(R, pid):
    T, a, b = bile_duct(R); return b - T.s


# ================================================================================================ the pelvis
SIGMOID, RECTUM, ANAL = O + 'sigmoid_colon', O + 'rectum', O + 'anal_canal'


def shape_distance(R, pid, name):
    """each point's distance from one of the shapes a part was put together from (WORK/shapes)"""
    def make():
        d = np.load(os.path.join(WORK, 'shapes', name + '.npz')); return np.sqrt(igl.point_mesh_squared_distance(np.ascontiguousarray(R.part(pid).v), d['v'].astype(float) * MM, d['f'].astype(np.int64))[0])
    return R.kept(('shape', pid, name), make)


@rule('sigmoid_colon.sigmoid_mesocolon')
def _(R, pid):
    return R.part(pid).even(np.clip(shape_distance(R, pid, 'sigmoid_mesocolon') - shape_distance(R, pid, 'sigmoid_colon'), -0.004, 0.004), 0.001)


@rule('sigmoid_colon.taeniae')
def _(R, pid):
    return both(taeniae(R, pid, '_sigmoid'), 0.0004 - RULES['sigmoid_colon.sigmoid_mesocolon'](R, pid))


@rule('sigmoid_colon.omental_appendices')
def _(R, pid):
    return both(tags(R, pid), -RULES['sigmoid_colon.sigmoid_mesocolon'](R, pid))


def rectum(R):
    """the way along the rectum, from the sigmoid colon down to the pelvic floor"""
    def make():
        m = line('colon'); m = m[(m[:, 1] < 0.899) & (m[:, 2] < -0.040)]; return Tube(R.part(RECTUM).v, m[m[:, 1] > 0.8185], smooth=0.006, n=R.part(RECTUM).n)
    return R.kept('rectum', make)


@rule('rectum.sacral_flexure')                                                   # round its hindmost place, in the hollow of the sacrum
def _(R, pid):
    T = rectum(R); return np.abs(T.s - T.along[ndimage.gaussian_filter1d(T.mid[:, 2], 4).argmin()]) - 0.0095


@rule('rectum.ampulla')                                                          # the wide lower half, down to the bend
def _(R, pid):
    T = rectum(R); return span(T.s, T.length - 0.046, T.length - 0.010)


@rule('rectum.anorectal_flexure')
def _(R, pid):
    T = rectum(R); return T.length - 0.010 - T.s


@rule('anal_canal.anorectal_junction')
def _(R, pid):
    return about_seam(R, pid, RECTUM, ANAL, 0.0045, at(0, 818.5, -51.5))


@rule('anal_canal.anus')                                                         # the opening at the lower end
def _(R, pid):
    v = R.part(pid).v; way = unit(v[np.abs(v[:, 1] - 0.8055) < 0.002].mean(0) - v[v[:, 1] < v[:, 1].min() + 0.003].mean(0)); up = v @ way; return up - up.min() - 0.0045


# ================================================================================================ the liver
LIVER = O + 'liver'
MUSCLES = '@thorax_muscles'
# the fissure of the round ligament, from the notch of the lower border to the left end of the porta hepatis; the porta itself, from left to right;
# the fissure of the ligamentum venosum, from there up to the vena cava
FISSURE = np.array([(-7.4, 1146, 90), (-8.4, 1145, 84), (-9.8, 1143.6, 78), (-11, 1145.2, 74), (-11.6, 1148.8, 70), (-12.1, 1151.6, 66), (-12.6, 1153.8, 62), (-13.2, 1156.2, 58), (-14.2, 1159.6, 54), (-15, 1166, 51)]) * MM
PORTA = np.array([(-7, 1180, 41.5), (-14, 1178, 45), (-22, 1175, 45), (-29, 1171, 43), (-35, 1166, 38.5)]) * MM
VENOSUM = np.array([(-5, 1181, 41), (1, 1181, 39), (6, 1181.5, 36), (10, 1185, 33), (12, 1191, 30.5), (13, 1199, 28.5), (14, 1206, 26.5), (14.5, 1215, 24.5), (14, 1224, 22.5), (13, 1232, 21.5)]) * MM
CAVA = np.array([(-34, 1181, -4), (-31, 1190, 0), (-30, 1205, 3), (-29.5, 1220, 6), (-29, 1236, 12), (-28, 1246, 20)]) * MM      # (the right lip of its groove)


def crest(R, pid, f, reach=0.012, sharp=0.9):
    """the border of a field moved on to the sharp edge beside it: the line where the surface has turned half way from the one side's
    direction to the other's. Returned: that field in metres, the edge's points and how sharp the edge is at each point (0 flat, 2 a fold)"""
    p = R.part(pid); v = p.v; n = R.facing(pid, 0.004); e = p.level(f); T = cKDTree(e); d, i = T.query(v); d = np.where(f > 0, d, -d)
    side = []
    for m in ((d > 0.008) & (d < 0.022), (d < -0.008) & (d > -0.022)):
        w = v[m]; near = cKDTree(w).query(e, k=60, distance_upper_bound=0.026); ok = np.isfinite(near[0]); k = np.where(ok, near[1], 0)
        side.append(np.where(ok[..., None], n[m][k], 0).sum(1) / np.maximum(ok.sum(1), 1)[:, None])
    way = side[0] - side[1]; way = way[T.query(e, k=40)[1]].mean(1)
    turn = np.linalg.norm(way, axis=1); c = np.einsum('ij,ij->i', n, unit(way)[i]) * 0.012; use = (np.abs(d) < reach) & (turn[i] > sharp)
    g = p.even(np.where(use, np.clip(c, -reach, reach), d), 0.0015); g = np.where(np.abs(d) > reach + 0.004, d, g); q = p.level(g); return g, q, turn[T.query(q)[1]]


class Liver:
    def __init__(self, R):
        p = self.p = R.part(LIVER); v = p.v
        front = ['muscle.diaphragm' + MUSCLES, 'muscle.linea_alba' + MUSCLES] + [f'muscle.{m}_abdominis_{s}{MUSCLES}' for m in ('transversus', 'rectus') for s in 'lr']
        self.by = f = against(R, LIVER, {'wall': front, 'stomach': [STOMACH, O + 'oesophagus_abdominal'], 'duodenum': [DUODENUM], 'colon': [COLON[2], COLON[1]], 'kidney': ['kidney_r'], 'adrenal': ['adrenal_r'],
                                         'gallbladder': [O + 'gallbladder'], 'cava': ['ivc'], 'ducts': [O + d for d in ('common_hepatic_duct', 'left_hepatic_duct', 'right_hepatic_duct', 'cystic_duct')]}, 0.0025)
        # left of the falciform ligament in front and of the two fissures behind: one closed line round the liver
        fl = line('falciform_liver'); loop = np.vstack([fl, walk(p, fl[-1], VENOSUM[-1])[1:-1], dense(VENOSUM)[::-1], walk(p, VENOSUM[0], FISSURE[-1])[1:-1], dense(FISSURE)[::-1]])
        self.left = self.toward(across(p, soft(on(p, dense(loop, 0.002)), 2, closed=True)), v[:, 0] > 0.04)
        # the bare area: between the two layers of the coronary ligament and the right lip of the vena cava's groove
        up, lo = line('coronary_up'), line('coronary_lo'); up = up[up[:, 0] < -0.028]; ring = np.vstack([up, lo, dense(CAVA)])
        self.bare = self.toward(across(p, soft(on(p, dense(ring, 0.002)), 2, closed=True)), (v[:, 0] < -0.05) & (v[:, 0] > -0.08) & (v[:, 1] > 1.20) & (v[:, 2] < -0.035))
        self.cava = away(R, LIVER, 'ivc') - 0.0042
        # the caudate lobe: behind the porta hepatis, between the fissure of the ligamentum venosum and the vena cava, with the bridge to the right lobe below the cava
        q = dense(np.vstack([PORTA[::-1], VENOSUM])); d, i = cKDTree(q).query(v); t = unit(np.gradient(q, axis=0))[i]
        self.behind = self.toward(np.einsum('ij,ij->i', v - q[i], unit(np.cross(p.n, t))), np.linalg.norm(v - at(-18, 1174, 30), axis=1) < 0.006)
        self.caudate = both(self.behind, -0.037 - v[:, 0], v[:, 0] - 0.0165, v[:, 2] - 0.0375, 0.010 - v[:, 2], v[:, 1] - 1.2395, -self.cava, np.where(v[:, 0] > 0.0, -self.left, -1.0))
        # the lower side: what faces an organ and not the diaphragm or the front wall; in front the two sides meet in the sharp lower border
        low = np.minimum(np.min([f[k] for k in f if k != 'wall'], axis=0), 0.012 - np.min([away(R, LIVER, w) for w in front], axis=0))
        low, e, sharp = crest(R, LIVER, low); self.lower = both(low, -self.bare, -self.caudate, -self.cava)
        e = e[(sharp > 0.9) & (e[:, 2] > -0.010) & (e[:, 1] < 1.226)]; self.edge = largest(e, 0.005)
        # left of the gallbladder's middle line
        a, b = at(-56, 1108, 76), at(-47, 1146, 38); n = unit(np.cross(unit(b - a), [0, 1.0, 0])); self.beside = self.toward((v - a) @ n, np.linalg.norm(v - at(-25, 1140, 62), axis=1) < 0.010)
        self.fossa = both(away(R, LIVER, O + 'gallbladder') - 0.0052, self.lower)
        self.quadrate = both(self.lower, -self.left, -self.behind, self.beside, -self.fossa, 0.0065 - off(dense(PORTA), v))

    @staticmethod
    def toward(field, there):
        """the field, or its opposite, so that it is below 0 at the points `there`"""
        return field if np.median(field[there]) < 0 else -field


def liver(R):
    return R.kept('liver', lambda: Liver(R))


@rule('liver.visceral_surface')
def _(R, pid):
    return liver(R).lower


@rule('liver.diaphragmatic_surface')
def _(R, pid):
    return -liver(R).lower


def liver_side(R, which):
    """the parts of the diaphragmatic surface, by the way the wall looks; the back one holds the bare area, the vena cava and the caudate lobe"""
    L = liver(R); n = R.facing(LIVER, 0.012); ways = {'superior': (0, 1, 0), 'anterior': (0.15, 0, 1), 'right': (-1, 0, -0.15), 'posterior': (0, 0, -1)}
    s = {k: n @ unit(np.array(w, float)) for k, w in ways.items()}; f = 0.012 * (np.max([s[k] for k in s if k != which], axis=0) - s[which]); back = either(L.caudate, L.cava, both(L.bare, s['posterior'] * -1.0))
    return both(either(f, back), -L.lower) if which == 'posterior' else both(f, -back, -L.lower)


for _w in ('superior', 'anterior', 'right', 'posterior'):
    RULES[f'liver.{_w}_part'] = lambda R, pid, w=_w: liver_side(R, w)


@rule('liver.cardiac_impression')                                                # under the heart: where the sac lies nearest through the diaphragm
def _(R, pid):
    return both(away(R, LIVER, 'organ.pericardium@thorax_heart') - 0.0115, liver_side(R, 'superior'))


@rule('liver.inferior_border')                                                   # the sharp edge, from the right end of the liver to the left one
def _(R, pid):
    L = liver(R); return off(L.edge, L.p.v) - 0.0042


@rule('liver.left_lobe')
def _(R, pid):
    return liver(R).left


@rule('liver.quadrate_lobe')                                                     # in front of the porta, between the fossa of the gallbladder and the fissure of the round ligament
def _(R, pid):
    return liver(R).quadrate


@rule('liver.right_lobe')
def _(R, pid):
    L = liver(R); return both(-L.left, -L.caudate, -L.quadrate, 0.0065 - off(dense(PORTA), L.p.v), -both(L.lower, L.beside, -L.behind))


@rule('liver.caudate_lobe')
def _(R, pid):
    return liver(R).caudate


@rule('liver.caudate_process')
def _(R, pid):
    L = liver(R); return both(L.caudate, L.p.v[:, 0] + 0.013, L.p.v[:, 1] - 1.186)


@rule('liver.papillary_process')
def _(R, pid):
    L = liver(R); return both(L.caudate, off(at(3, 1184.5, 28), L.p.v) - 0.0095)


@rule('liver.porta_hepatis')
def _(R, pid):
    return off(dense(PORTA), R.part(pid).v) - 0.0070


@rule('liver.gallbladder_fossa')
def _(R, pid):
    return liver(R).fossa


@rule('liver.fissure_round_ligament')
def _(R, pid):
    return off(dense(FISSURE), R.part(pid).v) - 0.0042


@rule('liver.fissure_ligamentum_venosum')
def _(R, pid):
    return off(dense(VENOSUM), R.part(pid).v) - 0.0042


@rule('liver.groove_vena_cava')
def _(R, pid):
    return liver(R).cava


@rule('liver.bare_area')
def _(R, pid):
    L = liver(R); return both(L.bare, -L.cava)


@rule('liver.notch_round_ligament')
def _(R, pid):
    return off(at(-7.4, 1147, 90), R.part(pid).v) - 0.0085


def impression(R, who, reach, *organs):
    """where the liver lies on an organ, at most `reach` from it"""
    L = liver(R); return both(L.by[who], np.min([away(R, LIVER, o) for o in organs], axis=0) - reach, L.lower)


@rule('liver.gastric_impression')
def _(R, pid):
    L = liver(R); return both(impression(R, 'stomach', 0.010, STOMACH), L.left, 0.006 - off(dense(FISSURE), L.p.v), 0.006 - off(dense(VENOSUM), L.p.v))


@rule('liver.renal_impression')
def _(R, pid):
    return impression(R, 'kidney', 0.012, 'kidney_r')


@rule('liver.suprarenal_impression')
def _(R, pid):
    return away(R, LIVER, 'adrenal_r') - 0.0032


@rule('liver.colic_impression')
def _(R, pid):
    return both(impression(R, 'colon', 0.012, COLON[1], COLON[2]), -liver(R).beside)


@rule('liver.duodenal_impression')
def _(R, pid):
    return both(impression(R, 'duodenum', 0.012, DUODENUM), -liver(R).beside)


# ------------------------------------------------------------------------------------------------ writing
E.ORGANS = (tuple(COLON), (GALLBLADDER, *(O + d for d in ('right_hepatic_duct', 'left_hepatic_duct', 'common_hepatic_duct', 'cystic_duct', 'bile_duct'))), (RECTUM, ANAL))      # (parts looked at together)


def small_on_top(place):
    """the order in which a part's places are drawn over each other: the smaller one over the larger (the cap over the duodenum's first part, the
    hilum over the spleen's gastric surface); whole surfaces and lobes stay a wash under all of them"""
    for rid in PIECES_.members_at(place):
        path = os.path.join(os.path.dirname(SL.REG[rid]['manifest']), 'landmark_regions.json'); G = SL.read(path)
        whose = {l['id']: l['part'] for l in SL.read(os.path.join(os.path.dirname(path), 'landmarks.json'))['landmarks']}; on = {}
        for k, m in G['marks'].items():
            if m['k'] > 0:
                on.setdefault(whose[k], []).append(k)
        for ks in on.values():
            for i, k in enumerate(sorted(ks, key=lambda k: -G['marks'][k]['mm2'])):
                G['marks'][k]['z'] = round(0.5 + 0.4 * i / len(ks), 3)
        SL.write(G, path)


if __name__ == '__main__':
    A = sys.argv[1:]
    opt = {k: A[A.index(k) + 1] for k in ('--only', '--dump') if k in A}
    E.main(A[0], opt.get('--only'), opt.get('--dump'))
    if not opt:
        small_on_top(A[0])
