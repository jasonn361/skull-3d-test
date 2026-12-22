"""Step 3b: the front leaflet of the tricuspid and of the mitral valve, with their tendinous cords.

Both free source models (Z-Anatomy and BodyParts3D, which hold the same valve pieces) have only two leaflets of the
tricuspid valve (the posterior and the septal one) and only the posterior leaflet of the mitral valve; the front third
of both valve rings is bare, and no cord goes to the anterior papillary muscle of the right ventricle or to one of the
two papillary muscles of the left. The textbooks give both valves an anterior leaflet (Võ Trường Toản lecture, 7.2.1:
the tricuspid valve's anterior, posterior and septal leaflet for the ventricle's three walls, each papillary muscle
with cords to the leaflets; the mitral valve's anterior leaflet is the large one, the posterior the small one;
TeachMeAnatomy, "The heart valves": three and two cusps, each fixed to the fibrous ring by its base). So they are
built here, from what the model itself leaves for them:

  the base    on the part of the ventricle's mouth that carries no leaflet: a third of the mitral ring (Wikipedia,
              "Mitral valve", after Last's Anatomy: the anterior cusp attaches to one third of the ring and covers
              about two thirds of the opening), and the front of the tricuspid ring
  the edge    along the free edges of the leaflets the model has, GAP off them, at the same depth
  the sheet   the smoothest one between the two (least bending), as thick as the source's leaflets
  the cords   from the free edge to the tips of the papillary muscles beside it, two edge cords joining into one on
              the way, as in the source's own fans; two thicker strut cords further from the edge of the mitral
              leaflet ("Mitral valve": the thickest cords attach further from the free margin). Each papillary muscle
              also gets a few cords to its second leaflet (each serves the two leaflets beside it), where the source
              has none.

Run: /tmp/bvenv/bin/python -I tools/organs/leaflets.py [WORK]      (after room.py: it works on the fitted heart)
Out: WORK/leaflets.npz (tricuspid_anterior, tricuspid_cords, mitral_anterior, mitral_cords), WORK/leaflets_report.json"""
import sys, os, json, time
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay, cKDTree
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import crest_points  # noqa: E402
from room import Fit  # noqa: E402
from sources import WORK as WORK_DEFAULT, BP, load_src, load_bp  # noqa: E402

STEP = 0.00025            # grid of the leaflet's plan
H = 0.0002                # grid of the finished piece
GAP = 0.0012              # between the new leaflet's edge and the leaflets beside it, seen from the atrium
SPACE = 0.0036            # between two cords along the free edge
END = 0.0035              # the first cord's distance from the corner of the leaflet
JOIN = 0.0010             # rounding where a cord meets the sheet
VALVES = {
    'tricuspid': {'valve': 'tricuspid_valve', 'ventricle': 'right_ventricle', 'atrium': 'right_atrium', 'thick': 0.0012, 'cord': (0.00042, 0.00052, 0.00070),
                  'muscles': {'septal': 'Septal papillary muscle of right ventricle', 'anterior': 'Anterior papillary muscle of right ventricle',
                              'posterior': 'Inferior papillary muscle of right ventricle'},
                  # the new leaflet's edge, from its upper corner on: the muscle and its share of the cords
                  'fans': [('septal', 0.28), ('anterior', 0.72)], 'struts': [],
                  # cords the source lacks, to the leaflets it has: (muscle, the corner they stand next to, how many)
                  'extra': [('anterior', 'last', 3)]},
    'mitral': {'valve': 'mitral_valve', 'ventricle': 'left_ventricle', 'atrium': 'left_atrium', 'thick': 0.0013, 'cord': (0.00046, 0.00060, 0.00085),
               'muscles': {'lateral': 'Inferior papillary muscle of left ventricle', 'medial': 'BP:pap_lv'},
               'fans': [('lateral', 0.5), ('medial', 0.5)], 'struts': [('lateral', 0.30), ('medial', 0.70)],
               'extra': [('medial', 'last', 3)]},
}
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-20)


def normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return unit(n)


def threadlike(v, f, radius=0.0025, n=80000):
    """1 where the valve is thread-like round a point (a cord), 0 where it is a sheet"""
    rng = np.random.default_rng(3); a, b, c = (v[f[:, k]] for k in range(3))
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = rng.choice(len(ar), n, p=ar / ar.sum())
    r, s = rng.random((2, n)); m = r + s > 1; r[m], s[m] = 1 - r[m], 1 - s[m]
    pts = a[i] + r[:, None] * (b - a)[i] + s[:, None] * (c - a)[i]
    out = np.zeros(len(v))
    for k, near in enumerate(cKDTree(pts).query_ball_point(v, radius)):
        if len(near) > 5:
            w = np.linalg.eigvalsh(np.cov(pts[near].T)); out[k] = (w[2] - w[1]) / w[2]
    return out


def arc(a):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])


def bend(a, b, c, n=24):
    """a curve from a to c that starts toward b"""
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t ** 2 * c


def ring_line(points, order=4, n=360):
    """The closed line of a valve's ring through the crest points of the chamber's mouth (in the ring's own plan: x, y,
    height): in each direction the crest point next to the line, the line a smooth one (its distance from the middle and
    its height as waves up to `order` round the ring), found by turns. The aorta's root, whose wall is the edge of the left ventricle's mouth too, so
    stays out of the mitral ring."""
    turn = np.arctan2(points[:, 1], points[:, 0]); far = np.hypot(points[:, 0], points[:, 1])
    waves = lambda t: np.stack([np.ones_like(t)] + [g(k * t) for k in range(1, order + 1) for g in (np.cos, np.sin)], 1)   # noqa: E731
    bins = np.floor((turn + np.pi) / (2 * np.pi) * 72).astype(int) % 72
    away = np.abs(points[:, 2]) + 0.3 * np.abs(far - np.median(far))
    for _ in range(12):
        pick = np.array([i[away[i].argmin()] for i in (np.flatnonzero(bins == b) for b in range(72)) if len(i)])
        pick = pick[away[pick] < max(0.0015, 3 * np.median(away[pick]))]
        A = waves(turn[pick]); keep = 1e-3 * np.diag(np.repeat(np.r_[0, np.arange(1, order + 1)], [1] + [2] * order) ** 2.0)
        cr, ch = (np.linalg.solve(A.T @ A + keep, A.T @ q[pick]) for q in (far, points[:, 2]))
        away = np.hypot(far - waves(turn) @ cr, points[:, 2] - waves(turn) @ ch)
    t = np.linspace(-np.pi, np.pi, n, endpoint=False); r = waves(t) @ cr
    return np.stack([r * np.cos(t), r * np.sin(t), waves(t) @ ch], 1), float(np.median(away[pick]))


class Tubes:
    def __init__(self):
        self.p, self.r = [], []

    def add(self, line, r0, r1, step=0.0001):
        s = arc(line); t = np.linspace(0, s[-1], max(2, int(s[-1] / step)))
        self.p.append(np.stack([np.interp(t, s, line[:, k]) for k in range(3)], 1)); self.r.append(np.interp(t, [0, s[-1]], [r0, r1]))

    def field(self, P):
        p, r = np.concatenate(self.p), np.concatenate(self.r)
        d, i = cKDTree(p).query(P, k=6)
        return (d - r[i]).min(1)


def build(name, o, d, fit):
    take = lambda k: (d[k + '__v'].astype(np.float64), d[k + '__f'].astype(np.int64))   # noqa: E731
    v, f = take(o['valve']); wv, wf = take(o['ventricle']); av, af = take(o['atrium'])
    # 1. the ring: the valve's edge toward the atrium gives its plane, the crest of the ventricle's mouth its line
    edge = v[sdf.distance(av, af)(v) < 0.0030]
    c = edge.mean(0); way = np.linalg.svd(edge - c, full_matrices=False)[2][2]
    way = way if way @ (av.mean(0) - c) > 0 else -way
    x = unit(np.cross([0, 1.0, 0], way)); y = np.cross(way, x)
    plan = lambda p: np.stack([(p - c) @ x, (p - c) @ y, (p - c) @ way], 1)     # noqa: E731
    R, off = ring_line(plan(crest_points(wv, wf, c, way, reach=0.030, depth=0.014)))
    # 2. the plan, seen from the atrium: the mouth less what the leaflets already there cover
    half = 0.036; n = int(2 * half / STEP) + 1
    X, Y = np.meshgrid(*[np.linspace(-half, half, n)] * 2, indexing='ij'); G = np.stack([X.ravel(), Y.ravel()], 1)
    mouth = measure.points_in_poly(G, R[:, :2]).reshape(n, n)
    thread = threadlike(v, f); sheet = v[(thread < 0.5)]; S = plan(sheet)
    cov = np.zeros((n, n), bool); i = np.round((S[:, :2] + half) / STEP).astype(int); ok = ((i >= 0) & (i < n)).all(1); cov[tuple(i[ok].T)] = True
    disc = lambda r: np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r               # noqa: E731
    cov = ndimage.binary_closing(np.pad(cov, 12), disc(5))[12:-12, 12:-12]; cov = ndimage.binary_opening(cov, disc(3))
    free = mouth & (ndimage.distance_transform_edt(~cov, sampling=STEP) > GAP)
    free = ndimage.binary_opening(free, disc(7))
    lab, k = ndimage.label(free); free = lab == 1 + np.argmax(ndimage.sum(free, lab, range(1, k + 1)))
    log(name, 'mouth cm2', round(mouth.sum() * STEP ** 2 * 1e4, 2), 'new leaflet cm2 (seen from the atrium)', round(free.sum() * STEP ** 2 * 1e4, 2))
    # 3. its height over the ring's plane: the ring's own height at its base, the neighbours' at its edge, least bending between
    line = max(measure.find_contours(ndimage.gaussian_filter(np.pad(free, 1).astype(float), 3), 0.5), key=len) - 1
    line = line * STEP - half                                                    # its outline
    dense = np.concatenate([np.linspace(a, b, 6)[:-1] for a, b in zip(R, np.roll(R, -1, 0))])
    to_ring, ri = cKDTree(dense[:, :2]).query(line)
    st = cKDTree(S[:, :2]); to_sheet, _ = st.query(line)
    base = to_ring < to_sheet
    # the outline, started in the middle of its base, falls into base and free edge
    turnto = np.roll(np.arange(len(line)), -int(np.flatnonzero(base)[len(np.flatnonzero(base)) // 2]))
    line, base, ri = line[turnto], base[turnto], ri[turnto]
    e0, e1 = np.flatnonzero(~base)[[0, -1]]; base[:] = True; base[e0:e1 + 1] = False
    near = st.query_ball_point(line, 0.0028)
    z = np.array([dense[ri[k], 2] if base[k] else (np.percentile(S[near[k], 2], 30) if len(near[k]) else np.nan) for k in range(len(line))])
    ok = np.isfinite(z); s = arc(line); z = np.interp(s, s[ok], z[ok]); z = ndimage.gaussian_filter1d(z, 6, mode='wrap')
    idx = -np.ones((n, n), int); idx[free] = np.arange(free.sum()); m = free.sum()
    rows = []
    for dx, dy in ((1, 0), (0, 1)):
        a = idx[:n - dx, :n - dy]; b = idx[dx:, dy:]; q = (a >= 0) & (b >= 0); rows.append(np.stack([a[q], b[q]], 1))
    e = np.concatenate(rows); W = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(m, m)).tocsr()
    L = sparse.diags(np.asarray(W.sum(1)).ravel()) - W
    p2 = np.stack([X[free], Y[free]], 1)
    held, at = cKDTree(line).query(p2); rim = held < 0.0004
    pull = sparse.diags(np.where(rim, 1e3, 0.0))
    height = spsolve((L.T @ L + pull).tocsc(), np.where(rim, 1e3 * z[at], 0.0))
    back = lambda q: c + q[:, :1] * x + q[:, 1:2] * y + q[:, 2:] * way           # noqa: E731
    mid = back(np.concatenate([p2, height[:, None]], 1))
    inside = p2[(held > 0.0003) & (np.round(p2 / STEP).astype(int) % 2 == 0).all(1)]; ih = height[(held > 0.0003) & (np.round(p2 / STEP).astype(int) % 2 == 0).all(1)]
    P2 = np.concatenate([line[:-1], inside]); tri = Delaunay(P2).simplices
    tri = tri[measure.points_in_poly(P2[tri].mean(1), line)]                     # its middle surface, up to its smooth outline
    skin = back(np.c_[P2, np.r_[z[:-1], ih]])
    out3 = back(np.concatenate([line, z[:, None]], 1))                           # the outline in space
    # 4. the cords
    r0, r1, r2 = o['cord']
    tips = {}
    for key, src in o['muscles'].items():
        pv = fit.warp(load_bp(BP[src[3:]])[0] if src.startswith('BP:') else load_src(src, WORK)[0]); h = (pv - c) @ way
        top = pv[h > h.max() - 0.003]; tips[key] = (top.mean(0) - 0.0008 * way, pv)
    fedge = out3[e0:e1 + 1]; fs = arc(fedge); inner = mid[cKDTree(mid).query(fedge)[1]]
    flat = cKDTree(p2)

    def leave(p, plan_point, inside=0.0010):
        """where a cord starts in the sheet, and the way it leaves it: on along the sheet, across its edge"""
        near = flat.query(plan_point, k=60)[1]; q = p2[near]; A = np.c_[q - plan_point, np.ones(len(q))]
        g = np.linalg.lstsq(A, height[near], rcond=None)[0][:2]                   # the sheet's slope there
        i = np.argmin(np.linalg.norm(line - plan_point, axis=1)); t = line[(i + 6) % len(line)] - line[i - 6]
        outw = unit(np.array([t[1], -t[0]])); outw = outw if outw @ (plan_point - q.mean(0)) > 0 else -outw
        d3 = unit(outw[0] * x + outw[1] * y + (g @ outw) * way)
        return p - inside * d3, d3

    def fan(tubes, starts, tip, thick=1.0):
        """edge cords [(start, direction), ...] in their order along the edge, joined two by two on the way to the muscle's tip"""
        aim, _ = tips[tip]; across = unit(starts[-1][0] - starts[0][0]) if len(starts) > 1 else x
        pairs = [starts[i:i + 2] for i in range(0, len(starts), 2)]
        for j, pair in enumerate(pairs):
            end = aim + across * 0.0011 * (j - (len(pairs) - 1) / 2)
            m = np.mean([p for p, _ in pair], axis=0); knot = m + 0.52 * (end - m)
            for p, d3 in pair:
                L_ = np.linalg.norm(knot - p); tubes.add(bend(p, p + 0.45 * L_ * d3, knot), r0 * thick, r1 * thick)
            tubes.add(np.linspace(knot, end, 12), r1 * thick * (1.12 if len(pair) > 1 else 1), r2 * thick)

    new, count = Tubes(), {}
    spots = np.arange(END, fs[-1] - END + 1e-9, (fs[-1] - 2 * END) / round((fs[-1] - 2 * END) / SPACE))
    ps = np.stack([np.interp(spots, fs, fedge[:, k]) for k in range(3)], 1); pl = plan(ps)[:, :2]
    starts = [leave(p, q) for p, q in zip(ps, pl)]
    first = plan(fedge[:1])[0, 1] > plan(fedge[-1:])[0, 1]                         # (the edge runs from the upper corner down)
    order = list(range(len(starts))) if first else list(range(len(starts)))[::-1]
    done = 0.0
    for key, share in o['fans']:
        mine = [starts[order[i]] for i in range(len(order)) if done <= (i + 0.5) / len(order) < done + share]; done += share
        fan(new, mine, key); count[key] = len(mine)
    for key, at_ in o['struts']:
        t_ = at_ if first else 1 - at_
        p = np.array([np.interp(t_ * fs[-1], fs, fedge[:, k]) for k in range(3)]); q = plan(p[None])[0, :2]
        inn = q + 0.0065 * unit(p2.mean(0) - q); k = int(flat.query(inn)[1])
        aim = tips[key][0]; s_ = mid[k] - 0.0004 * way
        new.add(bend(s_, s_ + 0.3 * (aim - s_) - 0.002 * way, aim), r1, r2 * 1.05)
    # ... and the missing ones to the leaflets the source has: from their free edge beside the corner
    extra = Tubes()
    corner = {'first': fedge[0] if first else fedge[-1], 'last': fedge[-1] if first else fedge[0]}
    for key, where, k in o['extra']:
        run = fedge if (where == 'first') == first else fedge[::-1]; rs = arc(run)
        starts2 = []
        for s_ in END + 0.0010 + np.arange(k) * SPACE:
            p = np.array([np.interp(s_, rs, run[:, j]) for j in range(3)])
            near = sheet[np.linalg.norm(sheet - p, axis=1).argsort()[:40]]        # (the neighbour's edge there)
            e_ = near.mean(0); d3 = unit(tips[key][0] - e_ - 0.5 * ((tips[key][0] - e_) @ unit(e_ - p)) * unit(e_ - p))
            starts2.append((e_ - 0.0004 * d3, d3))
        fan(extra, starts2, key)
    # 5. solid: the sheet with rounded edges, the cords grown together with it
    out = {}
    P = np.concatenate([mid] + new.p); grid = sdf.Grid(P.min(0), P.max(0), H, pad=0.002)
    ms = sdf.distance(skin, tri); near = sdf.near_mask(grid, P, 0.002)
    a_ = grid.eval(lambda q: ms(q) - o['thick'] / 2, where=near, fill=0.01); b_ = grid.eval(new.field, where=near, fill=0.01)
    fld = np.where(near, sdf.join(a_, b_, JOIN, -1), 0.01); fld = ndimage.gaussian_filter(fld.astype(np.float32), 0.8)
    out[name + '_anterior'] = sdf.keep_big(*sdf.mesh(fld, grid), min_share=0.05)[:2]
    if extra.p:
        P = np.concatenate(extra.p); grid = sdf.Grid(P.min(0), P.max(0), H, pad=0.002); near = sdf.near_mask(grid, P, 0.002)
        fld = ndimage.gaussian_filter(grid.eval(extra.field, where=near, fill=0.01), 0.8)
        out[name + '_cords'] = sdf.mesh(fld, grid)
    length = lambda a: round(float(arc(a)[-1]) * 1000, 1)                         # noqa: E731
    rep = {'ring_off_the_crest_mm': round(off * 1000, 2), 'ring_length_mm': length(np.concatenate([back(R), back(R[:1])])), 'base_mm': length(np.concatenate([out3[e1:], out3[:e0 + 1]])), 'free_edge_mm': length(fedge),
           'height_mm': round(float(max(cKDTree(np.concatenate([out3[e1:], out3[:e0 + 1]])).query(fedge)[0])) * 1000, 1), 'edge_cords': count,
           'cord_lengths_mm': [length(p) for p in new.p[:8]],
           'triangles': {k: int(len(t[1])) for k, t in out.items()}}
    rep['base_share_of_ring'] = round(rep['base_mm'] / rep['ring_length_mm'], 2)
    log(name, rep)
    return out, rep


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    d = np.load(os.path.join(WORK, 'heart_fit.npz')); fit = Fit(os.path.join(WORK, 'room.npz'))
    out, report = {}, {}
    for name, o in VALVES.items():
        made, report[name] = build(name, o, d, fit)
        for k, (v, f) in made.items():
            out[k + '__v'], out[k + '__f'] = v, f.astype(np.int32)
    np.savez_compressed(os.path.join(WORK, 'leaflets.npz'), **out)
    json.dump(report, open(os.path.join(WORK, 'leaflets_report.json'), 'w'), indent=1)
    log('saved')
