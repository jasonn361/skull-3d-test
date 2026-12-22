# Cut view of the kneecap, from the app's own models (the bone: models/lower_limb; the patellar ligament:
# models/lower_limb_ligaments; the place of the quadriceps tendon: models/lower_limb_muscles). Two cuts in one view:
#   lengthwise beside the vertical ridge: the lateral part, seen from the midline, its front to the left, with the ends of the
#   quadriceps tendon and of the patellar ligament;
#   across at half its height, where its joint cartilage is thickest: the part below the cut, seen from above, its front up.
# What the models do not hold (the layers inside, the cartilage) is drawn from published measurements: facts_research_6.json,
# block "measures". Everything in metres.
#
# The model's quadriceps muscles do not end at the kneecap: their ends run on through it and behind it. So the tendon's end is
# worked out here: its upper end lies where the model has the rectus femoris and the vastus intermedius, as thick and as wide as
# measured, and from there it runs to the base of the bone; the fibres that pass over the front of the bone go on from its front.
import math
import os

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from cut_face import _area, fitted, marrow
from femur_cut import clip_back, read_part, section, smooth_outline, vertex_normals
from geom import Mesh, polys_of, prism, translate, triangulate
from joint_marks import marks
from joint_surface import JointSurface, along_cut, areas, cut_sides, nearest, normals, sheet, sides
from spine_cut import GAP, MEDIAN, ROOT, Frame, Parts, cut_solid, ended, faces_at, largest, lined_in, plane, struts_along, surface, until
from strut_groups import _field, _follow, _starts

BONE = os.path.join(ROOT, 'models', 'lower_limb', 'lower_limb_full.glb'), 'patella_r'
LIGAMENT = os.path.join(ROOT, 'models', 'lower_limb_ligaments', 'ligaments_full.glb'), 'lig.patellar_r'
MUSCLES = os.path.join(ROOT, 'models', 'lower_limb_muscles', 'muscles_full.glb'), ('muscle.rectus_femoris_r', 'muscle.vastus_intermedius_r')
LONG, ACROSS = -0.0800, 0.4470                                        # where the two cuts go: x and y in the body
FRAMES = {'half': Frame(MEDIAN, (LONG, 0, 0)), 'across': Frame([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]], (LONG, ACROSS, 0))}
ENDS = 0.4090, 0.4780                                                 # between these heights the ligament and the tendon are drawn
BARE = 0.4350                                                         # below this height the back of the bone is no joint surface (the lower quarter)
CARTILAGE = 0.0045                                                    # joint cartilage in the middle of the joint surface; it thins toward the rim (mean 2.8 mm)
TENDON = 0.0330, 0.0085                                               # width and thickness of the quadriceps tendon above the bone
OVER, THIN = 0.0010, 0.00006                                          # of its fibres on the front of the bone (approximate), and where they end
FIBRES = 0.0009                                                       # between two of the lines drawn as fibres on the cut faces of tendon and ligament
DEEP = 0.0008                                                         # how far the layers of a cut face reach into the bone
FACE = -0.00003                                                       # where the cut faces of tendon and ligament lie: a hair behind the bone's, which cover their ends
FINE = 0.0014                                                         # the bone's surface is smoothed with facets of this size
_BONE, _JOINT = {}, []


def to_neighbours(I, n):
    """For values at a surface's n points: how far each lies from the mean of its neighbours'."""
    e = sides(I)[0]
    a, b = np.vstack([e, e[:, ::-1]]).T
    many = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
    return lambda v: np.column_stack([np.bincount(a, q[b], n) for q in v.T]) / many - v


def evened(P, I, r, free):
    """The free points of a surface, each moved along its normal onto the curved patch that fits the surface round it best (of
    the second degree, points as far off as r count a third): no corners are left, and nothing shrinks."""
    N, out = vertex_normals(P, I), P.copy()
    part = np.bincount(I.ravel(), np.repeat(areas(P, I), 3), len(P))
    own = np.flatnonzero(part)
    for i in np.array_split(np.flatnonzero(free & (part > 0)), 1 + int(free.sum()) // 300):
        d = P[own][None] - P[i][:, None]
        w = part[own] * np.exp(-(d ** 2).sum(2) / r ** 2) * (N[own] @ N[i].T).T.clip(0)
        x = np.cross(N[i], np.where(np.abs(N[i][:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]]))
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        u, v, up = (np.einsum('ijk,ik->ij', d, q) / r for q in (x, np.cross(N[i], x), N[i]))
        A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 2)
        k = np.linalg.solve(np.einsum('ijk,ij,ijl->ikl', A, w, A), np.einsum('ijk,ij,ij->ik', A, w, up)[..., None])[:, 0, 0]
        out[i] += N[i] * (k * r)[:, None]
    return out


def bone(h):
    """The kneecap's surface. The model has only 276 facets, some 2 cm long, whose edges would show as corners on the outline of
    a cut: they are split and rounded, and what is shorter than about a centimetre is smoothed away. h: the size of the facets;
    the coarser surfaces follow the fine one."""
    if h not in _BONE:
        P, I = surface(*BONE, h)
        if h == FINE:
            Q, off = P, to_neighbours(I, len(P))
            for _ in range(300):                                      # (Taubin: no loss of volume)
                for k in (0.5, -0.515):
                    Q = Q + k * off(Q)
        else:
            F = surface(*BONE, FINE)[0]
            Q = P + (bone(FINE)[0] - F)[nearest(P, F)[0]]
        _BONE[h] = Q, I
    return _BONE[h]


def joint():
    """The kneecap's joint surface. The model's source marks the whole back of the bone: here it ends where the bare lower
    quarter begins."""
    if not _JOINT:
        P, I = read_part(*BONE)
        on = marks(BONE[1], len(I))
        e, s = sides(I)
        y = P[e][:, :, 1] - BARE
        cut = (y[:, 0] < 0) != (y[:, 1] < 0)
        k = (y[cut, 0] / (y[cut, 0] - y[cut, 1]))[:, None]
        P, (I, src) = np.vstack([P, P[e[cut, 0]] * (1 - k) + P[e[cut, 1]] * k]), cut_sides(I, s, cut, len(P))
        _JOINT.append(JointSurface(P, I, on[src] & (P[I][:, :, 1].mean(1) > BARE)))
    return _JOINT[0]


def ramp(x, a, b):
    """0 at a, 1 at b, smooth between them."""
    k = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def over_front(P, N):
    """How thick the tendon's fibres are at places of the bone's surface: they cover its front, down to the apex, and thin out
    toward its two borders."""
    return OVER * ramp(N[:, 2], 0.15, 0.55) * ramp(N[:, 1], 0.72, 0.30) * ramp(np.abs(P[:, 0] + 0.0850), 0.0195, 0.0125)


class Kneecap:
    """The bone cut by a frame's plane: its surface behind it with what lies on it, and the shapes of the cut."""

    def __init__(self, frame, lv):
        X, I = bone(lv['h'])
        P, N, I, inside, on = joint().cut(X, vertex_normals(X, I), X, I, lv['seam'])
        cart, front = sheet(inside, CARTILAGE, 0.00003), over_front(P, N)
        off, rounds = to_neighbours(I, len(P)), 3 + int(0.00002 / lv['h'] ** 2)                                 # (fewer where the facets are bigger)
        for _ in range(rounds):                                       # (no creases where two sides of the border are equally far)
            cart = np.where(inside > 0, cart + 0.5 * off(cart[:, None])[:, 0], cart)
            front = front + 0.5 * off(front[:, None])[:, 0]
        cart = np.where(inside > 0, cart * CARTILAGE / cart.max(), cart)
        # the fibres in front end along one clean line, where they are as thin as THIN
        e, s = sides(I)
        d = front[e] - THIN
        cut = (d[:, 0] < 0) != (d[:, 1] < 0)
        k = (d[cut, 0] / (d[cut, 0] - d[cut, 1]))[:, None]
        P, N, cart, front = (np.concatenate([q, q[e[cut, 0]] * (1 - k.reshape(-1, *[1] * (q.ndim - 1))) + q[e[cut, 1]] * k.reshape(-1, *[1] * (q.ndim - 1))]) for q in (P, N, cart, front))
        I, src = cut_sides(I, s, cut, len(front) - int(cut.sum()))
        on = on[src]
        Q, M = frame(P), N @ frame.R.T
        self.cut = largest(section(Q, I, 2, 0.0))
        self.deep = section(Q, I, 2, -DEEP).buffer(-0.00015)          # what still is bone as deep as the layers of the cut face reach
        t = {'cartilage': cart, 'fibres': front}
        own = {'cartilage': on, 'fibres': (front[I].mean(1) > THIN) & ~on}
        pos, nrm, tri, src, far = clip_back(Q, M, I, t['cartilage'][:, None])
        self.solid = Mesh(pos, nrm, tri)
        self.edge = along_cut(pos, tri, on[src], far[:, 0])[:2]       # points along the outline, and which of them lie on the joint surface
        self.layer, self.face = {}, {}
        for k in t:                                                   # (they are thick: laid on the whole bone first, then cut with it)
            T = I[own[k]]
            top = Q + M * t[k][:, None]
            if k == 'cartilage':                                      # (its outer face without the bone's last corners; its rim stays)
                top = evened(top, T, 0.0035, cart > 0.0004)
            pos, nrm, tri, _ = clip_back(top, vertex_normals(top, T), T)
            self.layer[k] = Mesh(pos, nrm, tri)
            d = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
            d = d[~np.isin(d @ [len(Q), 1], d @ [1, len(Q)])]          # (its rim: the sides that no neighbour has the other way round)
            n = len(Q)
            wall = np.vstack([np.column_stack([d[:, 0], d[:, 0] + n, d[:, 1] + n]), np.column_stack([d[:, 0], d[:, 1] + n, d[:, 1]])])
            self.face[k] = _area(section(np.vstack([top, Q - M * 0.0003]), np.vstack([T, T[:, ::-1] + n, wall]), 2, 0.0))


# ------------------------------------------------------------------ the bone inside
# Compact bone: thick in front (4.0 mm in the middle, 4.8 in front of the ridge), a thin plate under the cartilage, thickest on
# the lateral side. The values toward the ends and the borders are approximate.
def wall_half(o, q):
    """On the lengthwise cut (x backward, y up)."""
    h = (q[:, 1] - q[:, 1].min()) / np.ptp(q[:, 1])
    front = np.interp(h, (0, 0.2, 0.45, 0.7, 1), (0.0014, 0.0032, 0.0044, 0.0040, 0.0018))
    return np.maximum(0, -o[:, 0]) ** 2 * front + np.maximum(0, o[:, 0]) ** 2 * 0.0010 + o[:, 1] ** 2 * 0.0013


def wall_across(o, q):
    """On the cut across (x lateral, y forward)."""
    x = (q[:, 0] - q[:, 0].min()) / np.ptp(q[:, 0])
    front = np.interp(x, (0, 0.12, 0.35, 0.62, 0.88, 1), (0.0012, 0.0026, 0.0045, 0.0042, 0.0026, 0.0012))
    back = np.interp(x, (0, 0.4, 0.8, 1), (0.0009, 0.0010, 0.0014, 0.0012))
    return np.maximum(0, o[:, 1]) ** 2 * front + np.maximum(0, -o[:, 1]) ** 2 * back + o[:, 0] ** 2 * 0.0012


def spongy(room, xy, on, ahead, rng, sp, st):
    """The struts of the spongy bone in a cut (room: what the walls leave free): one group runs forward from the joint surface,
    square to it, a second one, farther apart, follows the front wall, and short ones tie them together. xy, on: points along
    the bone's outline, and which of them lie on the joint surface; ahead: the direction to the front."""
    p = shapely.get_coordinates(shapely.segmentize(shapely.geometry.polygon.orient(room, 1).exterior, 4e-4))[:-1]
    d = np.roll(p, -6, axis=0) - np.roll(p, 6, axis=0)
    out = np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    marks_ = out @ ahead > 0.55, on[shapely.STRtree(shapely.points(xy)).nearest(shapely.points(p))] & (out @ ahead < 0.1)
    start = int(np.flatnonzero(marks_[0] & ~np.roll(marks_[0], 1))[0])                                       # where the front begins
    p, out, front, back = (np.roll(q, -start, axis=0) for q in (p, out, *marks_))
    back[:np.flatnonzero(front)[0] + 1] = False
    last = np.flatnonzero(front & (np.arange(len(p)) < np.flatnonzero(back)[0]))[-1]
    front, back = np.arange(last + 1), np.arange(np.flatnonzero(back)[0], np.flatnonzero(back)[-1] + 1)
    value = np.zeros(len(p))
    value[last + 1:back[0]] = 1.0
    value[front] = value[back] = np.nan
    corner, u, into = _field(room, p, value, 3e-4)
    long_ = LineString(p[back]).length
    n = max(3, int(round(long_ / sp)))
    fan = _follow(room, corner, u, 3e-4, *_starts(p, back, room, (np.arange(n) + 0.5 + rng.uniform(-0.2, 0.2, n)) / n * long_))
    along = []
    for far in (1.35 * sp, 3.1 * sp):
        line = LineString(p[front] - out[front] * far).simplify(0.0002)
        for q in shapely.get_parts(shapely.line_merge(line.intersection(room.buffer(st)))):
            if q.length > 6 * sp:
                along.append(shapely.get_coordinates(shapely.segmentize(q, 5e-4)))
    return struts_along(fan, room, rng, sp, st, along)


# ------------------------------------------------------------------ the tendon and the ligament
_RINGS = {}


def rings(h, n=48, steps=11):
    """The end of the quadriceps tendon as rings of n points, from above down to the bone, in the body's coordinates: from the
    front to the medial side, the back, the lateral side. Behind and at the sides it ends on the base of the bone; in front it
    runs over the edge and lies down on the bone's front."""
    if h not in _RINGS:
        P, I = bone(h)
        level = Frame([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]], (0, ENDS[1], 0))                              # (x to the left, y backward: the section seen from above)
        a, b = (section(level(surface(MUSCLES[0], k)[0]), surface(MUSCLES[0], k)[1], 2, 0.0) for k in MUSCLES[1])
        # the base: what looks up, in front of the border of the cartilage; a little short of the bone's two borders
        up = normals(P, I)[:, 1] > 0.5
        far = joint().at(P[I].mean(1))[0]
        foot = largest(unary_union([Polygon(t) for t in P[I[up & (far <= 0)]][:, :, [0, 2]] * [1, -1]]).buffer(0.0003).buffer(-0.0003))
        foot = smooth_outline(largest(foot.buffer(-0.0010)), 0.0015)
        ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
        way = np.column_stack([np.sin(ang), -np.cos(ang)])
        m = np.array([(a.centroid.x + foot.centroid.x) / 2, a.union(b).centroid.y])                          # (halfway between the muscle's line and the middle of the bone)
        top = m + np.sign(way) * np.abs(way) ** 0.72 * np.array(TENDON) / 2                                    # (a flat band, thinner toward its two borders)
        q = np.array(foot.centroid.coords[0]) + way * np.ptp(shapely.get_coordinates(foot), axis=0) / 2
        q = shapely.get_coordinates(shapely.line_interpolate_point(foot.exterior, shapely.line_locate_point(foot.exterior, shapely.points(q))))
        lay = lambda x, y: until(np.column_stack([x, y, np.full(n, 0.05)]), np.tile([0, 0, -1.0], (n, 1)), P[I], 0.1)   # (how far behind z = 0.05 the bone's front lies)
        front = ramp(-way[:, 1], 0.2, 0.9)
        y = 0.47 - until(np.column_stack([q[:, 0], np.full(n, 0.47), -q[:, 1]]), np.tile([0, -1.0, 0], (n, 1)), P[I], 0.03)
        y = y - 0.0004 - 0.0050 * front
        z = 0.05 - lay(q[:, 0], y)
        low = np.column_stack([q[:, 0], y, -q[:, 1] * (1 - front) + (z + OVER) * front])
        high = np.column_stack([top[:, 0], np.full(n, ENDS[1]), -top[:, 1]])
        far = np.linalg.norm(low - high, axis=1)[:, None]
        along = np.column_stack([np.zeros(n), np.full(n, -0.002), 0.05 - lay(q[:, 0], y - 0.002) - z])         # (how the bone's front runs down from there)
        end = (low - high) / far * (1 - front[:, None]) + along / np.linalg.norm(along, axis=1)[:, None] * front[:, None]
        k = np.linspace(0, 1, steps)[:, None, None]
        out = ((1 + 2 * k) * (1 - k) ** 2 * high + k * (1 - k) ** 2 * far * [0, -1.0, 0] + k * k * (3 - 2 * k) * low + k * k * (k - 1) * far * end)
        # a little longer at both ends: its upper end is a cut face too, its lower one sinks into the layer of fibres and the bone
        _RINGS[h] = np.concatenate([out[:1] + [0, 0.002, 0], out, low[None] + (end * 0.0025 - [0, 0, 0.8 * OVER]) * front[:, None] - [0, 0.0003, 0] * (1 - front[:, None])])
    return _RINGS[h]


def closed(R):
    """Rings of points one under the other as a closed surface."""
    m, n, _ = R.shape
    P = np.vstack([R.reshape(-1, 3), R[0].mean(0), R[-1].mean(0)])
    i, j = (q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'))
    a, b = i * n + j, i * n + (j + 1) % n
    T = np.vstack([np.column_stack([a, b, b + n]), np.column_stack([a, b + n, a + n])])
    j = np.arange(n)
    T = np.vstack([T, np.column_stack([np.full(n, m * n), (j + 1) % n, j]), np.column_stack([np.full(n, m * n + 1), (m - 1) * n + j, (m - 1) * n + (j + 1) % n])])
    v = P[T]
    return P, T if (np.cross(v[:, 0], v[:, 1]) * v[:, 2]).sum() > 0 else T[:, ::-1]


def cut_strap(P, I, frame, end):
    """A tendon's or a ligament's closed surface behind the plane of the cut (its face there is drawn by strap_face) and up to
    the plane where it ends, with its face at that one."""
    solid, cut = cut_solid(P, I, frame, DEEP + 0.0001)
    caps = [prism(g, 0.0, 0.0, bottom=False, walls=False).transformed(p.to(frame)) for p, g in faces_at(P, I, frame, [end])]
    return [ended(solid, frame, [end]), *caps], largest(cut)


def crossing(R, frame):
    """Where rings of points meet a frame's plane: the front and the back border of the cut, from the first ring to the last."""
    out = []
    for r in R:
        q = frame(r)
        i = np.flatnonzero((q[:, 2] < 0) != (np.roll(q, -1, axis=0)[:, 2] < 0))
        j = (i + 1) % len(q)
        p = q[i] + (q[j] - q[i]) * (q[i, 2] / (q[i, 2] - q[j, 2]))[:, None]
        out.append(p[np.argsort(p[:, 0])][[0, -1], :2])
    return np.array(out).transpose(1, 0, 2)


def borders(g, heights):
    """A strap's section in the lengthwise cut: its front and its back border at these heights, without the corners of the
    model's facets."""
    x = np.array([g.intersection(LineString([(-1, v), (1, v)])).bounds for v in heights])[:, [0, 2]]
    for _ in range(3):
        x[1:-1] = (x[:-2] + 2 * x[1:-1] + x[2:]) / 4
    return np.column_stack([x[:, 0], heights]), np.column_stack([x[:, 1], heights])


def outline(front, back):
    return Polygon(np.vstack([front, back[::-1]])).buffer(0)


def strap(front, back):
    """The cut face of a tendon or a ligament between its two borders (curves with the same number of points), with its fibres
    drawn as lines side by side from end to end."""
    n = max(2, int(round(np.linalg.norm(front - back, axis=1).mean() / FIBRES)))
    k = np.linspace(0, 1, 2 * n + 1)
    m, w = len(front), len(k)
    P = front[:, None] * (1 - k)[None, :, None] + back[:, None] * k[None, :, None]
    i, j = (q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(w - 1), indexing='ij'))
    a = i * w + j
    T = np.vstack([np.column_stack([a, a + 1, a + w + 1]), np.column_stack([a, a + w + 1, a + w])])
    pos = np.column_stack([P.reshape(-1, 2), np.full(m * w, FACE)])
    return Mesh(pos, np.tile([0, 0, 1.0], (m * w, 1)), T, line=np.tile(np.arange(w) % 2, m)).oriented()


def only_in(m, g):
    """Of a flat mesh what lies in a shape: triangles that its outline crosses are cut there, the drawn lines go on as they were."""
    flat = shapely.polygons(m.pos[m.tri][:, :, :2])
    shapely.prepare(g)
    whole, some = shapely.covers(g, flat), shapely.intersects(g, flat)
    out = Mesh(m.pos, m.nrm, m.tri[whole], m.pale, m.line)
    for t, f in zip(m.tri[some & ~whole], flat[some & ~whole]):
        (a, b, c), v = m.pos[t][:, :2], m.line[t]
        for q in polys_of(f.intersection(g)):
            p, tri = triangulate(shapely.geometry.polygon.orient(q, 1.0))
            k = np.linalg.solve(np.array([b - a, c - a]).T, (p - a).T).T                                      # (how far along the triangle's two sides)
            out.add(Mesh(np.column_stack([p, np.full(len(p), FACE)]), np.tile([0, 0, 1.0], (len(p), 1)), tri, line=v[0] + k @ (v[1:] - v[0])))
    return out.oriented()


def strap_face(own, lines, bone):
    """The cut face of a tendon or a ligament: own, its shape (a hair of it under the bone, which covers it), with its fibres
    as far as the strap goes that they are drawn on; and the short walls that join it to the solid behind."""
    own = _area(own.difference(bone.buffer(-0.00012)))
    drawn = only_in(lines, own)
    rest = _area(own.difference(unary_union(shapely.polygons(lines.pos[lines.tri][:, :, :2])).buffer(-1e-6)))
    return [drawn, prism(rest, FACE, FACE, bottom=False, walls=False), prism(own, -DEEP - 0.0002, FACE, top=False, bottom=False)]


# ------------------------------------------------------------------ the two pieces
def face(B, lv, rng, wall, ahead, tol):
    """The layers of a cut face of the bone, as they are drawn, and the room inside its wall."""
    g = largest(smooth_outline(B.cut, 0.0003))
    room = largest(lined_in(g, wall).intersection(B.deep))
    spaces = marrow(room, spongy(room, *B.edge, ahead, rng, lv['sp'], lv['st']), Polygon(), lv['st'])[1]
    return room, fitted({'wall': g.difference(room), 'spaces': spaces, 'struts': room.difference(spaces), **B.face}, tol)


def piece(k, lv, rng):
    frame, out = FRAMES[k], Parts()
    B = Kneecap(frame, lv)
    tol = min(lv['tol'], 0.3 * lv['st'])
    room, drawn = face(B, lv, rng, *{'half': (wall_half, np.array([-1.0, 0])), 'across': (wall_across, np.array([0, 1.0]))}[k], tol)
    out.put('bc_compact_bone', B.solid)
    out.bone(drawn, room, [B.cut], DEEP, lv['tol'] * 1.2, marrow='bc_yellow_marrow')
    for layer, name in (('cartilage', 'bc_articular_cartilage'), ('fibres', 'bc_quadriceps_tendon')):
        out.put(name, B.layer[layer], prism(drawn[layer], 0.0, 0.0, bottom=False, walls=False))
    if k == 'half':
        own = unary_union([drawn[q] for q in ('wall', 'struts', 'spaces', 'cartilage')])
        R = rings(lv['h'])
        top, bottom = plane((0, ENDS[1], 0), (0, 1, 0)), plane((0, ENDS[0], 0), (0, -1, 0))
        behind = {'bc_quadriceps_tendon': cut_strap(*closed(R), frame, top)[0]}
        above = crossing(R[1:-1], frame)
        behind['lig.patellar'], g = cut_strap(*surface(*LIGAMENT, lv['h']), frame, bottom)
        below = borders(g, np.linspace(g.bounds[3] - 0.0006, ENDS[0], 16))
        # the two cut faces with the fibres in front of the bone between them: one smooth outline, no notch where they meet
        tendon, ligament = outline(*above), outline(*below)
        whole = unary_union([tendon, ligament, drawn['fibres'], own])
        fill = unary_union([q for q in polys_of(whole.buffer(0.004).buffer(-0.004).difference(whole)) if q.distance(drawn['fibres']) < 1e-4 and q.area > 1e-9])
        up = Polygon([(-1, ACROSS), (1, ACROSS), (1, 1), (-1, 1)])
        out.put('bc_quadriceps_tendon', *behind['bc_quadriceps_tendon'], *strap_face(unary_union([tendon, fill.intersection(up)]), strap(*above), own.union(drawn['fibres'])))
        out.put('lig.patellar', *behind['lig.patellar'], *strap_face(unary_union([ligament, fill.difference(up)]), strap(*below), own.union(drawn['fibres'])))
    return out


_LAYOUT = {}


def layout():
    """Where the two pieces stand, side by side round the origin: the lengthwise cut on the left. The same at every level of detail."""
    if not _LAYOUT:
        P = bone(FINE)[0]
        lo, hi = {}, {}
        for k, f in FRAMES.items():
            q = f(np.vstack([P, rings(FINE).reshape(-1, 3), surface(*LIGAMENT)[0]]) if k == 'half' else P)
            q = q[q[:, 2] <= 0]
            q = q[q[:, 1] >= ENDS[0]] if k == 'half' else q
            lo[k], hi[k] = q.min(0)[:2], q.max(0)[:2]
        wide = (hi['half'] - lo['half'])[0] + GAP + (hi['across'] - lo['across'])[0]
        _LAYOUT.update(half=translate(-wide / 2 - lo['half'][0], -(lo['half'] + hi['half'])[1] / 2, 0.0),
                       across=translate(wide / 2 - hi['across'][0], -(lo['across'] + hi['across'])[1] / 2, 0.0))
    return _LAYOUT


def patella_view(lv, rng, k):
    """One piece of the view, where it stands."""
    return {name: m.transformed(layout()[k]) for name, m in piece(k, lv, rng).items()}
