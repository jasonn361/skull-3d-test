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
from scipy.spatial import cKDTree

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
FAST = 1e3          # and where it is to stay
WRONG = 0.0001      # m: from this depth on a point on the wrong side counts in full
WORSE = 0.001       # m: one that lies so far on the wrong side of the sheet's border counts twice (one 3 mm off ten times)
SPECK = 5e-8        # m2: a spot of the area away from its place that is smaller than this is let be
ABOUT = 0.02        # a distance to the border may be this share too long (far less work far from it)
FACE = 0.003        # m: points that face opposite ways count as this far apart to either side
SPOT = 0.0005       # m: a spot this far inside the border may stay
SAME = 0.01         # an area that differs from the one there by less than this share of it is let be
EXTRA = ('under', 'typical_area', 'ellipse')        # what an area may have besides (tools/landmark_levels: order.py, shapes.py)
OUT = 0.002         # m: so far out from the bone it is asked which neighbour is nearer
PIT = 0.0012        # m: and what the points this close to it say on the mean
STEEP = 1.5         # the way to one thing less the way to another changes about this fast where the two are alike
HOLE = 0.002        # m: a facet known by the way it faces (FACES of joint_areas.py) has a place if most of what is this close does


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


def facet(bone, way, wide):
    """A cut along the edge of a facet that is known by the way it faces (a small pit in it is part of it)."""
    v, f, way = bone['v'], bone['f'], np.array(way) / np.linalg.norm(way); tri, w, _ = points_on(v, f); p = np.einsum('ij,ijk->ik', w, v[f][tri])
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-30
    c = np.where(n[tri] @ way > np.cos(np.radians(wide)), -1.0, 1.0); tree = cKDTree(p)
    c = np.array([c[i].mean() for i in tree.query_ball_point(p, HOLE)]) * HOLE * np.pi / 4       # (so much for each m from a straight edge)
    return lambda x, _: c[tree.query(x)[1]]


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
            rest = [b for b in every if b not in asked]; took.append(mine); far_one, way, wide = J.FACES.get((n, base), (None, 0, 0))
            if rest and [far_one] in (asked, rest):
                edge = facet(meshes[bone], np.array(way) * [-1 if s == '_l' else 1, 1, 1], wide); cut.append(edge if asked == [far_one] else lambda x, m, edge=edge: -edge(x, m))
            else:
                cut.append(nearer(tree(asked), tree(rest)) if rest else None)
        if not took:
            return None
        gs = [ground(m) if c is None else trimmed(ground(m), c) for m, c in zip(took, cut)]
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


# ---------------------------------------------------------------- painting
def points_on(v, f, step=STEP):
    """Points about a step apart all over these triangles: their triangle, their weights at its corners, the area each
    stands for. (As many as the triangle's area asks for, spread by a rule that leaves no gaps: a long thin one gets few.)"""
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    many = np.maximum(1, np.ceil(area / step ** 2)).astype(int); tri = np.repeat(np.arange(len(f)), many)
    k = np.arange(len(tri)) - np.repeat(np.cumsum(many) - many, many)
    a, b = (0.5 + tri * 0.31830989 + k * 0.7548776662466927) % 1, (0.5 + tri * 0.36787944 + k * 0.5698402909980532) % 1
    over = a + b > 1; a[over], b[over] = 1 - a[over], 1 - b[over]; one = many[tri] == 1; a[one] = b[one] = 1 / 3
    return tri, np.column_stack([1 - a - b, a, b]), (area / many)[tri]


def stored(mark, f):
    """A stored area of one level: its number at the three corners of every triangle of the bone (above nought outside)."""
    t = np.asarray(decode_runs(mark['t']), dtype=np.int64); g = np.frombuffer(base64.b64decode(mark['g']), dtype=np.int8).astype(np.float64)
    out = np.full((len(f), 3), 127.0)
    out[t] = g.reshape(-1, 3) if len(g) == 3 * len(t) else g[np.unique(f[t], return_inverse=True)[1].reshape(-1, 3)]
    return out


def points_near(bone, boxes, step=STEP):
    """Points all over the bone's triangles in and close round these boxes: the triangles, for each point its triangle among
    them, its weights at the corners, the area it stands for, its place, the way the bone faces there."""
    v, f = bone['v'], bone['f']; lo, hi = v[f].min(1), v[f].max(1)
    take = np.where(np.any([((lo < b + ROUND) & (hi > a - ROUND)).all(1) for a, b in boxes], axis=0))[0]
    tri, w, a = points_on(v, f[take], step); p = np.einsum('ij,ijk->ik', w, v[f[take]][tri])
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


def lay(M, d, a, own, tight):
    """The numbers at the corners. M: what each point takes from them, d: how far it really is from the border, a: its weight,
    own: the corners' own distances, tight: how much each of these counts. First the line that comes nearest to the border
    (least squares), then from there the least of what lies on the wrong side, by its depth: the sum of
    log(1 + exp(-depth on the right side / WRONG)), step by step from the parabola that lies on it from above (so every step
    comes nearer) or, where it does, the one that touches it."""
    near = a * np.exp(-(d / NEAR) ** 2)
    g = spsolve((M.T @ diags(near) @ M + diags(tight)).tocsc(), M.T @ (near * d) + tight * own)
    near, h = near * (0.2 / NEAR) ** 2, tight * (0.2 / NEAR) ** 2; hold = diags(h); side = np.where(d < 0, -1.0, 1.0)

    def price(g):
        m = M @ g
        return (a * np.logaddexp(0, -side * m / WRONG)).sum() + ((near * (m - d) ** 2).sum() + (h * (g - own) ** 2).sum()) / 2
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


def fit(bone, far, boxes, step=STEP, clean=0.0):
    """The painted area of one level: a number at each point of the bone (m, below nought inside), its size, what it misses,
    the size it ought to have. clean: no spot further than this (m) from where the area ends (0: such spots of a large
    triangle are let be)."""
    v, f = bone['v'], bone['f']; take, tri, w, a, p, n = points_near(bone, boxes, step)
    d = far(p, n)
    # (the corners of the bone's triangles: a corner that the model holds several times, once for each fold, is one)
    used, c = np.unique(f[take], return_inverse=True); c = c.reshape(-1, 3)
    at, one = np.unique(np.round(v[used], 6), axis=0, return_inverse=True); one = one.ravel()
    face = np.zeros_like(at); np.add.at(face, one, bone['n'][used]); face /= np.linalg.norm(face, axis=1)[:, None] + 1e-30
    # (a corner lies no deeper and no further out than the points round it: at a sharp edge it faces neither the one way nor the
    # other, and may find an area that is not its own)
    own, low, high, round_it = np.clip(far(at, face), -0.05, 0.05), np.full(len(at), np.inf), np.full(len(at), -np.inf), one[c[tri]]
    np.minimum.at(low, round_it, d[:, None]); np.maximum.at(high, round_it, d[:, None]); own = np.where(low <= high, np.minimum(np.maximum(own, low), high), own)
    M = coo_matrix((w.ravel(), (np.repeat(np.arange(len(p)), 3), one[c[tri]].ravel())), shape=(len(p), len(at))).tocsr()
    # only the triangles close to the border and their neighbours are in question, and those round a corner with both sides of it
    # round itself (where an area ends at a sharp edge no point need lie close to its border); of the other points one in four is asked
    both = (low < 0) & (high > 0); some = both.copy(); some[one[c[tri[np.abs(d) < 2 * NEAR]]]] = True; asked = some[one[c]].any(1)
    share = np.where((np.abs(d) < 2 * NEAR) | both[one[c]].any(1)[tri], 1, np.where(np.arange(len(d)) % 4, 0, 4)); k = np.where(asked[tri] & (share > 0))[0]; free = np.unique(one[c[tri[k]]])
    g = own.copy()
    if len(k):
        weight = np.minimum(1 + (d / WORSE) ** 2, 10) * a * share / a.max(); tight = np.full(len(at), HOLD)
        for _ in range(3):
            g[free] = lay(M[k][:, free], d[k], weight[k], own[free], tight[free]); odd = free[((g < 0) & (low > 0) | (g > 0) & (high < 0))[free] & (tight[free] == HOLD)]
            if not len(odd):
                break
            tight[odd] = FAST                           # (inside, with nothing but outside round it, or the other way round: a speck. It keeps its own distance)
        for much in (10, 100, 1000) if clean else ():     # (a corner drawn far below nought for the border's sake shows again on the triangles behind it)
            stray = np.where((M @ g < 0) & (d > clean))[0]
            if a[stray].sum() < SPECK:
                break
            k = np.union1d(k, stray); free = np.unique(one[c[tri[k]]]); weight[stray] = much * a[stray] / a.max(); g[free] = lay(M[k][:, free], d[k], weight[k], own[free], tight[free])
    inside = M @ g < 0
    out = np.full(len(v), np.abs(own).max()); out[used] = g[one]
    return out, float(a[inside].sum()), float(a[inside != (d < 0)].sum()), float(a[d < 0].sum())


def tidied(bone, far, boxes, clean, step=STEP):
    """fit(), and once more for an area with a spot further than clean (m) from its place, now with an eye on the triangles
    round it."""
    got = fit(bone, far, boxes, step); wide = [(lo - 2 * clean, hi + 2 * clean) for lo, hi in boxes]
    take, tri, w, a, p, n = points_near(bone, wide, step); shown = (w * got[0][bone['f'][take]][tri]).sum(1) < 0
    return fit(bone, far, wide, step, clean) if a[shown & (far(p, n) > clean)].sum() >= SPECK else got


class Painted:
    """A painted area of the detailed model as points: which lie in it, how deep, and which make one piece together. (g: its
    numbers at the corners of the model, or as stored() gives them)"""

    def __init__(self, bone, g):
        v, f = bone['v'], bone['f']; g = g[f] if g.ndim == 1 else g; t = np.where((g < 0).any(1))[0]; t = np.where(np.isin(f, np.unique(f[t])).any(1))[0]
        tri, w, _ = points_on(v, f[t]); p = np.einsum('ij,ijk->ik', w, v[f[t]][tri]); inside = (w * g[t][tri]).sum(1) < 0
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


def renew(where, l, old, model, bone, got, asked=B.LEVELS, same=SAME, clean=0.0):
    """One landmark with its area painted again on every level, and its spots and its pin moved where they no longer lie well
    inside: (its record, its area, what to say). No record and no area: it is right already. l, old: its record and area as
    they are; model: the page whose model has the bone; got: the boxes the new area lies in, a function: how far points of
    the detailed model are from its border; asked: the levels that say whether it is right already, same: how much of it may
    differ there; clean: as fit() has it."""
    boxes, far = got; full = B.meshes(model, 'full')[bone]; light = carried(full, far, boxes); l, mark, g, text, differs = dict(l), dict(old), {}, [], False
    for lv in B.LEVELS:
        m = B.meshes(model, lv)[bone]
        how = (m, light if lv != 'full' else far, boxes); g[lv], size, missed, want = tidied(*how, clean) if clean else fit(*how); new = packed(m, g[lv])
        if new is None:
            text.append(f'{lv} lost, let be'); continue
        text.append(f'{lv} {size * 1e6:.0f}' + (f' (missed {missed * 1e6:.1f})' if missed > 0.03 * want else ''))
        differs |= 't' not in mark.get(lv, {}) or lv in asked and apart(m, new, mark[lv]) > same * want; mark[lv] = new
        if lv == 'full':
            mark['mm2'] = round(size * 1e6)
    text = f'{where}: was {old["mm2"]:.0f} mm2, now ' + ', '.join(text)
    if not differs:
        return None, None, text
    now = Painted(full, g['full']); spots = []
    for s in old['a']:
        s = s if now.holds(s[:3]) else sum(now.middle(s[:3]), [])
        if s not in spots:
            spots.append(s)
    mark['a'] = spots; l.pop('region', None)              # (what was a line drawn over the bone is an area on it now)
    if not now.holds(l['p']):
        pin(l, now, model, bone)
    return l, mark, text


def pin(l, area, model, part):
    """A landmark's pin put on the middle of its area (its piece nearest to where the pin is)."""
    l['p'], l['n'] = area.middle(l['p']); pinned(l, model, part)


def pinned(l, model, part):
    """What a landmark's record says of its pin, after it was put at another place."""
    l.pop('raw_gap_mm', None)       # (how far the source's own name spot lies from the bone: it is not at this place)
    l['lod_gap_mm'] = {lv: round(float(trimesh.proximity.closest_point(B.meshes(model, lv)[part]['mesh'], [l['p']])[1][0]) * 1000, 2) for lv in ('medium', 'low')}


def job(arg):
    """All landmarks of one bone on one page (model: the page whose model has the bone. The ribs' page colours their joints
    on the vertebrae too)."""
    sys.path.insert(0, os.path.join(HERE, '..', 'landmark_levels')); import tidy          # noqa: E401, E702 (here: it builds on this file)
    rid, model, bone, ids, L, marks = arg; out = []
    for at in ids:
        base = at.split('@')[0]; rule = J.CARDS.get(base) or J.LANDMARKS[base]; got = area(SHEETS, rule, bone, B.meshes(model, 'full'))
        out.append((at, *tidy.painted(f'{rid} {at}', L[at], marks[at], model, bone, got, asked=B.LEVELS)) if got else (at, None, None, f'{rid} {at}: no such cartilage on it, let be'))
    return out


class Page:
    """The landmarks of one page, read, changed and written in the layout they have: by, marks: each one's record and painted
    area (all levels) by its id."""

    def __init__(self, rid):
        self.rid, self.home = rid, 'models/skull' if rid == 'skull' else B.model_paths(rid)[1]
        files = [f'{self.home}/landmark_regions{"_" + lv if rid == "skull" else ""}.json' for lv in B.LEVELS]      # (the skull has one for each level)
        self.there = all(os.path.exists(os.path.join(B.ROOT, p)) for p in files)
        if self.there:
            self.L = B.read(f'{self.home}/landmarks.json'); self.R = {p: B.read(p) for p in dict.fromkeys(files)}; self.by = {l['id']: l for l in self.L['landmarks']}
            self.marks = {k: {x: y for r in self.R.values() for x, y in r['marks'].get(k, {}).items()} for k in self.by}; self.marks = {k: m for k, m in self.marks.items() if m}

    def write(self, new):
        """new: {id: (its record, its area)}."""
        self.L['landmarks'] = [new[l['id']][0] if l['id'] in new else l for l in self.L['landmarks']]
        write_as_it_was(self.L, f'{self.home}/landmarks.json')
        for p, r in self.R.items():
            for k, (_, mark) in new.items():
                r['marks'][k] = {x: mark[x] for x in [*r['marks'][k], *(e for e in EXTRA if e not in r['marks'][k])] if x in mark}
            B.write(r, p)


def write_as_it_was(d, p):
    """One landmark file, in the layout it has: one line, or a line for each landmark."""
    one_line = open(os.path.join(B.ROOT, p), encoding='utf-8').read().count('\n') < 2
    (B.write if one_line else B.write_landmarks)(d, p)


def shared_out(job, jobs):
    """Every job with what it gives, worked on side by side, the longest first (job[3]: its landmarks)."""
    jobs.sort(key=lambda j: -len(j[3]))
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count()), mp_context=get_context('fork')) as pool:
        yield from zip(jobs, pool.map(job, jobs))


def main(check=False, only=''):
    global SHEETS
    SHEETS = Sheets(); pages, jobs, done, changed = {}, [], set(), {}
    for rid in B.BONE_REGIONS:
        page = Page(rid); bones = {}
        if not page.there:
            continue
        for k in page.marks:
            base = k.split('@')[0]
            if (base in J.CARDS or base in J.LANDMARKS) and k not in J.ELSEWHERE and only in rid + ' ' + k:
                bones.setdefault(page.by[k]['part'], []).append(k); done.add(base)
        pages[rid] = page
        for b, ids in bones.items():
            model = rid if b in B.meshes(rid, 'full') else B.bone_home(b)
            for lv in B.LEVELS:
                B.meshes(model, lv)                    # (read once, before the work is shared out)
            jobs.append((rid, model, b, ids, {k: page.by[k] for k in ids}, {k: page.marks[k] for k in ids}))
    lost = (set(J.CARDS) | set(J.LANDMARKS)) - done
    if lost and not only:
        sys.exit(f'on no page: {sorted(lost)}')
    for (rid, *_), found in shared_out(job, jobs):
        for k, l, mark, text in found:
            if mark or 'let be' in text:
                print(text)
            if mark:
                changed.setdefault(rid, {})[k] = (l, mark)
    if not check:
        for rid, new in changed.items():
            pages[rid].write(new)
    n = sum(map(len, changed.values()))
    print(f'{n} of {sum(len(j[3]) for j in jobs)} areas ' + ('would be painted again' if check else 'painted again'))
    return n


if __name__ == '__main__':
    flags = sys.argv[1:]; check = '--check' in flags; only = next((a for a in flags if not a.startswith('--')), '')
    n = main(check, only)
    sys.exit(1 if check and n else 0)
