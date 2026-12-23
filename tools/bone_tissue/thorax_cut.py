# Cut view of the breastbone, from the app's own models (models/thorax: manubrium, body, xiphoid process, and the inner ends of
# the first seven costal cartilages; the clavicular notches as they are painted there). Four pieces in one view, all along the
# bone's own long axis:
#   from side to side, along the middle of the bone's thickness: the back half, seen from the front, with the cartilages in their
#   notches, as the textbooks draw the sternocostal joints;
#   in the median plane: the right half, seen from the midline, its front to the left;
#   two slices, enlarged: the joint of the second costal cartilage, from the first cut, and the body cut across in the second
#   intercostal space, seen from above, its front up.
# What the models do not hold (the layers inside, the cartilage between the three pieces, the joints' cavities and capsules) is
# drawn from published measurements where there are any: facts_research_13.json, block "measures". Everything in metres.
import base64
import json
import math
import os

import numpy as np
import shapely
from scipy.interpolate import RBFInterpolator, RectBivariateSpline
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from cut_face import DEEP, _area, fitted, under
from femur_cut import clip_back, read_part, section, smooth_outline, trabecular_holes, vertex_normals
from geom import Mesh, merge, plate, polys_of, prism, scale, translate, tube
from joint_surface import cut_sides, dots, sheet, sides
from spine_cut import GAP, ROOT, Frame, Parts, between, cut_solid, largest, lined_in, surface, welded
from tooth_cut import between as layer, lean

CHEST = os.path.join(ROOT, 'models', 'thorax', 'thorax_full.glb')
STERNUM = 'manubrium', 'sternum_body', 'xiphoid_process'
CARTILAGE = 'cartilage.costal_%d'
MM = 0.001
HAIR = 0.02 * MM                                                      # what lies behind a cut face starts so far behind it: none of its edges shows on the face


def ramp(x, a, b):
    """0 at a, 1 at b, smooth between them."""
    k = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


# ------------------------------------------------------------------ cuts that are not flat
class Saw:
    """A cut that follows what it cuts, as a saw that is guided along it: a frame, and how high over the frame's plane the cut
    runs at each place (at: points in the frame that it passes through; soft: how freely, so that it runs smoothly). Called
    with points of the body it gives them with the cut laid flat at height 0; `bent` puts what was worked out there back to
    where the cut runs in the frame. lit: how far the light on the cut face follows its bend (0: evenly lit, as a flat one)."""

    def __init__(self, frame, at, soft, step=2 * MM, edge=12 * MM, lit=0.25):
        self.frame, self.lit = frame, lit
        run = RBFInterpolator(at[:, :2] * 100, at[:, 2] * 100, smoothing=soft)
        x, y = (np.arange(a - edge, b + edge + step, step) for a, b in zip(at[:, :2].min(0), at[:, :2].max(0)))
        self.run = RectBivariateSpline(x, y, run(np.stack(np.meshgrid(x, y, indexing='ij'), 2).reshape(-1, 2) * 100).reshape(len(x), len(y)) / 100)

    def __call__(self, P):
        Q = self.frame(P)
        Q[:, 2] -= self.run.ev(Q[:, 0], Q[:, 1])
        return Q

    def laid(self, P, N):
        """The directions N out of a surface at the points P, as they lie once the cut is laid flat."""
        Q, M = self.frame(P), N @ self.frame.R.T
        return unit(np.column_stack([M[:, 0] + M[:, 2] * self.run.ev(Q[:, 0], Q[:, 1], dx=1), M[:, 1] + M[:, 2] * self.run.ev(Q[:, 0], Q[:, 1], dy=1), M[:, 2]]))

    def bent(self, m, astray):
        """astray: so far a straight side may run beside the bent cut."""
        def far(a, b):
            c = (a + b) / 2
            return np.abs(self.run.ev(c[:, 0], c[:, 1]) - (self.run.ev(a[:, 0], a[:, 1]) + self.run.ev(b[:, 0], b[:, 1])) / 2)
        m = halved(m, lambda a, b: (far(a, b) > astray) | (np.linalg.norm(a - b, axis=1) > 20 * MM))
        x, y = m.pos[:, 0], m.pos[:, 1]
        lean = np.where(m.nrm[:, 2] > 0.999, self.lit, 1.0) * m.nrm[:, 2]     # (the cut face itself is lit nearly as a flat one is: evenly, as a cut is drawn)
        n = np.column_stack([m.nrm[:, 0] - lean * self.run.ev(x, y, dx=1), m.nrm[:, 1] - lean * self.run.ev(x, y, dy=1), m.nrm[:, 2]])
        return Mesh(np.column_stack([x, y, m.pos[:, 2] + self.run.ev(x, y)]), unit(n), m.tri, m.pale, m.line)

    def part(self, P, I, side, d=0.0):
        """What a closed surface has on one side of the cut (1: over it, -1: under it), or of one that runs d over it: closed."""
        flip = np.array([1, 1, -side])
        if not len(I) or ((self(P)[:, 2] - d) * side).max() <= 0:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        m, g = cut_solid(P, I if side < 0 else I[:, ::-1], lambda X: (self(X) - [0, 0, d]) * flip)
        cap = prism(g, 0.0, 0.0, bottom=False, walls=False)
        T = np.vstack([m.tri, cap.tri + len(m.pos)])
        both = Mesh(np.vstack([m.pos, cap.pos]) * flip + [0, 0, d], np.zeros((len(m.pos) + len(cap.pos), 3)), T if side < 0 else T[:, ::-1])
        both = self.bent(both, 0.03 * MM)
        return welded(self.frame.back(both.pos), both.tri)


def halved(m, long):
    """A mesh whose sides that are too long (long: tells it for the two ends of many sides) are halved until none is left."""
    P, N, pale, line, I = m.pos, m.nrm, m.pale.astype(float), m.line, m.tri
    for _ in range(12):
        e, s = sides(I)
        cut = long(P[e[:, 0]], P[e[:, 1]])
        if not cut.any():
            break
        a, b = e[cut].T
        I = cut_sides(I, s, cut, len(P))[0]
        P, N = np.vstack([P, (P[a] + P[b]) / 2]), np.vstack([N, unit(N[a] + N[b])])
        pale, line = (np.concatenate([v, (v[a] + v[b]) / 2]) for v in (pale, line))
    return Mesh(P, N, I, pale > 0.5, line)


def unit(N):
    """Directions, each of the length 1."""
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def thin(P, I, astray):
    """A closed surface with fewer triangles, nowhere farther than astray from where it was."""
    if not len(I):
        return P, I
    c = P.mean(0)
    Q, I, _ = lean((P - c) / MM, I, astray / MM)
    return Q * MM + c, I


# ------------------------------------------------------------------ thin layers on a surface
class Laid:
    """A thin layer on a surface P, I. far: gives for points how far inside the layer's border they lie on the surface (m, below
    0 outside of it); thick(far): how thick the layer is there; h: the sides of its triangles are no longer than this; but:
    leaves out what lies deep in a joint, where nothing can be seen (tells it for points)."""

    def __init__(self, P, I, far, thick, h, but=None):
        long = lambda: np.linalg.norm(P[I] - P[I[:, [1, 2, 0]]], axis=2).max(1)
        N, v = vertex_normals(P, I), far(P)
        for _ in range(12):
            I = I[v[I].max(1) > -long()]                              # (farther out a triangle cannot reach the border)
            e, s = sides(I)
            cut = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1) > h
            if not cut.any():
                break
            I = cut_sides(I, s, cut, len(P))[0]
            Q = P[e[cut]].mean(1)
            P, N, v = np.vstack([P, Q]), np.vstack([N, unit(N[e[cut]].sum(1))]), np.concatenate([v, far(Q)])
        e, s = sides(I)
        cut = (v[e[:, 0]] > 0) != (v[e[:, 1]] > 0)
        I = cut_sides(I, s, cut, len(P))[0]
        i, j = e[cut].T
        k = (v[i] / (v[i] - v[j]))[:, None]
        P, N, v = np.vstack([P, P[i] * (1 - k) + P[j] * k]), np.vstack([N, unit(N[i] * (1 - k) + N[j] * k)]), np.concatenate([v, 0 * k[:, 0]])
        I = I[(v[I] >= 0).all(1) & (v[I] > 0).any(1)]
        on = np.unique(I if but is None else (I := I[~but(P)[I].all(1)]))
        self.P, self.N, self.t = P, N, np.zeros(len(P))
        self.I, self.t[on] = I, thick(v[on])

    def behind(self, frame):
        """Its outer face behind a cut, and its own shape on the cut face."""
        Q, M = frame(self.P), frame.laid(self.P, self.N) if isinstance(frame, Saw) else self.N @ frame.R.T
        top = Q + M * self.t[:, None]                                 # (it is thick: laid on the whole surface first, then cut with it)
        if top[self.I][:, :, 2].min() >= 0:
            return Mesh(), Polygon()
        g = section(*layer(top, Q, self.I), 2, 0.0) if top[self.I][:, :, 2].max() > 0 else None
        pos, nrm, tri, _ = clip_back(top + [0, 0, HAIR], vertex_normals(top, self.I), self.I)
        return Mesh(pos - [0, 0, HAIR], nrm, tri), Polygon() if g is None else _area(g)


def spread(P, I):
    """A surface as points close to each other, ready to be asked how far other points are from it."""
    return cKDTree(dots(P, I, 0.4 * MM)[0])


def painted(mark, name):
    """A landmark that is painted on a part of the chest: how far inside its border points on that part lie (below 0: outside)."""
    with open(os.path.join(ROOT, 'models', 'thorax', 'landmark_regions.json'), encoding='utf-8') as f:
        m = json.load(f)['marks'][mark]['full']
    P, I = read_part(CHEST, name)
    at, tri = -1, []
    for skip, many in zip(m['t'][::2], m['t'][1::2]):                 # (triangles in runs: how many are left out, how many follow the first)
        at += skip + 1
        tri += range(at, at + many + 1)
        at += many
    v = np.full(len(P), -1.0)
    v[np.unique(I[tri])] = -np.frombuffer(base64.b64decode(m['g'] + '=' * (-len(m['g']) % 4)), np.int8) / 127                        # (above 0 inside, 0 on the border)
    q, own = dots(P, I, 0.2 * MM)
    A, B, C = (P[I[own][:, i]] for i in range(3))
    n = np.cross(B - A, C - A)
    k = np.stack([np.einsum('ij,ij->i', np.cross(C - B, q - B), n), np.einsum('ij,ij->i', np.cross(A - C, q - C), n)], 1) / np.einsum('ij,ij->i', n, n)[:, None]
    inside = np.einsum('ij,ij->i', np.column_stack([k, 1 - k.sum(1)]), v[I[own]]) > 0
    yes, no = cKDTree(q[inside]), cKDTree(q[~inside])
    return lambda X: np.where(yes.query(X)[0] < no.query(X)[0], no.query(X)[0], -yes.query(X)[0])


# ------------------------------------------------------------------ the breastbone
WALL = 0.95 * MM           # compact bone (mean of the whole surface in men 0.94)
WALL_TOP = 1.5 * MM        # thickest in the manubrium between the two clavicular notches,
WALL_NOTCH = 1.3 * MM      # and thicker where the cartilages meet the bone (how much: approximate)
WALL_END = 0.7 * MM        # thin plate under the cartilage between two of its pieces (approximate)
SYMPHYSIS = 3.0 * MM       # cartilage between manubrium and body, from front to back all through (approximate),
PLATE = 0.6 * MM           # of it the layer of joint cartilage on each of the two bones (approximate)
XIPHOID = 2.0 * MM         # cartilage between body and xiphoid process (approximate)
CLAVICULAR = 0.5 * MM      # joint cartilage in the clavicular notches
LINING = 0.6 * MM          # and in the costal notches (approximate; the models leave less than 1 mm)
CAVITY = 0.6 * MM          # the joints' cavities, drawn wider than they are: in life the surfaces touch
SPLIT = 1.1 * MM           # the ligament that divides the second joint (approximate)
CAPSULE = 0.7 * MM         # the capsules (approximate),
HOLD = 2.4 * MM            # and how far from the joint they are fastened to bone and cartilage (approximate)
INNER = 0.5 * MM           # (nearer to each other than this bone and cartilage lie inside the joint: there is no capsule)
REACH = 33 * MM            # so far from the midline the costal cartilages are drawn: farther out the sixth and seventh meet
SPACE = 24.3 * MM          # where the body is cut across: in the second intercostal space, so high over the middle of the whole bone
WINDOW = (6.5 * MM, 30.5 * MM), 12 * MM               # the enlarged joint: from and to so far from the midline, and so far up and down from the joint's middle
TIMES = 4                  # how many times larger than real the two slices are drawn,
SLICE = 3 * MM             # and how thick they are
FINE = 2 * MM              # the shapes of the cut faces come from surfaces with facets of this size, at every level of detail


def _contact(a, b):
    """The places where two of the model's parts touch: points on a that are no farther than 0.6 mm from b."""
    p = dots(*a, 1 * MM)[0]
    return p[spread(*b).query(p, distance_upper_bound=0.7 * MM)[0] < 0.6 * MM]


_S = {}


def sternum():
    """The bone's own frame (x to the body's left, y up along the bone, z forward), the cut from side to side through the middle
    of its thickness and of the cartilages', and the two cuts between its three pieces."""
    if _S:
        return _S
    raw = {k: surface(CHEST, k) for k in STERNUM}
    for i in range(1, 8):
        for s, d in (('r', -1.0), ('l', 1.0)):
            raw[i, s] = between(*surface(CHEST, CARTILAGE % i + '_' + s), ((d * REACH, 0, 0), (d, 0, 0)))
    ray = lambda g, x: g.intersection(LineString([(x, -1), (x, 1)])).bounds
    mid = []                                                          # the bone's middle in the median plane
    for y in np.arange(1.226, 1.400, 0.003):
        g = unary_union([section(*raw[k], 1, y) for k in STERNUM if raw[k][0][:, 1].min() < y < raw[k][0][:, 1].max()])
        if ray(g, 0.0):
            mid.append((y, (ray(g, 0.0)[1] + ray(g, 0.0)[3]) / 2))
    a, z = np.polyfit(*np.array(mid).T, 1)
    up = np.array([0, 1, a]) / math.hypot(1, a)
    y = (raw['xiphoid_process'][0][:, 1].min() + raw['manubrium'][0][:, 1].max()) / 2
    frame = Frame([[1.0, 0, 0], up, np.cross([1.0, 0, 0], up)], (0, y, a * y + z))
    at = []
    for soft in (False, True):                                        # (the bone first: the cartilages' ends lie in its notches)
        Q = [(frame(P), I) for k, (P, I) in raw.items() if (k not in STERNUM) == soft]
        for y in np.arange(min(q[:, 1].min() for q, _ in Q) + 2 * MM, max(q[:, 1].max() for q, _ in Q), 4 * MM):
            for g in [q for P, I in Q if P[:, 1].min() < y < P[:, 1].max() for q in polys_of(section(P, I, 1, y))]:
                for x in np.arange(g.bounds[0] + 1.5 * MM, g.bounds[2] - 1 * MM, 4 * MM):
                    b = ray(g, x)
                    if b and not (soft and any(abs(x - q[0]) < 3 * MM and abs(y - q[1]) < 3 * MM and not q[3] for q in at)):
                        at.append((x, y, (b[1] + b[3]) / 2, soft))
    at = np.array(at, float)
    at = np.vstack([at, at * [-1, 1, 1, 1]])[:, :3]                     # (the same way on both sides)
    at = at[np.unique(np.round(at[:, :2], 5), axis=0, return_index=True)[1]]
    level = Frame(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]) @ frame.R, frame.o)                          # (looking down along the bone)
    joints = []
    for a, b in zip(STERNUM, STERNUM[1:]):
        p = level(_contact(raw[a], raw[b]))
        p = np.vstack([p, p * [-1, 1, 1]])
        joints.append(Saw(level, p[np.unique(np.round(p[:, :2] / (1.5 * MM)), axis=0, return_index=True)[1]], 0.05))
    _S.update(raw=raw, frame=frame, front=Saw(frame, at, 0.3), joints=joints,
              median=Frame(np.array([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]]) @ frame.R, frame.o),
              across=Frame(np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]]) @ frame.R, frame.o + SPACE * up))
    return _S


_WHOLE, _CLOSED = {}, {}


def whole(lv):
    """The breastbone's three bones and the costal cartilages as closed surfaces, as fine as this level of detail draws them."""
    if lv['h'] not in _WHOLE:
        _WHOLE[lv['h']] = {k: thin(*(surface(CHEST, k, lv['h']) if k in STERNUM else X), lv['astray']) for k, X in sternum()['raw'].items()}
    return _WHOLE[lv['h']]


def pieces(lv):
    """The same as they are drawn: the three bones end at the cartilage between them; that cartilage, between manubrium and body
    in three layers; the costal cartilages."""
    if lv['h'] not in _CLOSED:
        S, X = sternum(), whole(lv)
        top, mid, low = (X[k] for k in STERNUM)
        a, b = S['joints']
        t, p, x = SYMPHYSIS / 2, PLATE, XIPHOID / 2
        slab = lambda saw, X, lo, hi: saw.part(*saw.part(*X, 1, lo), -1, hi)                                         # (between two heights over the joint)
        out = {'manubrium': a.part(*top, 1, t), 'sternum_body': b.part(*a.part(*mid, -1, -t), 1, x), 'xiphoid_process': b.part(*low, -1, -x)}
        for k, saw, both, lo, hi in (('disc', a, (top, mid), p - t, t - p), ('upper', a, (top, mid), t - p, t), ('lower', a, (top, mid), -t, p - t), ('xiphisternal', b, (mid, low), -x, x)):
            for i, Y in enumerate(both):
                out[k, i] = slab(saw, Y, lo, hi)
        _CLOSED[lv['h']] = {**{k: thin(*Y, max(0.03 * MM, 0.3 * lv['astray'])) for k, Y in out.items()}, **{k: Y for k, Y in X.items() if k not in STERNUM}}
    return _CLOSED[lv['h']]


def cut(P, I, frame, below=0.0):
    """A closed surface cut by a plane or a saw: its part behind the cut (below: and at least so far behind it) and the shape of
    the cut (none where they do not meet)."""
    if not len(I) or frame(P)[:, 2].min() >= -below:
        return Mesh(), Polygon()
    return cut_solid(P, I, frame, below)


def seam(kind, joint):
    """Where the joint between two of the bone's pieces runs in a cut (front or median): points along it."""
    S, q = sternum(), np.arange(-40, 40.1, 0.5) * MM
    run = S['joints'][joint].run
    if kind == 'median':
        return np.column_stack([q, run.ev(0 * q, q)])
    y = run.ev(q, 0 * q)
    for _ in range(4):                                                # (its height depends on how far forward the cut is there)
        y = run.ev(q, -S['front'].run.ev(q, y))
    return np.column_stack([q, y])


def strip(line, lo, hi):
    """What lies between two heights over a line."""
    return Polygon(np.vstack([line + [0, lo], (line + [0, hi])[::-1]]))


_SHAPES = {}


def shapes(kind):
    """The shapes of the breastbone's parts in a cut: its three bones ('manubrium', …), the cartilage between them ('disc' and
    'plates', 'xiphisternal'), and whole costal cartilages (by number and side)."""
    if kind in _SHAPES:
        return _SHAPES[kind]
    S = sternum()
    g = unary_union([cut(*surface(CHEST, k, FINE), S[kind])[1] for k in STERNUM]).buffer(0.8 * MM).buffer(-0.8 * MM)
    whole = largest(smooth_outline(largest(g), 0.3 * MM))
    if kind == 'across':
        return _SHAPES.setdefault(kind, {'sternum_body': whole})
    a, b = seam(kind, 0), seam(kind, 1)
    t, p, x = SYMPHYSIS / 2, PLATE, XIPHOID / 2
    out = {'disc': strip(a, p - t, t - p), 'plates': unary_union([strip(a, -t, p - t), strip(a, t - p, t)]), 'xiphisternal': strip(b, -x, x)}
    out = {k: _area(g.intersection(whole)) for k, g in out.items()}
    bones = sorted(polys_of(whole.difference(unary_union([strip(a, -t, t), strip(b, -x, x)]))), key=lambda g: -g.area)[:3]
    out.update(zip(STERNUM, sorted(bones, key=lambda g: -g.centroid.y)))
    if kind == 'front':
        for k, X in S['raw'].items():
            if k not in STERNUM:
                out[k] = largest(smooth_outline(cut(*X, S[kind])[1], 0.3 * MM))
    return _SHAPES.setdefault(kind, out)


BONY = (*STERNUM, 'disc', 'plates', 'xiphisternal')


def joints():
    """The joints of the costal cartilages in the cut from side to side: the first cartilage is one with the manubrium; the
    others end in their notches with a joint's room between: 'lining', the cartilage of the notch, 'cavity', and in the second
    joint the 'ligament' that divides it; then the costal cartilages themselves, by number."""
    G = shapes('front')
    hard = unary_union([G[k] for k in BONY])
    out = {k: [] for k in ('lining', 'cavity', 'ligament')}
    middle = strip(seam('front', 0), -SPLIT / 2, SPLIT / 2)
    for k, g in G.items():
        if k in BONY:
            continue
        if k[0] == 1:
            own = g.union(hard).buffer(0.8 * MM).buffer(-0.8 * MM).intersection(g.buffer(1 * MM))
        else:
            room = hard.buffer(LINING + CAVITY).intersection(g.buffer(0.35 * MM)).difference(hard)
            tie = middle.intersection(room) if k[0] == 2 else Polygon()
            lining = room.intersection(hard.buffer(LINING)).difference(tie)
            out['lining'].append(lining)
            out['ligament'].append(tie)
            out['cavity'].append(room.difference(unary_union([lining, tie])))
            own = g.difference(room)
        out.setdefault(k[0], []).append(largest(own.difference(hard)))
    return {k: _area(unary_union(g)) for k, g in out.items()}


def band(laid, J, solid, tol):
    """The capsules on the cut face, one band over the end of each joint (laid: what of them lies on the bone and the cartilage)."""
    over = unary_union([J['lining'], J['cavity']]).buffer(0.8 * CAPSULE)
    out = unary_union([laid, over]).buffer(1.2 * MM).buffer(-1.2 * MM).simplify(tol)
    held = [Polygon(r) for q in polys_of(unary_union([out, solid])) for r in q.interiors]                    # (between two joints that lie close to each other the capsules leave no hole)
    out = unary_union([out, *(g for g in held if g.area < 60 * MM * MM)])
    return _area(out.difference(solid).buffer(-0.05 * MM).buffer(0.05 * MM).difference(solid))


def wall(kind):
    """How thick the compact bone is along the outline of a cut (see lined_in)."""
    if kind == 'across':
        return lambda o, q: np.full(len(q), WALL)
    G = shapes(kind)
    soft = shapely.union_all([G[k] for k in ('disc', 'plates', 'xiphisternal')])
    ends = shapely.union_all([g for k, g in G.items() if k not in BONY and k[0] > 1])                           # (none in the median plane)
    top = G['manubrium'].bounds[3]

    def thick(o, q):
        at = shapely.points(q)
        t = np.maximum(WALL, WALL_TOP * ramp(q[:, 1], top - 16 * MM, top - 9 * MM) * (np.abs(q[:, 0]) < 13 * MM if kind == 'front' else 1.0))
        t = np.where(shapely.distance(at, ends) < 1.5 * MM, WALL_NOTCH, t) if not ends.is_empty else t
        return np.where(shapely.distance(at, soft) < 0.1 * MM, WALL_END, t)
    return thick


def inside(kind, deep, sp, st, rng, only=None):
    """The rooms that the walls of the cut bones leave free, and the marrow's spaces between the struts there. deep: what still
    is bone below the cut face, as deep as its layers reach; only: a part of the cut."""
    G = shapes(kind)
    rooms = [q for k in STERNUM if k in G for q in polys_of(lined_in(G[k], wall(kind)))]
    rooms = [q for g in rooms for q in polys_of(g.intersection(deep) if only is None else g.intersection(only)) if q.area > 4 * sp * sp]
    return unary_union(rooms), unary_union([_area(trabecular_holes(q, sp, st, 1.25, rng)) for q in rooms])


def sunk(m, faces, room, clear):
    """A surface behind a cut face, kept clear of it: what runs close under the face goes at least so far behind it (over a narrow
    strip along the outlines, where it joins the face, less and less), so that nothing of it shows through where the straight
    sides of the face's triangles run a little under the bent cut, nor in a joint's room, which is open in front."""
    near = np.flatnonzero((m.pos[:, 2] > -clear) & (m.pos[:, 2] <= 0))
    at = shapely.points(m.pos[near, :2])
    near, at = (v[shapely.contains(faces, at)] for v in (near, at))
    P = m.pos.copy()
    P[near, 2] = np.where(shapely.contains(room, at), -clear, np.minimum(P[near, 2], -np.minimum(3 * shapely.distance(at, faces.boundary), clear)))
    return Mesh(P, m.nrm, m.tri, m.pale, m.line)


NAMES = {'disc': 'bc_manubriosternal_fibrocartilage', 'upper': 'bc_articular_cartilage', 'lower': 'bc_articular_cartilage', 'plates': 'bc_articular_cartilage',
         'xiphisternal': 'bc_xiphisternal_cartilage', 'lining': 'bc_costal_notch_cartilage', 'cavity': 'bc_sternocostal_cavity', 'ligament': 'lig.intra_articular_sternocostal',
         **{k: 'bc_compact_bone' for k in STERNUM}, **{i: CARTILAGE % i for i in range(1, 8)}}


def half(lv, rng, kind):
    """What lies behind one of the two cuts along the bone, with the layers of its cut face; laid flat."""
    S = sternum()
    frame, X = S[kind], pieces(lv)
    true, soft, deep, behind = [], [], [], []
    for k, (P, I) in X.items():
        name = k if k in STERNUM else k[0]
        if name not in STERNUM and isinstance(name, int) and kind == 'median':                                 # (the cartilages would hide behind the bone)
            continue
        m, g = cut(P, I, frame, 0.0 if name in STERNUM else HAIR)
        if not len(m.tri):
            continue
        behind.append((NAMES[name], m))
        if name in STERNUM:
            true.append(g)
            g = section(frame(P), I, 2, -DEEP)
            deep += [] if g is None else [g]
        else:
            soft.append((NAMES[name], g))
    G, J = shapes(kind), joints() if kind == 'front' else {}
    deep = unary_union(deep).buffer(-0.15 * MM)
    rooms, spaces = inside(kind, deep, lv['sp'], lv['st'], rng)
    bones = unary_union([G[k] for k in STERNUM])
    layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': bones.difference(rooms), **{k: G[k] for k in ('disc', 'plates', 'xiphisternal')}, **J}
    solid = unary_union(list(layers.values()))
    skins = {}
    for k, laid in skins_of(lv, kind).items():
        for q in laid:
            m, g = q.behind(frame)
            behind.append((k, m))
            skins[k] = skins.get(k, Polygon()).union(g)
    for k, g in skins.items():
        layers[k] = band(g, J, solid, 0.4 * lv['tol']) if k == 'bc_sternocostal_capsule' else _area(g.difference(solid))
    return faced(frame, lv, layers, NAMES, rooms, behind, true, soft, ('lining', 'cavity', 'ligament'), ('cavity',))


def faced(frame, lv, layers, names, rooms, behind, true, soft, joint=(), hollow=(), deep=DEEP, apart=None):
    """A piece cut along a frame's plane or a saw. layers: the shapes on its cut face, laid flat; names: the part that each of them
    is; rooms: what the walls of its bones leave free; behind: [(part, mesh)], what lies behind the cut; true: the sections of the
    bones as the models have them, soft: [(part, section)] those of the others; joint: the layers that lie in a joint's room, and
    hollow, its cavities; deep: so far the layers of the face reach behind it; apart: where every bone is a part of its own, with all
    its layers: {part: its outline on the face}; true tells their sections by the same names then."""
    out = Parts()
    drawn = fitted(layers, min(lv['tol'], 0.3 * lv['st']), 0.4 * MM)
    slack = min(0.1 * MM + 2 * lv['astray'], 0.65 * deep)              # (so far the drawn faces may run beside the bent cut: less than the marrow's floor lies behind them)
    faces = shapely.MultiPolygon([q for g in (unary_union([drawn[k] for k in ('wall', 'struts', 'spaces')]), *(g for k, g in drawn.items() if k not in ('wall', 'struts', 'spaces'))) for q in polys_of(g)])
    room = unary_union([drawn[k] for k in joint if k in drawn])
    for k, m in behind:
        out.put(k, sunk(m, faces, room, deep + 1.2 * slack) if isinstance(frame, Saw) else m)
    if apart is None:
        out.bone(drawn, rooms, true, deep, lv['tol'] * 1.2)
    else:
        for name, g in apart.items():
            one = Parts()
            one.bone({**drawn, **{k: _area(unary_union([q for q in polys_of(drawn[k]) if g.intersects(q.representative_point())])) for k in ('wall', 'struts', 'spaces')}}, rooms, [true[name]], deep, lv['tol'] * 1.2)
            one['bc_red_marrow'].line[:] = 1.0                        # (the spaces are told apart by their tone alone)
            out.put(name, *one.values())
    for k, g in drawn.items():
        if k not in ('wall', 'struts', 'spaces') and not g.is_empty:
            out.put(names.get(k, k), plate(g, -0.7 * deep, HAIR) if k in hollow else prism(g, -deep, 0.0))
    for k, g in soft:                                                 # (where the true section goes on beyond what is drawn)
        out.put(k, prism(_area(g.difference(unary_union(list(drawn.values())))), -HAIR, -HAIR, bottom=False, walls=False))
    return {k: frame.bent(m, slack) if isinstance(frame, Saw) else m for k, m in out.items() if len(m.tri)}


_SKINS = {}


def skins_of(lv, kind):
    """The thin layers that lie on the parts' surfaces: joint cartilage in the clavicular notches, and the capsules that join
    the second to seventh costal cartilages to the bone round their joints."""
    h = lv['seam']
    if h not in _SKINS:
        X = whole(lv)
        grip = lambda d: CAPSULE * ramp(d, 0, 0.7 * HOLD)
        bones, carts = [k for k in STERNUM], [k for k in X if k not in STERNUM and k[0] > 1]
        points = {k: spread(*X[k]) for k in (*bones, *carts)}
        meet = [(a, b) for a in bones for b in carts if points[a].query(points[b].data[::20], distance_upper_bound=HOLD)[0].min() < HOLD]
        capsule = []
        for own, others in [(a, [b]) for a, b in meet] + [(b, [a for a, c in meet if c == b]) for b in carts]:
            d = lambda P, others=others: np.min([points[k].query(P, distance_upper_bound=2 * HOLD)[0] for k in others], axis=0).clip(None, 2 * HOLD)
            capsule.append(Laid(*X[own], lambda P: HOLD - d(P), grip, h, but=lambda P: d(P) < INNER))
        notch = Laid(*X['manubrium'], painted('manubrium.clavicular_notch', 'manubrium'), lambda d: sheet(d, CLAVICULAR, 0.03 * MM + 0.3 * lv['astray']), h)
        _SKINS[h] = notch, capsule
    notch, capsule = _SKINS[h]
    return {'bc_clavicular_notch_cartilage': [notch], **({'bc_sternocostal_capsule': capsule} if kind == 'front' else {})}


def edges(room, window, thick, deep, sp, st, tol, rng):
    """The sides of a slice where it was cut out of the bone: there the spongy bone shows too. room: what lies inside the bone's
    wall; window: the slice's outline (a rectangle). Returns (struts, marrow)."""
    bone, marrow, deep = Mesh(), Mesh(), 0.25 * deep
    c = np.array(shapely.geometry.polygon.orient(window, 1).exterior.coords)
    for p, q in zip(c, c[1:]):
        e = (q - p) / np.linalg.norm(q - p)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2] = [*e, 0], [0, 0, 1], [e[1], -e[0], 0]
        for line in getattr(LineString([p, q]).intersection(room), 'geoms', [LineString([p, q]).intersection(room)]):
            if line.length > 2 * sp:
                lo, hi = sorted((np.array(line.coords) - p) @ e)
                m[:3, 3] = [*p, 0]
                face = box(lo, -thick, hi, 0)
                holes = _area(trabecular_holes(face, sp, st, 1.0, rng))
                bone.add(prism(face.difference(holes), -deep, 0.0, frame=m))
                marrow.add(prism(under(holes, face, Polygon(), tol), -0.75 * deep, -0.75 * deep, frame=m, bottom=False, walls=False))
    return bone, marrow


def slice_(lv, rng, kind):
    """A slice of the bone, enlarged: 'joint', the joint of the left second costal cartilage from the cut from side to side, or
    'across', the body cut across. Both its faces show the layers."""
    sp, st, tol = 0.5 * lv['sp'], 0.33 * lv['st'], 0.3 * lv['tol']
    if kind == 'across':
        window, G = None, shapes('across')
        layers = {}
    else:
        x, y = WINDOW[0], float(np.interp(WINDOW[0][0] + 8 * MM, *seam('front', 0).T))
        window = box(x[0], y - WINDOW[1], x[1], y + WINDOW[1])
        G = shapes('front')
        capsule = unary_union([q.behind(sternum()['front'])[1] for q in skins_of(lv, 'front')['bc_sternocostal_capsule']])
        layers = {**{k: G[k] for k in ('disc', 'plates')}, **joints()}
        layers['bc_sternocostal_capsule'] = capsule
        layers = {k: _area(g.intersection(window)) for k, g in layers.items()}
        layers = {k: g for k, g in layers.items() if not g.is_empty}
    bones = unary_union([G[k] for k in STERNUM if k in G])
    bones = bones if window is None else bones.intersection(window)
    rooms, spaces = inside('across' if window is None else 'front', bones, sp, st, rng, only=window)
    own = unary_union([bones, *(g for k, g in layers.items() if k != 'bc_sternocostal_capsule')])
    if 'bc_sternocostal_capsule' in layers:
        layers['bc_sternocostal_capsule'] = band(layers['bc_sternocostal_capsule'], layers, own, 0.4 * tol).intersection(window)
    return slab({'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': bones.difference(rooms), **layers}, NAMES, rooms, window, lv, rng, ('cavity',))


def slab(layers, names, rooms, window, lv, rng, hollow=(), times=TIMES, marrow='bc_red_marrow'):
    """A slice, enlarged: layers, names, rooms and hollow as in faced; window: the rectangle that it was cut out of a cut with (None:
    the bone goes all through it); times: how many times larger than real; marrow: the part that the marrow is."""
    out = Parts()
    sp, st, tol = 0.5 * lv['sp'], 0.33 * lv['st'], 0.3 * lv['tol']
    deep = 0.4 * MM
    drawn = fitted(layers, min(tol, 0.3 * st), 0.4 * MM)
    for k, g in drawn.items():
        if g.is_empty or k == 'spaces':
            continue
        if k == 'struts':
            out.put('bc_spongy_bone', prism(g, -deep, 0.0), prism(g, -SLICE, deep - SLICE))
        elif k in hollow:                                             # (a cavity runs through the slice: one plate in its middle closes it)
            out.put(names.get(k, k), plate(g, -SLICE / 2, HAIR))
        else:
            out.put({'wall': 'bc_compact_bone'}.get(k) or names.get(k, k), prism(g, -SLICE, 0.0))
    g, z = under(drawn['spaces'], rooms, Polygon(), 1.2 * tol), -0.75 * deep
    if not g.is_empty:
        out.put(marrow, prism(g, z, z, bottom=False, walls=False), prism(g, -SLICE - z, -SLICE - z, top=False, walls=False))
    if window is not None:
        bone, core = edges(rooms, window, SLICE, deep, sp, st, 1.2 * tol, rng)
        out.put('bc_spongy_bone', bone)
        out.put(marrow, core)
    return {k: m.transformed(scale(times)) for k, m in out.items()}


def bracket(p, q, r, tick, nsides):
    """A line along the bone with a short one at each end that points to it: how far a part of it reaches."""
    p, q, t = np.array([*p, 0.0]), np.array([*q, 0.0]), np.array([tick, 0.0, 0.0])
    return merge([tube(np.linspace(p, q, 6), r, nsides)] + [tube(np.linspace(e, e + t, 3), r, nsides) for e in (p, q)])


def brackets(lv):
    """Beside the median cut, in front of the bone: how far each of its three pieces reaches."""
    G, r = shapes('median'), 0.45 * MM
    x = min(G[k].bounds[0] for k in STERNUM) - 5 * MM
    ends = [(G[k].bounds[1], G[k].bounds[3]) for k in STERNUM]
    a, b = (seam('median', j)[40, 1] for j in (0, 1))                  # (at the bone's front the joints lie at these heights)
    free = 1.4 * MM
    rows = [(a + free, ends[0][1]), (b + free, a - free), (ends[2][0], b - free)]
    return {k: bracket((x, lo), (x, hi), r, 2.6 * MM, lv['tsides']) for k, (lo, hi) in zip(STERNUM, rows)}


_LAYOUT = {}
PIECES = 'frontal', 'half', 'across', 'joint'


def layout():
    """Where the four pieces stand round the origin: the two long cuts beside each other at the same height, at the right of them
    the joint and under it the slice across. The same at every level of detail."""
    if not _LAYOUT:
        S = sternum()
        x = [np.vstack([shapely.get_coordinates(g) for g in shapes(k).values()]) for k in ('front', 'median', 'across')]
        lo, hi = zip(*[(q.min(0), q.max(0)) for q in x])
        side = [S['median'](S['raw'][k][0])[:, :2] for k in STERNUM]
        lo, hi = list(lo), list(hi)
        lo[1], hi[1] = np.min([q.min(0) for q in side], 0) - [8 * MM, 0], np.max([q.max(0) for q in side], 0)
        w, h = np.array([WINDOW[0][1] - WINDOW[0][0], 2 * WINDOW[1]]) * TIMES
        a, c = (hi[2] - lo[2]) * TIMES
        gap = 1.4 * GAP
        wide = [hi[0][0] - lo[0][0], hi[1][0] - lo[1][0], max(w, a)]
        left = -(sum(wide) + 2 * gap) / 2
        y = (max(hi[0][1], hi[1][1]) + min(lo[0][1], lo[1][1])) / 2
        middle = left + wide[0] + wide[1] + 2 * gap + wide[2] / 2
        tall = h + gap + c
        joint = float(np.interp(WINDOW[0][0] + 8 * MM, *seam('front', 0).T))
        _LAYOUT.update(frontal=translate(left - lo[0][0], -y, 0.0), half=translate(left + wide[0] + gap - lo[1][0], -y, 0.0),
                       joint=translate(middle - w / 2 - WINDOW[0][0] * TIMES, tall / 2 - h / 2 - joint * TIMES, 0.0),
                       across=translate(middle - (lo[2] + hi[2])[0] / 2 * TIMES, -tall / 2 - lo[2][1] * TIMES, 0.0))
    return _LAYOUT


def sternum_view(lv, rng, piece):
    """One piece of the view, where it stands."""
    if piece in ('joint', 'across'):
        parts = slice_(lv, rng, piece)
    else:
        parts = half(lv, rng, {'frontal': 'front', 'half': 'median'}[piece])
        if piece == 'half':
            parts.update(brackets(lv))
    return {k: m.transformed(layout()[piece]) for k, m in parts.items()}
