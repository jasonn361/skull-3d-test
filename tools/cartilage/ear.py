"""The cartilage of the auricle (cartilago auriculae), built from the shape of the model's own ear.

No free model has the cartilage itself. Z-Anatomy (the source of the app's skull) has the skin of the auricle, front
and back, in pieces that carry the textbook names (helix, antihelix, crura, scapha, triangular fossa, concha, tragus,
antitragus, lobule ...), in the skull's own coordinates. On the front of the ear the skin lies straight on the
cartilage, without fat between, so the cartilage has the form the front skin shows. That is what is built here: one
plate that follows the front skin at the depth and with the thickness measured on people.

  depth       1.0 mm under the front skin (the skin there is 0.8 to 1.2 mm thick: PMC3199840)
  thickness   1.3 to 2.0 mm (elastic cartilage 1 to 3 mm thick, PMC3199840; helix and antihelix thinner than concha,
              tragus and antitragus, doi 10.1007/s10439-016-1688-1), see THICK
  back        at least 1.2 mm of skin and fat behind it (PMC3199840: 1.2 to 3 mm)
  helix       the rolled edge of the plate, drawn as one closed roll: the model's rim is as thick as the roll, and
              nothing in it shows where the turns of the roll lie
  tragus      one plate, under the skin that faces the ear canal
  no cartilage in the lobule and between the tragus and the helix (Gray 1918; Elsevier Complete Anatomy); the pieces
              "Lobule of auricle" and "Anterior notch of auricle" of the source say where that is
  ear canal   open: the bony canal's own opening (measured on the app's temporal bone) carried outwards to the concha

What the skin does not show is not drawn, and the card says so: the spine and the tail of the helix with the fissure
beside it, and the cartilage of the ear canal.

    /tmp/bvenv/bin/python -I tools/cartilage/ear.py --extract /tmp/za/Z-Anatomy/Startup.blend /tmp/cartilage_build/ear.npz
    /tmp/bvenv/bin/python -I tools/cartilage/ear.py /tmp/cartilage_build/ear.npz /tmp/ear_cartilages_build

The second writes WORKDIR/raw.npz (both ears at the finest detail: tools/muscles/decimate.py makes the three levels from
it) and WORKDIR/skin.npz (points of the front skin, each with its distance from the border of every named place, for
tools/cartilage/landmarks.py). Needs numpy, scipy, scikit-image and bpy. The source's left ear is the mirror image of its
right one, so the left cartilage is too. Coordinates: metres, x to the left, y up, z forward (the app's)."""
import os, sys
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.special import erfinv

MM = 1e-3
ID = 'ear.auricular_cartilage'                                             # (the part: _r, _l)
CONCHA = ['Cavity of concha', 'Concha of auricle', 'Cymba conchae']
RIM = ['Helix', 'Apex of auricle', 'Auricular tubercle']
FRONT = RIM + CONCHA + ['Antihelix', 'Crura of antihelix', 'Triangular fossa', 'Scapha', 'Tragus', 'Antitragus', 'Intertragic incisure']
BARE = ['Lobule of auricle', 'Anterior notch of auricle', 'Auricular region']   # no cartilage under these (the last: the skin of the head)
BACK = ['Eminentia conchae', 'Eminentia scaphae', 'Eminentia fossae triangularis', 'Fossa antihelica', 'Posterior auricular groove']
DEPTH, BEHIND = 1.0, 1.2                                                   # mm: skin in front, skin and fat behind
THICK = {**{k: 2.0 for k in CONCHA}, 'Tragus': 1.8, 'Antitragus': 1.8, 'Intertragic incisure': 1.8,
         'Antihelix': 1.5, 'Crura of antihelix': 1.5, 'Triangular fossa': 1.5, 'Scapha': 1.4, **{k: 2.4 for k in RIM}}
THIN = 1.1                                                                 # mm: the plate is never thinner; where the ear is thin its skin gives way
CANAL = {'y': 1575.6, 'z': -3.3, 'ry': 4.7, 'rz': 3.4, 'x': -70.0}            # mm: the opening of the bony canal
GRID = float(os.environ.get('EAR_GRID', 0.3))                                                                 # mm
BLUR = 0.35                                                                # mm
FRAYED = 1.0                                                               # mm: the same where the source's skin is ragged
EVEN = 0.8                                                                 # mm: how far the skin itself is evened out
ROUND = 2.5                                                                # mm: how far the borders of the pieces are rounded
MELT = 1.2                                                                 # mm
PAINT = 1.0                                                                # mm: the same for the borders of the named places
EDGE, EDGE_FRONT = 0.36, 0.62                                              # mm: the smallest radius of an edge; the same for the tragus and the front end of the helix
SLIT = 1.4                                                                 # mm: half the width of a slit that is closed
RIM_FRONT, RIM_LOW = -4.0, 1564.0                                          # mm: the front end of the helix lies before this z, its lower end below this y
HELIX_END = {'z': 2.2, 'above': 1588.0}                                    # mm: the helix's front end
TRAGUS, NOTCH, RIM_BACK, UNDER = -0.15, -0.05, -0.35, 0.72                  # (see build)
# the named places (tools/cartilage/landmarks.py): the pieces of skin that lie over each. The helix's crus is the low ridge
# that parts the two hollows of the concha: the source's piece "Concha of auricle" lies on it and runs on behind them.
CRUS = {'above': 1578.5, 'before': -10.5}                                  # mm: y, z
AREAS = {'helix': RIM, 'crus_of_helix': ['Concha of auricle'], 'antihelix': ['Antihelix'], 'crura_of_antihelix': ['Crura of antihelix'],
         'triangular_fossa': ['Triangular fossa'], 'scapha': ['Scapha'], 'concha': CONCHA, 'cymba_conchae': ['Cymba conchae'],
         'cavity_of_concha': ['Cavity of concha'], 'tragus': ['Tragus'], 'antitragus': ['Antitragus'], 'intertragic_incisure': ['Intertragic incisure']}


def extract(blend, out):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=blend)
    res = {}
    for n in FRONT + BARE + BACK:
        o = bpy.data.objects[n + '.r']; me = o.data
        M = np.array(o.matrix_world)
        v = np.array([x.co[:] for x in me.vertices]); v = (M[:3, :3] @ v.T).T + M[:3, 3]
        me.calc_loop_triangles()
        res[n + '__v'] = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
        res[n + '__f'] = np.array([t.vertices[:] for t in me.loop_triangles], dtype=np.int64)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    np.savez_compressed(out, **res)
    print('pieces', len(res) // 2, '->', out)


# ---- the skin: one smooth surface with a name on every triangle

def weld(src):
    """The pieces joined along their common borders. Returns points (mm), triangles, the piece of each triangle."""
    V, F, L, n = [], [], [], 0
    names = FRONT + BARE + BACK
    for i, k in enumerate(names):
        v = src[k + '__v'] / MM; V.append(v); F.append(src[k + '__f'] + n); L.append(np.full(len(F[-1]), i)); n += len(v)
    V, F, L = np.concatenate(V), np.concatenate(F), np.concatenate(L)
    pairs = cKDTree(V).query_pairs(0.02, output_type='ndarray')
    root = np.arange(len(V))
    for a, b in pairs:
        while root[a] != a: a = root[a]
        while root[b] != b: b = root[b]
        root[max(a, b)] = min(a, b)
    for i in range(len(root)):
        root[i] = root[root[i]]
    use, inv = np.unique(root, return_inverse=True)
    F = inv[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return V[use], F[ok], L[ok], names


def edges(F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); s = np.sort(e, axis=1)
    u, inv, n = np.unique(s, axis=0, return_inverse=True, return_counts=True)
    return u, inv.reshape(-1), n


def loop_matrix(nv, F):
    """One step of Loop subdivision: (matrix old points -> new points, new triangles, four to each old one in order)."""
    u, inv, n = edges(F); m = len(F); ne = len(u)
    opp = np.concatenate([F[:, 2], F[:, 0], F[:, 1]])
    rim = n[inv] == 1
    r, c, w = [], [], []
    def put(a, b, x): r.append(a); c.append(b); w.append(np.broadcast_to(x, np.shape(a)).astype(float))
    e_in = np.flatnonzero(n >= 2); e_rim = np.flatnonzero(n == 1)
    for k in (0, 1):
        put(nv + e_in, u[e_in, k], 3 / 8); put(nv + e_rim, u[e_rim, k], 1 / 2)
    keep = ~rim
    put(nv + inv[keep], opp[keep], 1 / 4 / n[inv[keep]])                    # (two triangles: 1/8 each)
    on_rim = np.zeros(nv, bool); on_rim[u[e_rim].ravel()] = True
    val = np.bincount(u.ravel(), minlength=nv).astype(float)
    beta = np.where(val == 3, 3 / 16, 3 / (8 * np.maximum(val, 1)))
    inner = np.flatnonzero(~on_rim); put(inner, inner, 1 - val[inner] * beta[inner])
    for a, b in ((0, 1), (1, 0)):
        k = ~on_rim[u[:, a]]; put(u[k, a], u[k, b], beta[u[k, a]])
        put(u[e_rim, a], u[e_rim, b], 1 / 8)
    rimv = np.flatnonzero(on_rim); nr = np.bincount(u[e_rim].ravel(), minlength=nv)[rimv]
    put(rimv, rimv, 1 - nr / 8)
    M = coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(nv + ne, nv)).tocsr()
    a, b, d = nv + inv[:m], nv + inv[m:2 * m], nv + inv[2 * m:]
    G = np.stack([np.stack([F[:, 0], a, d], 1), np.stack([a, F[:, 1], b], 1), np.stack([d, b, F[:, 2]], 1), np.stack([a, b, d], 1)], 1).reshape(-1, 3)
    return M, G


def smooth_skin(V, F, L, steps=4, fit=3):
    """Rounds the source's flat triangles off. The rounded surface is pulled back so that it still passes the source's
    own points (each round takes away most of what the rounding shrank)."""
    S, G, nv = None, F, len(V)
    for _ in range(steps):
        M, G = loop_matrix(nv, G); nv = M.shape[0]
        S = M if S is None else M @ S
    W = V.copy()
    for _ in range(fit):
        W += V - (S @ W)[:len(V)]
    P = S @ W
    return P, G, np.repeat(L, 4 ** steps), float(np.linalg.norm(P[:len(V)] - V, axis=1).max())


def point_normals(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    out = np.zeros_like(P)
    for k in range(3):
        np.add.at(out, F[:, k], n)
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-20)[:, None]


class Skin:
    """Evening out a value along the skin: every round is the mean of a point with its neighbours."""
    def __init__(self, P, F):
        u, _, _ = edges(F); n = len(P)
        d = 1.0 / (np.bincount(u.ravel(), minlength=n) + 1.0)
        i, j = np.concatenate([u[:, 0], u[:, 1], np.arange(n)]), np.concatenate([u[:, 1], u[:, 0], np.arange(n)])
        self.M = coo_matrix((d[i], (i, j)), shape=(n, n)).tocsr()
        # how far one round carries (mm, along one direction)
        self.step = float(np.sqrt((np.linalg.norm(P[u[:, 0]] - P[u[:, 1]], axis=1) ** 2).mean() / 2 * 6 / 7))

    def even(self, x, mm):
        for _ in range(int(np.ceil((mm / self.step) ** 2))):
            x = self.M @ x
        return x


def build(src):
    V, F, L, names = weld(src)
    _, _, n = edges(F)
    P, G, GL, off = smooth_skin(V, F, L)
    S = Skin(P, G)
    P = S.even(P, EVEN)                                                    # (small dents where the source's triangles meet)
    N = point_normals(P, G)
    print(f'skin: {len(V)} points, {len(F)} triangles, open edges {(n == 1).sum()}, shared by more than two {(n > 2).sum()}; '
          f'rounded: {len(P)} points, at most {off:.3f} mm from the source\'s own points')
    idx = {k: i for i, k in enumerate(names)}
    lab = np.zeros(len(P), int); lab[G.ravel()] = np.repeat(GL, 3)
    of = lambda S: np.isin(lab, [idx[k] for k in S])
    front, bare, back, rim, tragus = of(FRONT), of(BARE), of(BACK), of(RIM), of(['Tragus'])

    # the skin the plate follows: the front of the ear, but of the tragus only the side that faces the canal, of the
    # notch below it only its floor, not the skin of the cheek before it, and of the rim not the side that faces the head
    out = N[of(['Scapha', 'Antihelix', 'Crura of antihelix'])].mean(0)
    out /= np.linalg.norm(out)
    look = S.even(N, 0.8)
    canal = tragus & (look[:, 2] < TRAGUS)
    cheek = of(['Intertragic incisure']) & (look[:, 1] < NOTCH)
    guide = (front & ~tragus & ~cheek & ~(rim & (look @ out < RIM_BACK))) | canal
    # (with an even border; it runs on over the pieces without cartilage, where the plate ends on the even line of e)
    guide = (front | bare) & (S.even(np.where(guide | bare, 1.0, 0.0), 1.2) > 0.5)
    thick = np.zeros(len(P))
    for k, t in THICK.items():
        thick[lab == idx[k]] = t
    thick = S.even(np.where(front, thick, 1.6), 1.6)

    # how far a point of the skin is from the border of the pieces without cartilage (minus: inside them). The border
    # follows the source's triangles, so it is evened out first: a share that spreads along the skin crosses one half
    # on a rounded line, and tells the distance from it near by
    share = S.even(np.where(bare, 1.0, 0.0), ROUND)
    e = ROUND * np.sqrt(2) * erfinv(np.clip(1 - 2 * share, -0.999, 0.999))

    lo, hi = P[~bare].min(0) - 3, P[~bare].max(0) + 3
    ax = [np.arange(a, b, GRID) for a, b in zip(lo, hi)]
    X = np.stack(np.meshgrid(*ax, indexing='ij'), axis=-1); shape = X.shape[:3]; X = X.reshape(-1, 3)
    far = 5.0
    d, q = cKDTree(P).query(X, distance_upper_bound=far, workers=-1)
    I = np.flatnonzero(np.isfinite(d))
    I = I[np.einsum('ij,ij->i', X[I] - P[q[I]], N[q[I]]) < 0]               # (inside the ear)
    x, d, q = X[I], d[I], q[I]

    def dist(which):
        k = np.flatnonzero(which); dd, qq = cKDTree(P[k]).query(x, distance_upper_bound=far + 2, workers=-1)
        return np.where(np.isfinite(dd), dd, 9.0), k[np.minimum(qq, len(k) - 1)]
    dg, qg = dist(guide); df, _ = dist(front); db, _ = dist(back)
    # half the thickness of the ear round here: where it is thin its skin gives way, the plate stays THIN thick
    D = np.zeros(len(X)); D[I] = np.minimum(df, db)
    ball = np.stack(np.meshgrid(*[np.arange(-4, 5)] * 3, indexing='ij'), -1); ball = (ball ** 2).sum(-1) * GRID ** 2 <= 1.2 ** 2
    half = ndimage.grey_dilation(D.reshape(shape), footprint=ball).ravel()[I]
    room = np.maximum(half - THIN / 2, 0.15)
    a, b = np.minimum(DEPTH, room), np.minimum(BEHIND, room)
    # (straight under that skin, not beside the end of it)
    under = -np.einsum('ij,ij->i', x - P[qg], N[qg]) / np.maximum(dg, 1e-9)
    flesh = np.minimum(df - a, db - b)
    phi = np.minimum.reduce([flesh, a + thick[qg] - dg, (under - UNDER) * dg])
    c = CANAL
    r = (np.hypot((x[:, 1] - c['y']) / c['ry'], (x[:, 2] - c['z']) / c['rz']) - 1) * min(c['ry'], c['rz'])
    r = np.where(x[:, 0] > c['x'], r, 9.0)
    # (the gap between the tragus and the helix runs into the canal's opening without a spur between them)
    phi = np.minimum(phi, -MELT * np.log(np.exp(-e[qg] / MELT) + np.exp(-r / MELT)))
    # (the front end of the helix, where its skin runs into that of the face in lumps: cut off straight, then rounded)
    phi = np.minimum(phi, np.where(x[:, 1] > HELIX_END['above'], HELIX_END['z'] - x[:, 2], 9.0))
    f = np.full(len(X), -1.5); f[I] = np.maximum(phi, -1.5); f = f.reshape(shape)
    from skimage.measure import marching_cubes
    # no thin spikes and no knife edges: what is left when a ball of EDGE is rolled along the inside of the shape
    def beyond(f, at, far):
        """How far outside the surface f = at the points lie that have less (0 inside it, at most far)."""
        s, st, _, _ = marching_cubes(f, at, spacing=(GRID,) * 3)
        s = np.concatenate([s, s[st].mean(1)] + [(s[st[:, i]] + s[st[:, (i + 1) % 3]]) / 2 for i in range(3)])
        out = np.where(f >= at, 0.0, far).ravel()
        near = np.flatnonzero((f < at).ravel() & (ndimage.distance_transform_edt(f < at, sampling=GRID).ravel() < far))
        out[near] = np.minimum(cKDTree(s + lo).query(X[near], workers=-1)[0], far)
        return out.reshape(shape)
    def rolled(f, edge):
        return np.where(f >= edge, f, edge - beyond(f, edge, 1.2))
    by = np.zeros(len(X)); by[I] = S.even(np.where(tragus | (rim & (P[:, 2] > RIM_FRONT)), 1.0, 0.0), 1.5)[q]
    by = by.reshape(shape)
    f = (1 - by) * rolled(f, EDGE) + by * rolled(f, EDGE_FRONT)
    # no slits between the roll of the helix and the plate behind it (as far as the skin leaves room)
    body = np.full(len(X), -1.5); body[I] = np.maximum(flesh, -1.5)
    f = np.maximum(f, np.minimum(-rolled(beyond(f, 0.0, 2 * SLIT), SLIT), body.reshape(shape)))
    # the source's skin is ragged where it joins the face (the helix's front end, the notch): evened out more there
    ws = np.zeros(len(X)); ws[I] = S.even(np.where(of(['Intertragic incisure']) | (rim & ((P[:, 2] > RIM_FRONT) | (P[:, 1] < RIM_LOW))), 1.0, 0.0), 1.5)[q]
    ws = ws.reshape(shape)
    f = (1 - ws) * ndimage.gaussian_filter(f, BLUR / GRID) + ws * (ndimage.gaussian_filter(np.maximum(f, -1.5), FRAYED / GRID) + 0.2 * FRAYED)
    v, t, _, _ = marching_cubes(f, 0.0, spacing=(GRID,) * 3)
    v = v + lo
    t = t[:, ::-1] if np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() < 0 else t
    from scipy.sparse.csgraph import connected_components
    nc, cl = connected_components(coo_matrix((np.ones(len(t)), (t[:, 0], t[:, 1])), shape=(len(v),) * 2) + coo_matrix((np.ones(len(t)), (t[:, 1], t[:, 2])), shape=(len(v),) * 2), directed=False)
    size = np.bincount(cl[t[:, 0]], minlength=nc); print('bodies', nc, 'triangles', sorted(size.tolist(), reverse=True)[:6])
    t = t[cl[t[:, 0]] == size.argmax()]                                    # (crumbs of a few triangles go)
    use, t = np.unique(t, return_inverse=True); v, t = v[use], t.reshape(-1, 3)
    # how far each point of the front skin is from the border of each named place (minus: inside it), borders evened out;
    # only the borders between the front pieces count, not those with the skin of the head, the lobule or the notch
    borders, whole = [], np.maximum(S.even(np.where(front, 1.0, 0.0), PAINT), 1e-3)
    for k, S_ in AREAS.items():
        here = of(S_) & ((k != 'crus_of_helix') | ((P[:, 1] > CRUS['above']) & (P[:, 2] > CRUS['before'])))
        borders.append(PAINT * np.sqrt(2) * erfinv(np.clip(1 - 2 * S.even(np.where(here, 1.0, 0.0), PAINT) / whole, -0.999, 0.999)))
    return dict(P=P, N=N, front=front, guide=guide, borders=np.stack(borders, axis=1), v=v, t=t)


if __name__ == '__main__':
    if '--extract' in sys.argv:
        i = sys.argv.index('--extract'); extract(sys.argv[i + 1], sys.argv[i + 2])
    else:
        R = build(np.load(sys.argv[1])); work = sys.argv[2]
        os.makedirs(work, exist_ok=True)
        v, t, flip = R['v'] * MM, R['t'], np.array([-1.0, 1, 1])
        np.savez_compressed(os.path.join(work, 'raw.npz'), **{ID + '_r__v': v, ID + '_r__f': t, ID + '_l__v': v * flip, ID + '_l__f': t[:, ::-1]})
        k = R['front']
        np.savez_compressed(os.path.join(work, 'skin.npz'), v=(R['P'][k] * MM).astype(np.float32), guide=R['guide'][k], border=(R['borders'][k] * MM).astype(np.float32), keys=np.array(list(AREAS)))
        print('triangles', len(t), 'points', len(v), '->', work)
