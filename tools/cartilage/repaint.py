"""The bones' landmarks for their joint surfaces, and the cards of their joints, painted again as the ground the sheets of
cartilage stand on.

A joint surface shows in three places of the app: as a landmark of its bone ("the articular surface of the patella"), in
the colours of the joint's own card, and as a sheet of cartilage. The first two were painted before there were sheets, from
rough marks of the source or from where the two bones lie near each other, and showed other areas than the sheets do.
joint_areas.py names the landmarks and joints and the sheets that lie on them. This step paints them again on every page
that has the bone, on both sides and at every level, from the finished sheets.

How: points all over the bone's triangles are asked whether they lie under a sheet of that level and how far they are from
its border. A painted area is stored as one number at each corner of the bone's triangles, and its border runs where they
pass nought (js/regions.js), so it is one straight line across each triangle. The numbers written are the ones that bring
that line nearest to the sheet's border and leave the fewest points on its wrong side, the deeper the worse. "missed" in the
report is the area on the wrong side, which is what the bone's own triangles cannot follow.

A landmark keeps its colour, its order, its card and its spots; a spot that is no longer well inside the area moves to the
middle of the piece of it that is nearest. A landmark that is right already (it differs by less than SAME) is let be, so a
second run changes nothing.

Run, once the members' models are written (write_glb.mjs), and again after any tool that paints these landmarks
(tools/joint_marks/build.py, tools/joints/cards.py, tools/pelvis/build_pelvis.py):
    /tmp/bvenv/bin/python tools/cartilage/repaint.py            every page (about two minutes)
    /tmp/bvenv/bin/python tools/cartilage/repaint.py --check    says what it would paint, writes nothing (exit code 1: something)
then tools/relations/painted.py."""
import base64, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
import trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import ConvexHull, cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
import build as B  # noqa: E402  (read and write helpers of the landmark files)
from build import region_from_field  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import decode_runs  # noqa: E402
sys.path.insert(0, HERE)
import joint_areas as J  # noqa: E402

STEP = 0.0005       # m: the points on the bone lie this close together
LINE = 0.00015      # m: the points along the sheets' borders
ROUND = 0.004       # m: the bone's triangles are looked at this far round an area
NEAR = 0.0015       # m: a point this far from the border counts for little when the line is laid
HOLD = 1e-3         # how much each corner's own distance counts beside the points
WRONG = 0.0001      # m: from this depth on a point on the wrong side counts in full
WORSE = 0.001       # m: one that lies so far on the wrong side of the sheet's border counts twice (one 3 mm off ten times)
WHOLE = 4           # a ridge is a thin strip: a hole in it is so much worse than a little paint beside it
ABOUT = 0.02        # a distance to the border may be this share too long (far less work far from it)
FACE = 0.003        # m: points that face opposite ways count as this far apart to either side
SPOT = 0.0005       # m: a spot this far inside the border may stay
SAME = 0.01         # an area that differs from the one there by less than this share of it is let be
OUT = 0.002         # m: so far out from the bone it is asked which neighbour is nearer
PIT = 0.0012        # m: and what the points this close to it say on the mean
STEEP = 1.5         # the way to one thing less the way to another changes about this fast where the two are alike
WIDE = 0.015        # m: a stretch of bone between two sheets is no wider than this to either side
OPEN = np.radians(120.0)        # a ridge has the two pieces beside it on opposite sides: the ways to them open so much
DEEP = 0.003        # m: a ridge rises or sinks no more than this beyond the borders of the two pieces beside it


# ---------------------------------------------------------------- the sheets
class Sheets:
    """Every sheet of every joint member (the detailed models), taken apart by the bone it lies on: (its name without "cart."
    and side, bone) -> pieces, each with its closed shell and points along its border."""

    def __init__(self):
        self.at = {}
        models = os.path.join(B.ROOT, 'models')
        for folder in sorted(d for d in os.listdir(models) if d.endswith('_joint_cartilages')):
            edges = {p['id']: np.asarray(p['edges'], dtype=np.float64)[:, :6] for p in B.read(f'models/{folder}/extra_lines.json')['parts']}
            glb = trimesh.load(os.path.join(models, folder, 'cartilages_full.glb'), process=False).geometry
            for p in B.read(f'models/{folder}/manifest.json')['parts']:
                name = re.sub(r'_[rl]$', '', p['id'][len('cart.'):]); mine = {}
                for b, run in runs(p.get('on_lines') or p['on'], len(edges[p['id']])):
                    mine.setdefault(b, {'line': []})['line'].append(line_points(edges[p['id']][run]))
                g = glb[p['id']]; v, f = np.asarray(g.vertices), np.asarray(g.faces)
                for b, run in runs(p['on'] if isinstance(p['on'], str) else p['on']['full'], len(v)):
                    k = ((f >= run.start) & (f < run.stop)).all(1)
                    mine[b]['shell'] = trimesh.Trimesh(v[run], f[k] - run.start, process=False)
                for b, piece in mine.items():
                    piece['line'] = np.concatenate(piece['line']); self.at.setdefault((name, b), []).append(piece)

    def of(self, names, bone):
        return [p for n in names for p in self.at.get((n, bone), [])]


def runs(on, n):
    """[(bone, slice)]: a part's points or border lines, bone by bone (manifest "on" and "on_lines")."""
    if isinstance(on, str):
        return [(on, slice(0, n))]
    out, a = [], 0
    for b, c in on:
        out.append((b, slice(a, a + c))); a += c
    return out


def line_points(e):
    a, b = e[:, :3], e[:, 3:]
    n = np.maximum(1, np.ceil(np.linalg.norm(b - a, axis=1) / LINE).astype(int))
    k = np.repeat(np.arange(len(e)), n); x = np.concatenate([(np.arange(c) + 0.5) / c for c in n])[:, None]
    return a[k] + (b[k] - a[k]) * x


def ground(pieces):
    """A function of points on a bone and the way it faces there: how far they are from the border of the ground of these
    pieces (below nought inside)."""
    parts = [(cKDTree(p['line']), p['shell']) for p in pieces]

    def far(x, n):
        out = np.full(len(x), np.inf)
        for tree, s in parts:
            lo, hi = s.bounds; i = np.where(((x > lo) & (x < hi)).all(1))[0]; d = tree.query(x, eps=ABOUT)[0]
            if len(i):
                d[i[s.contains(x[i])]] *= -1
            out = np.minimum(out, d)
        return out
    return far


def trimmed(far, cut):
    """The part of an area that lies on the inner side of a cut, a second measure of the same kind (looked at only where it
    can matter: in the area and close round it)."""
    def both(x, n):
        d = far(x, n); i = np.where(d < 4 * NEAR)[0]
        if len(i):                                      # (the mean of the points close by: the wall of a small pit faces elsewhere)
            c = np.append(cut(x[i], n[i]), 0.0); r, k = cKDTree(x[i]).query(x[i], k=min(16, len(i)), distance_upper_bound=PIT)
            r, k = r.reshape(len(i), -1), k.reshape(len(i), -1); d[i] = np.maximum(d[i], c[k].sum(1) / np.isfinite(r).sum(1))
        return d
    return both


def nearer(these, those):
    """A cut half way between two clouds of points, asked a little way out from the bone: a surface belongs to the
    neighbour it faces, not to the one round the corner that is as near."""
    def cut(x, n):
        y = x + n * OUT
        return (these.query(y, eps=ABOUT / 4)[0] - those.query(y, eps=ABOUT / 4)[0]) / STEEP
    return cut


def points_of(pieces):
    return cKDTree(np.concatenate([trimesh.sample.sample_surface(p['shell'], 2000, seed=1)[0] for p in pieces]))


# ---------------------------------------------------------------- the areas
def names_of(rule):
    return rule if isinstance(rule, tuple) else rule['sheets']


def partners(sheet, bone):
    return [b if a == bone else a for a, b in J.MEETS[sheet] if bone in (a, b)]


def area(S, rule, bone, meshes):
    """The area a rule asks for on a bone's detailed model: (the boxes it lies in, a function: how far points are from its
    border, below nought inside). None: the bone carries none of these sheets. meshes: the page's detailed models."""
    base, s = B.content_id(bone), bone[len(B.content_id(bone)):]
    names = names_of(rule); pieces = S.of(names, bone)
    if not pieces:
        return None
    boxes = [p['shell'].bounds for p in pieces]; on = ground(pieces)
    if isinstance(rule, tuple):
        return boxes, on
    if 'facing' in rule or 'pairs' in rule:
        took, cut = [], []
        for n in names:
            mine = S.of((n,), bone); every = partners(n, base)
            asked = [b for b in every if (b in rule['facing'] if 'facing' in rule else (base, b) in rule['pairs'] or (b, base) in rule['pairs'])]
            if not mine or not asked:
                continue
            tree = lambda bones: points_of([p for b in bones for side in (('', '_r', '_l') if not s else ('', s)) for p in S.of(J.ACROSS.get(n, (n,)), b + side)])  # noqa: E731
            rest = [b for b in every if b not in asked]
            took.append(mine); cut.append((tree(asked), tree(rest)) if rest else None)
        if not took:
            return None

        gs = [ground(m) if c is None else trimmed(ground(m), nearer(*c)) for m, c in zip(took, cut)]
        return [p['shell'].bounds for m in took for p in m], lambda x, n: np.min([g(x, n) for g in gs], axis=0)
    if 'touching' in rule:
        part, gap = rule['touching']; ms = [m['mesh'] for k, m in meshes.items() if B.content_id(k) == part]
        tree = cKDTree(np.concatenate([trimesh.sample.sample_surface(m, int(m.area / STEP ** 2), seed=1)[0] for m in ms]))
        return boxes + [m.bounds for m in ms], lambda x, n: np.minimum(on(x, n), tree.query(x, eps=ABOUT)[0] - gap)
    if 'toward' in rule:
        a, b = (np.array(p) * [-1 if s == '_l' else 1, 1, 1] for p in rule['toward']); n = (b - a) / np.linalg.norm(b - a)
        return boxes, trimmed(on, lambda x, _: (x - (a + b) / 2) @ n)
    if 'grown' in rule:
        return [(lo - rule['grown'], hi + rule['grown']) for lo, hi in boxes], lambda x, n: on(x, n) - rule['grown']
    if 'stretch' in rule:
        a, b = (np.concatenate([p['line'] for p in S.of((n,), bone)]).mean(0) for n in names); L = np.linalg.norm(b - a); u = (b - a) / L

        def far(x, _):
            t = (x - a) @ u; r = np.linalg.norm(x - a - t[:, None] * u, axis=1)
            return np.maximum.reduce([rule['stretch'][0] - t, t - (L - rule['stretch'][1]), r - WIDE])
        return [(np.minimum(a, b) - WIDE, np.maximum(a, b) + WIDE)], far
    # the strip between the two pieces of a sheet: each on another side, and (seen on the plane the two lie in together)
    # inside a cord laid round both
    s, line = pieces[0]['shell'], pieces[0]['line']; m = line.mean(0)
    c = connected_components(coo_matrix((np.ones(3 * len(s.faces)), s.faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2).T), shape=(len(s.vertices),) * 2), directed=False)[1]
    two = [s.vertices[c == k] for k in np.argsort(-np.bincount(c))[:2]]
    side = np.argmin([cKDTree(t).query(line)[0] for t in two], axis=0); lines = [cKDTree(line[side == k]) for k in (0, 1)]
    u = two[1].mean(0) - two[0].mean(0); u /= np.linalg.norm(u); w = np.linalg.svd((line - m) - np.outer((line - m) @ u, u))[2][0]
    axes = np.array([u, w, np.cross(u, w)]).T; q = (line - m) @ axes; cord = ConvexHull(q[::5, :2]).equations; lo, hi = q[:, 2].min() - DEEP, q[:, 2].max() + DEEP

    def far(x, n):
        (d0, i0), (d1, i1) = (t.query(x) for t in lines); a, b = (t.data[i] - x for t, i in zip(lines, (i0, i1))); y = (x - m) @ axes
        turn = np.arccos(np.clip((a * b).sum(1) / np.maximum(d0 * d1, 1e-12), -1, 1))
        return np.maximum.reduce([(OPEN - turn) * (d0 + d1) / 2, (y[:, :2] @ cord[:, :2].T + cord[:, 2]).max(1), lo - y[:, 2], y[:, 2] - hi, -on(x, n)])
    return boxes, far


# ---------------------------------------------------------------- painting
def points_on(v, f):
    """Points STEP apart all over these triangles: their triangle, their weights at its corners, the area each stands for."""
    tri, w, a = [], [], []
    A = v[f[:, 1]] - v[f[:, 0]]; C = v[f[:, 2]] - v[f[:, 0]]
    area = np.linalg.norm(np.cross(A, C), axis=1) / 2
    side = np.maximum.reduce([np.linalg.norm(A, axis=1), np.linalg.norm(C, axis=1), np.linalg.norm(A - C, axis=1)])
    for t in range(len(f)):
        n = max(1, int(np.ceil(side[t] / STEP)))
        i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel()
        m = i + j < n; up = np.stack([(i[m] + 1 / 3) / n, (j[m] + 1 / 3) / n], 1)
        m = i + j < n - 1; lo = np.stack([(i[m] + 2 / 3) / n, (j[m] + 2 / 3) / n], 1)
        q = np.concatenate([up, lo])
        tri.append(np.full(len(q), t)); w.append(np.column_stack([1 - q.sum(1), q])); a.append(np.full(len(q), area[t] / len(q)))
    return np.concatenate(tri), np.concatenate(w), np.concatenate(a)


def stored(mark, f):
    """A stored area of one level: its number at the three corners of every triangle of the bone (above nought outside)."""
    t = np.asarray(decode_runs(mark['t']), dtype=np.int64); g = np.frombuffer(base64.b64decode(mark['g']), dtype=np.int8).astype(np.float64)
    out = np.full((len(f), 3), 127.0)
    out[t] = g.reshape(-1, 3) if len(g) == 3 * len(t) else g[np.unique(f[t], return_inverse=True)[1].reshape(-1, 3)]
    return out


def points_near(bone, boxes):
    """Points all over the bone's triangles in and close round these boxes: the triangles, for each point its triangle among
    them, its weights at the corners, the area it stands for, its place, the way the bone faces there."""
    v, f = bone['v'], bone['f']; lo, hi = v[f].min(1), v[f].max(1)
    take = np.where(np.any([((lo < b + ROUND) & (hi > a - ROUND)).all(1) for a, b in boxes], axis=0))[0]
    tri, w, a = points_on(v, f[take]); p = np.einsum('ij,ijk->ik', w, v[f[take]][tri])
    n = np.cross(v[f[take, 1]] - v[f[take, 0]], v[f[take, 2]] - v[f[take, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-30
    return take, tri, w, a, p, n[tri]


def carried(bone, far, boxes):
    """An area of the detailed model as a lighter model of the same bone has it: how far a point is from the border is what
    the points of the detailed model close to it say that face the same way. (The light models' own sheets are not asked:
    some have lost a small facet, or run two into one.)"""
    *_, p, n = points_near(bone, boxes); d = far(p, n); tree = cKDTree(np.column_stack([p, n * FACE]))

    def there(x, n):
        r, i = tree.query(np.column_stack([x, n * FACE]), k=6, eps=ABOUT); w = 1 / (r ** 2 + STEP ** 2)
        return (w * d[i]).sum(1) / w.sum(1)
    return there


def lay(M, d, a, own):
    """The numbers at the corners. M: what each point takes from them, d: how far it really is from the border, a: its weight,
    own: the corners' own distances. First the line that comes nearest to the border (least squares), then from there the
    least of what lies on the wrong side, by its depth: the sum of log(1 + exp(-depth on the right side / WRONG)), step by
    step from the parabola that lies on it from above (so every step comes nearer) or, where it does, the one that touches it."""
    near = a * np.exp(-(d / NEAR) ** 2); hold = diags(np.full(len(own), HOLD))
    g = spsolve((M.T @ diags(near) @ M + hold).tocsc(), M.T @ (near * d) + HOLD * own)
    near, hold, h = near * (0.2 / NEAR) ** 2, hold * (0.2 / NEAR) ** 2, HOLD * (0.2 / NEAR) ** 2; side = np.where(d < 0, -1.0, 1.0)

    def price(g):
        m = M @ g
        return (a * np.logaddexp(0, -side * m / WRONG)).sum() + ((near * (m - d) ** 2).sum() + h * ((g - own) ** 2).sum()) / 2
    now = price(g)
    for _ in range(40):
        m = M @ g; z = side * m / WRONG; q = 1 / (1 + np.exp(np.clip(z, -40, 40)))
        slope = M.T @ (near * (m - d) - a * q * side / WRONG) + h * (g - own); was = now
        for bend in (q * (1 - q), np.where(np.abs(z) < 1e-3, 0.25, np.tanh(z / 2) / (2 * np.where(z == 0, 1, z)))):
            to = g - spsolve((M.T @ diags(a * bend / WRONG ** 2 + near) @ M + hold).tocsc(), slope); then = price(to)
            if then < now:
                g, now = to, then
                break
        if now > was * (1 - 1e-3):
            break
    return g


def packed(bone, g):
    """The area as it is stored: its triangles and one byte at each of their corners."""
    t = (g[bone['f']] < 0).any(1)
    return region_from_field(bone, g / np.abs(g[bone['f'][t]]).max(), soft_mm=1000) if t.any() else None


def apart(bone, one, two):
    """How much of the bone two stored areas show otherwise."""
    v, f = bone['v'], bone['f']; a, b = stored(one, f), stored(two, f); t = np.where((a < 0).any(1) | (b < 0).any(1))[0]
    tri, w, size = points_on(v, f[t])
    return float(size[((w * a[t][tri]).sum(1) < 0) != ((w * b[t][tri]).sum(1) < 0)].sum())


def fit(bone, far, boxes, whole=1):
    """The painted area of one level: a number at each point of the bone (m, below nought inside), its size, what it misses,
    the size it ought to have. whole: how much worse a hole in it is than paint beside it."""
    v, f = bone['v'], bone['f']; take, tri, w, a, p, n = points_near(bone, boxes)
    d = far(p, n)
    # (the corners of the bone's triangles: a corner that the model holds several times, once for each fold, is one)
    used, c = np.unique(f[take], return_inverse=True); c = c.reshape(-1, 3)
    at, one = np.unique(np.round(v[used], 6), axis=0, return_inverse=True); one = one.ravel()
    face = np.zeros_like(at); np.add.at(face, one, bone['n'][used]); face /= np.linalg.norm(face, axis=1)[:, None] + 1e-30
    own = np.clip(far(at, face), -0.05, 0.05)
    M = coo_matrix((w.ravel(), (np.repeat(np.arange(len(p)), 3), one[c[tri]].ravel())), shape=(len(p), len(at))).tocsr()
    # only the triangles close to the border and their neighbours are in question; of the points far from it one in four is asked
    far_off = np.abs(d) > 2 * NEAR; some = np.zeros(len(at), bool); some[one[c[tri[~far_off]]]] = True; asked = some[one[c]].any(1)[tri]
    share = np.where(far_off, np.where(np.arange(len(d)) % 4, 0, 4), 1); k = np.where(asked & (share > 0))[0]; free = np.unique(one[c[tri[k]]])
    g = own.copy()
    if len(k):
        weight = np.where(d < 0, whole, 1) * np.minimum(1 + (d / WORSE) ** 2, 10) * a * share / a.max(); g[free] = lay(M[k][:, free], d[k], weight[k], own[free])
    inside = M @ g < 0
    out = np.full(len(v), np.abs(own).max()); out[used] = g[one]
    return out, float(a[inside].sum()), float(a[inside != (d < 0)].sum()), float(a[d < 0].sum())


class Painted:
    """A painted area of the detailed model as points: which lie in it, how deep, and which make one piece together."""

    def __init__(self, bone, g):
        v, f = bone['v'], bone['f']; t = np.where((g[f] < 0).any(1))[0]; t = np.where(np.isin(f, np.unique(f[t])).any(1))[0]
        tri, w, _ = points_on(v, f[t]); p = np.einsum('ij,ijk->ik', w, v[f[t]][tri]); inside = (w * g[f[t]][tri]).sum(1) < 0
        n = np.einsum('ij,ijk->ik', w, bone['n'][f[t]][tri]); self.n = (n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12))[inside]
        self.p = p[inside]; self.all = cKDTree(p); self.deep = np.zeros(len(p)); self.deep[inside] = cKDTree(p[~inside]).query(self.p)[0]
        pairs = cKDTree(self.p).query_pairs(2 * STEP, output_type='ndarray')
        self.piece = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(self.p),) * 2), directed=False)[1]
        self.tree, self.depth = cKDTree(self.p), self.deep[inside]

    def holds(self, p):
        """Whether a place lies well inside."""
        return self.deep[self.all.query(p)[1]] > SPOT

    def middle(self, p):
        """The middle of the piece that is nearest to a place (its point farthest from the border), and the way the bone
        faces there."""
        i = np.where(self.piece == self.piece[self.tree.query(p)[1]])[0]; k = i[np.argmax(self.depth[i])]
        return B.r5(self.p[k]), [round(float(x), 3) for x in self.n[k]]


def job(arg):
    """All landmarks of one bone on one page (model: the page whose model has the bone. The ribs' page colours their joints
    on the vertebrae too)."""
    rid, model, bone, ids, L, marks = arg; S = SHEETS; out = []; full = B.meshes(model, 'full')[bone]
    for at in ids:
        base = at.split('@')[0]; rule = J.CARDS.get(base) or J.LANDMARKS[base]; l, mark = dict(L[at]), {k: v for k, v in marks[at].items()}
        got = area(S, rule, bone, B.meshes(model, 'full'))
        if not got:
            out.append((at, None, None, f'{rid} {at}: no such cartilage on it, let be')); continue
        boxes, far = got; g, text, differs = {}, [], False; light = carried(full, far, boxes); whole = WHOLE if 'ridge' in rule else 1
        for lv in B.LEVELS:
            m = B.meshes(model, lv)[bone]
            g[lv], size, missed, want = fit(m, light if lv != 'full' else far, boxes, whole); new = packed(m, g[lv])
            if new is None:
                text.append(f'{lv} lost, let be'); continue
            text.append(f'{lv} {size * 1e6:.0f}' + (f' (missed {missed * 1e6:.1f})' if missed > 0.03 * want else ''))
            differs |= lv not in mark or apart(m, new, mark[lv]) > SAME * want; mark[lv] = new
            if lv == 'full':
                mark['mm2'] = round(size * 1e6)
        if not differs:
            continue
        now = Painted(full, g['full']); spots = []
        for s in marks[at]['a']:
            s = s if now.holds(s[:3]) else sum(now.middle(s[:3]), [])
            if s not in spots:
                spots.append(s)
        mark['a'] = spots
        if not now.holds(l['p']):
            l['p'], l['n'] = now.middle(l['p']); l.pop('raw_gap_mm', None)     # (how far the source's own name spot lies from the bone: it is not at this place)
            l['lod_gap_mm'] = {lv: round(float(trimesh.proximity.closest_point(B.meshes(model, lv)[bone]['mesh'], [l['p']])[1][0]) * 1000, 2) for lv in ('medium', 'low')}
        out.append((at, l, mark, f'{rid} {at}: was {marks[at]["mm2"]:.0f} mm2, now ' + ', '.join(text)))
    return out


def home_of(rid):
    """The folder of a page's landmarks and the files of its painted areas (the skull has one for each level)."""
    home = 'models/skull' if rid == 'skull' else B.model_paths(rid)[1]
    return home, {lv: f'{home}/landmark_regions{"_" + lv if rid == "skull" else ""}.json' for lv in B.LEVELS}


def write_as_it_was(d, p):
    """One landmark file, in the layout it has: one line, or a line for each landmark."""
    one_line = open(os.path.join(B.ROOT, p), encoding='utf-8').read().count('\n') < 2
    (B.write if one_line else B.write_landmarks)(d, p)


def follow(cards):
    """The pelvis page's own items that hang on a repainted landmark, made again by the tool that makes them."""
    sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
    import build_pelvis as P
    records, marks, _ = P.build_landmarks(P.load_meshes())
    new = {l['id']: l for l in records if l.get('card') in cards}
    L, R = B.read('models/pelvis/landmarks.json'), B.read('models/pelvis/landmark_regions.json')
    if set(new) - {l['id'] for l in L['landmarks']} or {l['card'] for l in new.values()} != set(cards):
        sys.exit(f'the pelvis page and its tool do not have the same items: {sorted(new)}')
    L['landmarks'] = [new.get(l['id'], l) for l in L['landmarks']]
    R['marks'].update({k: marks[k] for k in new})
    write_as_it_was(L, 'models/pelvis/landmarks.json')
    B.write(R, 'models/pelvis/landmark_regions.json')
    print('pelvis, made again:', ', '.join(sorted(new)))


def main(check=False, only=''):
    global SHEETS
    SHEETS = Sheets(); pages, jobs, done = {}, [], set()
    for rid in B.BONE_REGIONS:
        home, files = home_of(rid)
        if not all(os.path.exists(os.path.join(B.ROOT, p)) for p in files.values()):
            continue
        L = B.read(f'{home}/landmarks.json'); R = {p: B.read(p) for p in dict.fromkeys(files.values())}
        by = {l['id']: l for l in L['landmarks']}
        marks = {k: {x: y for p in R.values() for x, y in p['marks'].get(k, {}).items()} for k in by if k in next(iter(R.values()))['marks']}
        bones = {}
        for k in marks:
            base = k.split('@')[0]
            if (base in J.CARDS or base in J.LANDMARKS) and only in rid + ' ' + k:
                bones.setdefault(by[k]['part'], []).append(k); done.add(base)
        pages[rid] = (home, L, R)
        for b, ids in bones.items():
            model = rid if b in B.meshes(rid, 'full') else B.bone_home(b)
            for lv in B.LEVELS:
                B.meshes(model, lv)                    # (read once, before the work is shared out)
            jobs.append((rid, model, b, ids, by, {k: m for k, m in marks.items() if by[k]['part'] == b}))
    lost = (set(J.CARDS) | set(J.LANDMARKS)) - done
    if lost and not only:
        sys.exit(f'on no page: {sorted(lost)}')
    jobs.sort(key=lambda j: -len(j[3])); changed = {}
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count()), mp_context=get_context('fork')) as pool:
        for (rid, *_), found in zip(jobs, pool.map(job, jobs)):
            for k, l, mark, text in found:
                print(text)
                if mark:
                    changed.setdefault(rid, {})[k] = (l, mark)
    if not check:
        for rid, new in changed.items():
            home, L, R = pages[rid]
            L['landmarks'] = [new[l['id']][0] if l['id'] in new else l for l in L['landmarks']]
            write_as_it_was(L, f'{home}/landmarks.json')
            for p, r in R.items():
                for k, (_, mark) in new.items():
                    r['marks'][k] = {x: mark[x] for x in r['marks'][k]}
                B.write(r, p)
        if 'hip_bone.symphysial_surface@hip_bone_r' in changed.get('pelvis', {}) or 'hip_bone.symphysial_surface' in changed.get('pelvis', {}):
            follow(J.FOLLOW)
    n = sum(map(len, changed.values()))
    print(f'{n} of {sum(len(j[3]) for j in jobs)} areas ' + ('would be painted again' if check else 'painted again'))
    return n


if __name__ == '__main__':
    flags = sys.argv[1:]; check = '--check' in flags; only = next((a for a in flags if not a.startswith('--')), '')
    n = main(check, only)
    sys.exit(1 if check and n else 0)
