# Cut view of a tooth in its socket, from the app's own models (tooth and jaw: models/skull_full.glb; the border between crown
# and root, and the cusps: the landmarks painted and pinned on it: models/skull/landmark*.json). One view for each of the 14
# kinds of teeth in the model, made from the right tooth.
# What the models do not hold (enamel, dentine, pulp, cement, periodontal ligament, gum, the inside of the jaw) is drawn from
# published measurements: facts_research_7.json, block "measures".
#   The front teeth, the premolars and the upper molars are cut from the cheek (or lip) to the tongue and seen from the front of the
#   row of teeth (mesial), the cheek side to the left; the lower molars, whose two roots stand one behind the other, are cut along
#   the row and seen from the cheek, the front of the mouth to the right.
# A tooth is small: the view is drawn K times larger than real, as the views of the fingers are drawn 3 times larger. Every length
# is given in real millimetres here and becomes the view's metres with MM. Needs scipy too.
import base64
import itertools
import json
import math
import os
import subprocess

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from cut_face import _area, fitted, marrow
from femur_cut import clip_back, read_part, section, smooth_outline, trabecular_holes, vertex_normals
from geom import Mesh, polys_of, prism, rot_z, translate, tube
from joint_surface import cut_sides, dots, sides
from spine_cut import ROOT, Frame, Parts, ended, faces_at, largest, lined_in, pieces, plane, rounded, welded, within

SKULL = os.path.join(ROOT, 'models', 'skull_full.glb')
K = 4.0
MM = K / 1000
_marks = lambda name: json.load(open(os.path.join(ROOT, 'models', 'skull', name), encoding='utf-8'))
PAINT = _marks('landmark_regions_full.json')['marks']
PINS = {q['id']: np.array(q['p']) for q in _marks('landmarks.json')['landmarks']}

# seen: the side a tooth is seen from. through: what the plane of the cut goes through besides the middle of the neck: the
# middles of these roots, or a place beside it (mm, toward the cheek), where one of a root's two canals runs; or, instead of the
# neck, the jaw's canal under the tooth.
CUTS = {**{n: ('mesial', {'root': 0.0}) for n in ('11', '12', '13', '41', '42', '43', '44', '45')},
        **{n: ('mesial', {'facial': 0.0, 'lingual': 0.0}) for n in ('14', '15', '16', '17')},
        '46': ('facial', {'mesial': 0.45, 'distal': 0.0, 'canal': 0.0}), '47': ('facial', {'mesial': 0.45, 'distal': 0.0})}
# enamel, mm: at the contact areas (mesial, distal: measured in every kind of tooth), on the facial and the lingual side, over
# the cusps or the edge, and at the bottom of the grooves
ENAMEL = {'11': (0.74, 0.84, 1.00, 0.75, 1.10, 0.75), '12': (0.70, 0.79, 0.90, 0.70, 1.00, 0.70), '13': (1.03, 1.14, 1.15, 0.95, 1.30, 0.95),
          '14': (1.03, 1.15, 1.25, 1.25, 1.40, 0.80), '15': (1.09, 1.21, 1.30, 1.35, 1.45, 0.80), '16': (1.20, 1.33, 1.40, 1.55, 1.45, 0.85), '17': (1.28, 1.43, 1.45, 1.60, 1.50, 0.90),
          '41': (0.60, 0.68, 0.75, 0.60, 1.00, 0.60), '42': (0.68, 0.77, 0.80, 0.65, 1.00, 0.65), '43': (0.90, 1.08, 1.05, 0.85, 1.25, 0.85),
          '44': (1.06, 1.16, 1.20, 1.05, 1.35, 0.80), '45': (1.17, 1.27, 1.25, 1.15, 1.45, 0.80), '46': (1.26, 1.39, 1.60, 1.45, 1.40, 0.85), '47': (1.32, 1.44, 1.60, 1.45, 1.45, 0.90)}
RISE = (0, 0.04, 0.10, 0.30, 0.50, 0.65, 1), (0, 0.25, 0.43, 0.74, 0.90, 1, 1)                       # how it thickens from the neck line up (share of the crown's height: share of the thickness)
# The pulp. Lengths measured in teeth of average size grow with the height of the crown. For each tooth: the height of an average
# crown; how far the pulp's horns stay from the tips of the cusps (or its end from the edge of a front tooth); and, in a tooth
# with one chamber above one canal or two, the chamber's share of the tooth's width at the neck, from cheek to tongue and along the row
PULP = {'11': (10.5, 5.2, 0.30, 0.32), '12': (9.0, 4.9, 0.31, 0.29), '13': (10.0, 5.6, 0.35, 0.26), '14': (8.5, 5.9, 0.46, 0.27), '15': (8.5, 5.9, 0.44, 0.27), '16': (7.5, 5.5), '17': (7.0, 5.5),
        '41': (9.0, 4.5, 0.32, 0.23), '42': (9.5, 4.7, 0.32, 0.23), '43': (11.0, 5.9, 0.35, 0.25), '44': (8.5, 5.7, 0.34, 0.27), '45': (8.0, 5.6, 0.36, 0.27), '46': (7.5, 5.2), '47': (7.0, 5.2)}
WALL = 0.272                                                          # a molar's chamber: how thick the tooth is round it at the neck, the same on all sides, as a share of the neck's width
FLOOR = 2.9                                                           # and how high its floor lies above the place where the roots part
TALL = 3.4                                                            # its height up to the horns at most (in a tooth whose roots part far down)
DENT = 1.3                                                            # how far the middle of the chamber's roof lies below its horns
# canals: diameter from cheek to tongue and along the row, at these distances from the opening at the root's tip
AWAY = 0, 0.5, 1, 2, 5, 9
CANAL = {'wide': ((0.42, 0.32, 0.42, 0.55, 0.95, 1.30), (0.34, 0.27, 0.32, 0.38, 0.55, 0.80)), 'narrow': ((0.36, 0.26, 0.32, 0.38, 0.50, 0.65), (0.32, 0.24, 0.28, 0.33, 0.45, 0.60)),
         'round': ((0.40, 0.32, 0.38, 0.48, 0.75, 1.00), (0.40, 0.31, 0.37, 0.46, 0.68, 0.95))}
LIGAMENT = (0, 0.45, 1), (0.30, 0.20, 0.28)                           # the periodontal ligament's thickness from the edge of the bone to the tip of the root
PLATE = 0.45                                                          # the thinnest the bone gets over a root
ATTACHED = 4.0                                                        # how far below the neck line the gum goes on; there the lining of the mouth begins, which is not drawn
CREST = 1.3                                                           # how far below the neck line the bone ends
BEVEL = 0.45, 1.1                                                     # on the cheek's and the tongue's side it runs out to a thin edge there: how thick that is, and how much thicker the bone gets with every mm below it
GUM = 1.5, 1.15, 1.0, 1.6                                             # the gum: how far above the neck line it ends on the cheek's and the tongue's side, how thick it is there and over the bone; how much higher it stands between two teeth
CEMENT, THIN = (0.10, 0.22), (0.05, 0.18)                             # at the neck and at the tip of the root: in the whole tooth (drawn thicker than real), in the enlarged piece
SOCKET = 0.28                                                         # compact bone: round the socket,
RIDGE = 0.40                                                          # on the edge between two teeth,
PLATES = {'4': ((0, 3, 9, 15), (0.9, 1.4, 2.2, 2.6), (0.9, 1.5, 2.1, 2.3)), '1': ((0, 3, 9, 15), (0.8, 1.0, 1.2, 1.2), (0.9, 1.3, 1.5, 1.4))}   # the outer plates by the distance from the neck line: on the side of the cheek, of the tongue
BLOCK = {'1': (3.2, 5.5, 5.5), '14': (3.2, 5.5, 4.0), '15': (3.2, 5.5, 4.0), '16': (5.0, 5.5, 3.0), '17': (5.0, 5.5, 3.0),              # how far the block goes on beyond the root: below its tip (over the upper molars as far as into the sinus),
         '4': (3.2, None, None), '41': (2.2, 3.0, 5.5), '42': (2.2, 3.0, 5.5), '43': (2.2, 3.0, 5.5)}                                  # toward the cheek and toward the tongue (None: as far as the jaw; the jaw of the model is low: its lower edge would stand too near to the long roots of the front teeth)
UNDER = 0.9                                                           # the least bone between a root and the jaw's canal
HOLLOW = 1.25                                                         # half the width of the jaw's canal, the same in all (in the model it is narrower)
BUNDLE = {'nerve': (0.70, -0.42, -0.05), 'vein': (0.28, 0.90, -0.15), 'artery': (0.22, 0.42, 0.50)}      # what runs in it: half width, how far above its middle and how far toward the tongue (the vessels above the nerve, the artery on the tongue's side of the vein: Kim 2009, Pogrel 2009)
SUPPLY = {'41': ('nerve.incisive', 'artery.inferior_alveolar', 'vein.inferior_alveolar'), '45': ('nerve.inferior_alveolar', 'artery.inferior_alveolar', 'vein.inferior_alveolar'),      # the first tooth of a group: which nerve, artery and vein its strands are
          '11': ('nerve.anterior_superior_alveolar', 'artery.anterior_superior_alveolar', 'bc_superior_alveolar_veins'), '14': ('nerve.middle_superior_alveolar', 'artery.posterior_superior_alveolar', 'bc_superior_alveolar_veins'),
          '16': ('nerve.posterior_superior_alveolar', 'artery.posterior_superior_alveolar', 'bc_superior_alveolar_veins')}
TWIGS = {'artery': -0.42, 'nerve': 0.0, 'vein': 0.42}                  # how they lie side by side in a root's canal (shares of its half width)


def ramp(x, a, b):
    """0 at a, 1 at b, smooth between them."""
    k = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def painted(mark, I, n):
    """The values a painted landmark has at a surface's n points: below 0 inside, 0 on its border, above 0 just outside, else nan."""
    m, at, tri = PAINT[mark]['full'], -1, []
    for skip, many in zip(m['t'][::2], m['t'][1::2]):
        at += skip + 1
        tri += range(at, at + many + 1)
        at += many
    out = np.full(n, np.nan)
    out[np.unique(I[tri])] = np.frombuffer(base64.b64decode(m['g'] + '=' * (-len(m['g']) % 4)), np.int8) / 127
    return out


def levels(P, I, top, step):
    """The roots of a tooth that stands upright, from the level top down: for each a list of (level, its section there). Above the
    place where two of them part they share theirs."""
    lines, done = [], []
    for y in np.arange(top, P[:, 1].min(), -step):
        here = polys_of(section(P, I, 1, y))
        new = []
        for line in lines or [[]]:
            kids = [q for q in here if q.intersection(line[-1][1]).area > 0.2 * min(q.area, line[-1][1].area)] if line else [largest(section(P, I, 1, y))]
            new += [line + [(y, q)] for q in kids]
            done += [] if kids else [line]
        lines = new
    out = []
    for line in sorted(done + lines, key=len, reverse=True):          # (a tip that is not even has short ends of its own: they are no roots)
        shared = max((sum(a[1] is b[1] for a, b in zip(line, other)) for other in out), default=0)
        if (len(line) - shared) * step > 1.5 * MM:
            out.append(line)
    return out


class Tooth:
    """A tooth of the model, K times enlarged, in the frame of its cut: v up along its length (its crown up, also in the upper
    jaw), w toward the viewer, the origin where the cut goes past the middle of the neck line."""

    def __init__(self, n, cut=None):
        self.n, self.upper, name = n, n[0] == '1', 'tooth_' + n
        P, I = read_part(SKULL, name)
        crown, root = (painted('tooth.%s@%s' % (k, name), I, len(P)) for k in ('crown', 'root'))
        on = np.where(np.isnan(crown), root, -crown)                  # (above 0: the crown, below 0: the root)
        e = sides(I)[0]
        e = e[(on[e[:, 0]] < 0) != (on[e[:, 1]] < 0)]
        k = (on[e[:, 0]] / (on[e[:, 0]] - on[e[:, 1]]))[:, None]
        o = (P[e[:, 0]] * (1 - k) + P[e[:, 1]] * k).mean(0)
        mid = P[I].mean(1)
        own = on[I].mean(1)
        up = mid[own > 0].mean(0) - mid[own < 0].mean(0)
        up /= np.linalg.norm(up)
        pin = lambda k: PINS['tooth.%s_surface@%s' % (k, name)]
        f = pin('facial') - pin('lingual')
        f -= up * (f @ up)
        f /= np.linalg.norm(f)
        m = np.cross(up, f)
        m *= np.sign(m @ (pin('mesial') - pin('distal')))
        # its roots, in a frame that stands upright: mesially, up, toward the cheek
        seen, through = self.seen, self.through = cut or CUTS[n]
        axes = np.array([m, up, f])
        roots = levels((P - o) @ axes.T * K, I, -0.5 * MM, 0.5 * MM)
        at = lambda r, k=-1: np.array([r[k][1].centroid.x, r[k][0], r[k][1].centroid.y])
        row = n in ('46', '47')                                       # (their two roots stand one behind the other)
        roots.sort(key=lambda r: -at(r)[0 if row else 2])
        names = {1: ['root'], 2: ['mesial', 'distal'] if row else ['facial', 'lingual'], 3: ['facial', 'distal', 'lingual']}[len(roots)]
        if len(roots) == 3:                                           # (the upper molars: two roots toward the cheek, the front one first)
            roots = sorted(roots[:2], key=lambda r: -at(r)[0]) + roots[2:]
        roots = dict(zip(names, roots))
        # the plane of the cut
        aims = [(at(roots[k], int(len(roots[k]) * 0.72)) + [0, 0, beside * MM]) @ axes for k, beside in through.items() if k in roots]
        if 'canal' in through:
            jaw = welded(*read_part(SKULL, 'mandible'))
            holes = [Polygon(q) for g in polys_of(section((jaw[0] - o) @ axes.T * K, jaw[1], 0, 0.0)) for q in g.interiors]
            low = min(r[-1][0] for r in roots.values())
            hole = min((q for q in holes if q.area < 3 * MM ** 2 and q.centroid.x < low), key=lambda q: np.hypot(q.centroid.x - low, q.centroid.y))
            aims.append(np.array([0, hole.centroid.x, hole.centroid.y]) @ axes)
        w = np.cross(*(aims[:2] if len(aims) == 2 else (aims[0], f if seen == 'mesial' else m) if len(aims) == 1 else (aims[1] - aims[0], aims[2] - aims[0])))
        w *= np.sign(w @ (m if seen == 'mesial' else f)) / np.linalg.norm(w)
        o = o + w * (aims[0] @ w) / K                                 # (the origin: beside the middle of the neck, in the plane)
        v = up - w * (up @ w)
        v /= np.linalg.norm(v)
        self.frame = Frame([np.cross(v, w), v, w], o)
        self.m, self.f = self.frame.R @ m, self.frame.R @ f           # the directions mesially and toward the cheek, in this frame
        self.P, self.I, self.on = self.frame(P) * K, I, on
        lines = levels(self.P, I, -0.5 * MM, 0.25 * MM)
        tip = {k: self.frame.R @ (at(r) @ axes - w * (aims[0] @ w)) for k, r in roots.items()}
        self.roots = {k: min(lines, key=lambda r: np.linalg.norm(at(r) - tip[k])) for k in names}
        self.top = self.P[:, 1].max()
        self.cusps = {k.split('@')[0].split('.')[-1][:-5]: self.frame(q[None])[0] * K for k, q in PINS.items() if k.endswith('_cusp@' + name)}


def eased(I, value, rounds, fixed):
    """Values at a surface's points, each drawn halfway to the mean of its neighbours', a number of times; the fixed ones stay."""
    e = sides(I)[0]
    a, b = np.vstack([e, e[:, ::-1]]).T
    many = np.maximum(np.bincount(a, minlength=len(value)), 1)
    for _ in range(rounds):
        value = np.where(fixed, value, (value + np.bincount(a, value[b], len(value)) / many) / 2)
    return value


class Tissues:
    """The surfaces of a tooth's hard tissues, with facets of the size h: its own surface (P: enamel on the crown, cement on the
    root; crown: which triangles are which), and with the same corners that of the dentine inside (D)."""

    def __init__(self, T, h, cement=CEMENT):
        P, I, on = rounded(T.P, T.I, h, value=T.on)
        on = np.where(np.abs(on) < 0.05, 0, on)
        e, s = sides(I)                                               # (split along the neck line)
        cut = on[e[:, 0]] * on[e[:, 1]] < 0
        k = (on[e[cut, 0]] / (on[e[cut, 0]] - on[e[cut, 1]]))[:, None]
        I = cut_sides(I, s, cut, len(P))[0]
        P, on = np.vstack([P, P[e[cut, 0]] * (1 - k) + P[e[cut, 1]] * k]), np.concatenate([on, np.zeros(int(cut.sum()))])
        self.T, self.P, self.I, self.N = T, P, I, vertex_normals(P, I)
        self.crown = on[I].max(1) > 0
        self.on, self.neck = on, np.flatnonzero(on == 0)
        far = cKDTree(P[self.neck]).query(P)[0]
        self.enamel = np.where(on > 0, self.enamel_at(far), 0.0)
        self.enamel = eased(I, self.enamel, 6, on <= 0)
        deep = -P[:, 1] / -P[:, 1].min()
        self.cement = np.where(on < 0, np.interp(deep, (0, 1), cement) * ramp(far, 0, 1.2 * MM), 0) * MM
        self.D = P - self.N * self.cement[:, None]
        self.D[on > 0] = self.under_enamel(np.flatnonzero(on > 0))
        self.D = np.column_stack([eased(I, q, math.ceil(4 * (0.55 * MM / h) ** 2), on <= 0) for q in self.D.T])     # (an even border)

    def enamel_at(self, far):
        """How thick the enamel is at every point, measured square to the surface. far: the distance from the neck line."""
        T, N = self.T, self.N
        mesial, distal, facial, lingual, cusp, groove = np.array(ENAMEL[T.n]) * MM
        a, b = N @ T.m, N @ T.f
        side = [np.maximum(q, 0) ** 2 + 1e-9 for q in (a, -a, b, -b)]
        t = sum(q * k for q, k in zip(side, (mesial, distal, facial, lingual))) / sum(side)
        top = N[:, 1] > 0.5
        low = self.P[top][:, 1].min() if len(T.cusps) else 0.75 * T.top
        over = groove + (cusp - groove) * ramp(self.P[:, 1], low, 0.93 * T.top)
        t = t + (over - t) * ramp(N[:, 1], 0.35, 0.75)
        return t * np.interp(far / T.top, *RISE)

    def under_enamel(self, i):
        """Where the dentine's surface lies under these points of the crown: on the way to the middle of the crown, at the first
        place that is as far from the surface as the enamel is thick there."""
        T, P = self.T, self.P
        S, t = dots(P, self.I, 0.25 * MM)
        a, b, c = (P[self.I[t, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        n /= (n ** 2).sum(1, keepdims=True) + 1e-30
        w = np.stack([(np.cross(c - b, S - b) * n).sum(1), (np.cross(a - c, S - c) * n).sum(1)], 1)
        thick = np.append((np.column_stack([w, 1 - w.sum(1)]) * self.enamel[self.I[t]]).sum(1), 0)
        near = cKDTree(S)
        g = section(P, self.I, 1, 0.35 * T.top)
        way = np.array([g.centroid.x, 0.35 * T.top, g.centroid.y]) - P[i]
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        s = np.zeros(len(i))
        for _ in range(18):                                           # (no step is longer than what is missing: none goes too far)
            d, j = near.query(P[i] + way * s[:, None], distance_upper_bound=1.02 * thick.max())
            s += np.maximum(thick[j] - d, 0)
        full = np.zeros(len(P))
        full[i] = s
        full = eased(self.I, full, 2, np.isin(np.arange(len(P)), i, invert=True))
        return P[i] + way * full[i][:, None]


def iso(F, lo, step):
    """The surface on which a field, given at the points of a grid, is 0 (inside it is below 0): points and triangles, by
    marching tetrahedra."""
    N, S = F.size, F.ravel()
    jump = np.array([F.shape[1] * F.shape[2], F.shape[2], 1])
    first = np.arange(N).reshape(F.shape)[:-1, :-1, :-1].ravel()
    low = np.minimum.reduce([F[i:F.shape[0] - 1 + i, j:F.shape[1] - 1 + j, k:F.shape[2] - 1 + k] for i, j, k in np.ndindex(2, 2, 2)]).ravel()
    high = np.maximum.reduce([F[i:F.shape[0] - 1 + i, j:F.shape[1] - 1 + j, k:F.shape[2] - 1 + k] for i, j, k in np.ndindex(2, 2, 2)]).ravel()
    first, sidesof = first[(low < 0) & (high >= 0)], []
    for p in itertools.permutations(range(3)):
        T = first[:, None] + np.concatenate([[0], np.cumsum(jump[list(p)])])
        inside = S[T] < 0
        many = inside.sum(1)
        T = np.take_along_axis(T, np.argsort(~inside, axis=1, kind='stable'), 1)
        for k, tris in ((1, [((0, 1), (0, 2), (0, 3))]), (3, [((0, 3), (1, 3), (2, 3))]), (2, [((0, 2), (0, 3), (1, 3)), ((0, 2), (1, 3), (1, 2))])):
            sidesof += [T[many == k][:, np.array(t)] for t in tris]
    E = np.concatenate(sidesof).reshape(-1, 2)
    key, I = np.unique(E[:, 0] * N + E[:, 1], return_inverse=True)
    a, b = key // N, key % N
    at = lambda i: np.column_stack(np.unravel_index(i, F.shape)) * step + lo
    P, out = at(a) + (at(b) - at(a)) * (S[a] / (S[a] - S[b]))[:, None], at(b) - at(a)
    I = I.reshape(-1, 3)
    n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    back = (n * out[I].sum(1)).sum(1) < 0
    I[back] = I[back][:, [0, 2, 1]]
    return P, I[np.linalg.norm(n, axis=1) > 1e-16]


def smin(a, b, k):
    """The smaller of two fields, with a round hollow of about the size k where they meet."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def oval(u, w, a, b):
    """About how far places lie outside of an ellipse with these half axes round 0."""
    q, g = np.hypot(u / a, w / b), np.hypot(u / a ** 2, w / b ** 2)
    return np.where(g > 1e-9, q * (q - 1) / np.maximum(g, 1e-9), -np.minimum(a, b))


class Pulp:
    """The pulp of a tooth as a field in its frame (everything in real millimetres): the chamber in the crown with a horn under
    each cusp, and the canals of the roots, each as far as its opening beside the root's tip. A canal that the cut goes through
    lies in the plane of the cut all along."""

    def __init__(self, T):
        base = Tissues(T, 0.8 * MM)
        self.T, self.k = T, T.top / MM / PULP[T.n][0]
        self.dentine = self.mm(largest(section(base.D, base.I, 2, 0.0)))                                      # (in the plane of the cut)
        S, t = dots(base.P, base.I, 0.3 * MM)
        self.skin, self.near = (S / MM, base.N[base.I[t]].mean(1)), cKDTree(S / MM)
        neck = self.mm(next(iter(T.roots.values()))[0][1])            # the tooth's section just below the neck line
        self.middle = np.array(neck.centroid.coords[0])
        toward = T.f[[0, 2]] / np.linalg.norm(T.f[[0, 2]])            # (toward the cheek, in the plane across the tooth)
        self.across = np.array([toward, [-toward[1], toward[0]]])
        wide = np.ptp((shapely.get_coordinates(neck) - self.middle) @ self.across.T, axis=0)                  # the neck's width from cheek to tongue, and along the row
        lines = list(T.roots.values())
        parted = lambda line: next((i for i, q in enumerate(line) if all(q[1] is not r[1] for o in lines if o is not line for r in o)), 0)
        self.molar, self.tips = len(T.cusps) >= 4, [(q[[0, 2]] / MM, q[1] / MM - PULP[T.n][1] * self.k) for q in T.cusps.values()]
        if self.molar:
            self.wall = WALL * wide.mean()
            self.size = wide / 2 - self.wall
            self.floor = max(max(line[parted(line)][0] for line in lines) / MM + FLOOR * self.k, np.mean([v for _, v in self.tips]) - TALL * self.k)
        else:
            self.size, self.floor = wide * PULP[T.n][2:] / 2, -1.5 * self.k
            self.middle = np.array([self.dentine.intersection(LineString([(-50, 0), (50, 0)])).centroid.x, 0])
        kinds = {'root': [('wide', 0)], 'mesial': [('narrow', 0), ('narrow', 1)], 'distal': [('wide' if T.n[0] == '4' else 'narrow', 0)], 'facial': [('narrow', 0)], 'lingual': [('round' if self.molar else 'narrow', 0)]}
        self.canals = [self.canal(line, parted(line), kind, second, name in T.through and not second) for name, line in T.roots.items() for kind, second in kinds[name]]

    @staticmethod
    def mm(g):
        return shapely.transform(g, lambda q: q / MM)

    def outside(self, X):
        """How far places lie outside of the tooth's surface (below 0: inside)."""
        d, j = self.near.query(X)
        return d * np.sign(((X - self.skin[0][j]) * self.skin[1][j]).sum(1))

    def canal(self, line, own, kind, second, cut):
        """A canal, by levels from its opening up: their heights, where its middle lies there, its two half diameters. own: from
        which level on the root stands alone; second: whether it is the one behind of a root's two canals."""
        T, y, mid, room = self.T, [], [], []
        for v, g in line[own:]:
            g = self.mm(g)
            r = math.sqrt(g.area / math.pi)
            core = g.buffer(-0.36 * r)
            c = np.array(g.centroid.coords[0])
            if cut:
                h = g.intersection(LineString([(-50, 0), (50, 0)]))
                c = np.array([h.centroid.x if h.length else c[0], 0.0])
            elif second:
                c = c + [0, 0.8 * (core.bounds[1] - c[1])] if not core.is_empty else c
            y.append(v / MM)
            mid.append(c if cut or core.is_empty else shapely.shortest_line(core, Point(c)).coords[0])
            room.append(r)
        y, mid, room = np.array(y), np.array(mid), np.array(room)
        if not own:                                                   # a tooth with one root: on through the crown, in the middle of the dentine
            top = np.arange(self.dentine.bounds[3] - 0.4, y[0], -0.25)
            h = [self.dentine.intersection(LineString([(-50, v), (50, v)])) for v in top]
            y, mid, room = np.concatenate([top, y]), np.vstack([[(q.centroid.x, 0) for q in h], mid]), np.concatenate([np.full(len(top), room[0]), room])
        else:                                                         # else: up to the corner of the chamber's floor that is nearest to the root
            p = self.across @ (mid[0] - self.middle)
            r = CANAL[kind][0][-1] * self.k / 2                       # (its outer wall goes on into the chamber's)
            start = self.middle + p / np.hypot(*p) * (1 / np.hypot(*(p / np.hypot(*p) / self.size)) - r) @ self.across
            if cut:
                start[1] = 0
            high = self.floor + 1.2 * self.k
            top = np.arange(high, y[0], -0.25)
            s = ((top - y[0]) / (high - y[0]))[:, None]
            lean = (mid[0] - mid[4]) / (y[0] - y[4]) * (high - y[0])
            way = mid[0] * (1 + 2 * s) * (1 - s) ** 2 + lean * s * (1 - s) ** 2 + start * s * s * (3 - 2 * s)
            y, mid, room = np.concatenate([top, y]), np.vstack([way, mid]), np.concatenate([np.full(len(top), room[0]), room])
        for _ in range(12):
            mid[1:-1] = (mid[:-2] + 2 * mid[1:-1] + mid[2:]) / 4
        # it opens a little beside the tip: away from the front of the mouth, or toward the tongue
        tip = y[-1]
        end = tip + 0.55 * self.k
        off = np.array([-np.sign(T.m[0] if abs(T.m[0]) > 0.7 else T.f[0]), 0.0])
        mid = mid + off * (ramp(y, end + 1.6, end - 0.3) * 0.55 * room[np.abs(y - end - 0.4).argmin()])[:, None]
        y, mid, room = np.append(y, tip - 1.0), np.vstack([mid, mid[-1]]), np.append(room, room[-1])
        away = np.maximum(y - end, 0) / self.k
        if own:
            a, b = (np.interp(away, AWAY, q) * self.k / 2 for q in CANAL[kind])
        else:                                                         # (one canal widens all the way up to the chamber)
            up = AWAY[:-1] + (max(-1.5 - end / self.k, 6),)
            a, b = (np.interp(away, up, [k * self.k / 2 for k in q[:-1]] + [z]) for q, z in zip(CANAL[kind], self.size))
        a, b = (np.where(y < 0, np.minimum(q, 0.34 * room + 0.05), q) if own else q for q in (a, b))
        return {'v': y[::-1], 'mid': mid[::-1], 'a': a[::-1], 'b': b[::-1], 'end': end, 'cut': cut}

    def openings(self, outline, step):
        """Where the canals that lie in the plane of the cut open on the tooth's outline there: the two rims of each opening, in
        the view's metres. step: the grid's of the surface (mm)."""
        out = []
        for c in self.canals:
            if c['cut']:
                on = np.abs(c['v'] - c['end']) < 1.5
                a, b = (np.maximum(c[k][on], 0.85 * step[0]) for k in 'ab')
                half = 1 / np.hypot(self.across[0, 0] / a, self.across[1, 0] / b)
                way = Polygon(np.vstack([np.column_stack([c['mid'][on, 0] + d * half, c['v'][on]])[::d] for d in (1, -1)]) * MM)
                rim = shapely.get_coordinates(max(shapely.get_parts(shapely.line_merge(outline.intersection(way))), key=lambda q: q.length))
                out.append((rim[0], rim[-1]))
        return out

    def field(self, X, least=0.0):
        """Below 0 inside the pulp. least: no canal is drawn narrower than twice this."""
        u, v, w = X.T
        F = None
        for c in self.canals:
            at = lambda q: np.interp(v, c['v'], q)
            p = np.column_stack([u - at(c['mid'][:, 0]), w - at(c['mid'][:, 1])]) @ self.across.T
            a, b = (np.maximum(at(c[k]), least) for k in 'ab')
            if not self.T.cusps:                                      # a front tooth: the chamber is the end of the canal, flat like the crown
                high = np.clip(v / (self.T.top / MM - PULP[self.T.n][1] * self.k), 0, 1)
                a, b = a * (1 - high ** 1.8) ** 0.75 + 0.14 * high, b * (1 + (0.9 if self.T.n[1] in '12' else 0.1) * high)
                f = smax(oval(*p.T, a, b), (v - self.roof(p, b)) * 0.8, 0.2)
            else:
                fade = np.sqrt(1.001 - ramp(v, self.floor - 0.1 * self.k, self.floor + 1.1 * self.k))                 # (it runs out inside the chamber)
                f = np.maximum(oval(*p.T, a * fade, b * fade), v - self.floor - 1.1 * self.k)
            F = f if F is None else smin(F, f, 0.25 * self.k)
        near = F < 0.8 * self.k
        if self.T.cusps:
            near |= (np.abs((X[:, [0, 2]] - self.middle) @ self.across.T) < self.size + 1.0).all(1) & (v > self.floor - 1)
        out = np.full(len(X), 9.0)
        out[near] = self.outside(X[near])
        return np.maximum(smin(F, self.chamber(X, out), 0.5 * self.k) if self.T.cusps else F, out)

    def roof(self, p, b):
        """The height of the pulp's end in a front tooth over places p: a horn at each of the two corners of the edge, in the
        middle of a canine's a single one."""
        tip, s = self.T.top / MM - PULP[self.T.n][1] * self.k, np.abs(p[:, 1] / b)
        return tip - 0.55 * self.k * (1 - np.minimum(s / 0.7, 1) ** 2) if self.T.n[1] in '12' else tip - 0.9 * self.k * s ** 1.5

    def chamber(self, X, out):
        """The chamber of a tooth with cusps: its roof rises to the walls and into the horns, its floor is a little arched."""
        p, k = (X[:, [0, 2]] - self.middle) @ self.across.T, self.k
        r = ((p / self.size) ** 2).sum(1)
        roof = np.mean([v for _, v in self.tips]) - DENT * k
        roof = roof + 0.35 * k * np.minimum(r, 1.3)
        base = roof
        for c, v in self.tips:
            q = self.across @ (c - self.middle)
            q = q / np.hypot(*(q / self.size)) * (0.74 if self.molar else 0.62)
            roof = np.maximum(roof, base + (v - base) * np.exp(-((p - q) ** 2).sum(1) / (2 * (0.5 * k) ** 2)))
        side = self.wall + 0.3 * np.maximum(X[:, 1], 0) + out if self.molar else oval(*p.T, *self.size)
        floor = self.floor + 0.3 * k * (1 - np.minimum(r, 1.5)) - X[:, 1]
        return smax(smax(side, (X[:, 1] - roof) * 0.75, 0.3 * k), floor, 0.35 * k)

    def surface(self, step, whole=False):
        """Its surface as far as the plane of the cut (and a little farther), or all of it, in the view's metres; step: the grid's (mm)."""
        lo, hi = [np.min([np.min(np.column_stack([c['mid'][:, 0] - 1.2, c['v'], c['mid'][:, 1] - 1.2]), 0) for c in self.canals], 0),
                  np.max([np.max(np.column_stack([c['mid'][:, 0] + 1.2, c['v'], c['mid'][:, 1] + 1.2]), 0) for c in self.canals], 0)]
        c = np.concatenate([self.middle - self.size.max() - 0.6, self.middle + self.size.max() + 0.6])
        lo, hi = np.minimum(lo, [c[0], lo[1], c[1]]), np.maximum(hi, [c[2], max([v for _, v in self.tips], default=self.T.top / MM - PULP[self.T.n][1] * self.k) + 0.8, 0])
        step = np.array(step, float)
        for c in self.canals:        # so fine along the tooth that a leaning canal's sections in two layers of the grid, one above the
            v = np.arange(c['v'][0], c['v'][-1], 0.1)                 # other, still overlap by a step across: else its thin end breaks into beads
            way = np.column_stack([np.interp(v, c['v'], c['mid'][:, i]) for i in (0, 1)])
            leans = np.hypot(*((way[6:] - way[:-6]) / 0.6).T)
            least = 2 * np.maximum(np.minimum(np.interp(v[3:-3], c['v'], c['a']), np.interp(v[3:-3], c['v'], c['b'])), 0.85 * step[0]) - step[0]
            step[1] = min(step[1], (least / np.maximum(leans, 1e-9)).min())
        hi[2] = hi[2] if whole else 2 * step[2]
        n = np.ceil((hi - lo) / step).astype(int) + 1
        lo[2] = hi[2] - (n[2] - 1) * step[2]                          # (one layer of the grid lies in the plane of the cut)
        X = np.stack(np.meshgrid(*(lo[i] + np.arange(n[i]) * step[i] for i in range(3)), indexing='ij'), -1).reshape(-1, 3)
        F = self.field(X, 0.85 * step[0])
        P, I = iso(F.reshape(n), lo, np.asarray(step))
        return P * MM, I


class Skin:
    """Points spread over a surface with the directions out of it, to find how far places lie from it (all in millimetres of a
    tooth's frame)."""

    def __init__(self, S, N):
        self.S, self.N, self.tree = S, N, cKDTree(S)

    @classmethod
    def of(cls, P, I, step):
        S, t = dots(P, I, step)
        return cls(S, vertex_normals(P, I)[I[t]].mean(1))

    def __call__(self, X, far=6.0, look=False):
        """Below 0 inside the surface; nothing lies farther off than far. look: also how much the surface faces up at the nearest
        point."""
        d, j = self.tree.query(X, distance_upper_bound=far)
        on = d < far
        out, up = np.full(len(X), far), np.zeros(len(X))
        out[on] = d[on] * np.where(((X[on] - self.S[j[on]]) * self.N[j[on]]).sum(1) < 0, -1, 1)
        up[on] = self.N[j[on], 1]
        return (out, up) if look else out

    def faced(self, other, far):
        """Which of its points lie nearer than far to another surface and look toward it."""
        d, j = other.tree.query(self.S, distance_upper_bound=far)
        on = d < far
        on[on] = (self.N[on] * other.N[j[on]]).sum(1) < -0.2
        return on


class Neck:
    """The height of a tooth's neck line all round it (v), and how far the bone round it has to come down (over) to end as far
    below that line as in life: in the model it reaches higher in places. walls: points on the model's socket."""

    def __init__(self, P, I, on, walls):
        e = sides(I)[0]
        e = e[(on[e[:, 0]] < 0) != (on[e[:, 1]] < 0)]
        k = (on[e[:, 0]] / (on[e[:, 0]] - on[e[:, 1]]))[:, None]
        q = P[e[:, 0]] * (1 - k) + P[e[:, 1]] * k
        self.c = (q.max(0) + q.min(0))[[0, 2]] / 2
        self.a = np.linspace(-math.pi, math.pi, 49)
        turn = lambda X: np.arctan2(X[:, 2] - self.c[1], X[:, 0] - self.c[0])
        off = lambda X: (turn(X)[None] - self.a[:, None] + math.pi) % (2 * math.pi) - math.pi
        w = np.exp(-(off(q) / 0.22) ** 2)
        self.v = (w * q[:, 1]).sum(1) / w.sum(1)
        near = np.abs(off(walls)) < 0.2
        rim = np.array([np.quantile(walls[k][:, 1], 0.985) if k.any() else np.nan for k in near])
        rim = np.interp(self.a, self.a[~np.isnan(rim)], rim[~np.isnan(rim)])
        w = np.exp(-(((self.a[None] - self.a[:, None] + math.pi) % (2 * math.pi) - math.pi) / 0.3) ** 2)
        self.over = np.maximum((w * rim).sum(1) / w.sum(1) - (self.v - CREST), 0)

    def __call__(self, X, what='v'):
        return np.interp(np.arctan2(X[:, 2] - self.c[1], X[:, 0] - self.c[0]), self.a, getattr(self, what))


class Bed:
    """What a tooth stands in, in the tooth's frame (millimetres): the jaw round it, with the sockets of its neighbours filled, and
    the gum on it. A tooth that is cut along the row stands in a block that ends in the middle between its roots and its
    neighbours', the others in a slab as deep as the half root."""

    def __init__(self, T):
        n, self.T = T.n, T
        beside = {-1: 'tooth_%s1' % {'1': '2', '4': '3'}[n[0]] if n[1] == '1' else 'tooth_%s%d' % (n[0], int(n[1]) - 1), 1: 'tooth_%s%d' % (n[0], int(n[1]) + 1)}
        bones = ['mandible'] if not T.upper else ['maxilla_r'] + ['palatine_bone_r'] * (n in ('16', '17'))      # (the bone of the palate goes on there)
        self.jaws, own = [(T.frame(P) * 1000, I) for P, I in (welded(*read_part(SKULL, k)) for k in bones)], T.P / MM
        root = own[T.on < 0]
        self.root, self.tip = root, root[:, 1].min()
        self.lo, self.hi = own.min(0) - [8, 7, 8], own.max(0) + [8, 0, 8]                                      # (the room the block lies in, and more)
        self.canal = self.hollow() if n[0] == '4' and n[1] in '567' else None        # (the model's canal opens at the chin's foramen between the two premolars: in front of it only a thin canal goes on, which is not drawn)
        near = lambda P, I: I[((P[I].min(1) < self.hi + 3) & (P[I].max(1) > self.lo - 3)).all(1)]
        jaw = [Skin.of(P, near(P, I), 0.35) for P, I in self.jaws]
        if len(jaw) > 1:                                              # (not where the two bones meet)
            jaw = [Skin(a.S[k], a.N[k]) for a, b in (jaw, jaw[::-1]) for k in [~a.faced(b, 1.2)]]
        jaw = Skin(np.vstack([q.S for q in jaw]), np.vstack([q.N for q in jaw]))
        self.teeth, self.ends, keep = [], [], np.ones(len(jaw.S), bool)
        for side, name in {0: None, **beside}.items():
            if n[1] == '7' and side == 1:                             # (the wisdom teeth are not in the model)
                seen = T.m * [-1, -1, 0] / np.linalg.norm(T.m[:2])
                self.ends.append((seen * ((root @ seen).max() + 2.0), seen))
                continue
            if name:
                P, I = read_part(SKULL, name)
                crown, below = (painted('tooth.%s@%s' % (k, name), I, len(P)) for k in ('crown', 'root'))
                P, on = T.frame(P) * 1000, np.where(np.isnan(crown), below, -crown)
                self.ends.append(self.septum(P, I))
            else:
                P, I, on = own, T.I, T.on
            skin = Skin.of(P, I, 0.3)
            wall = jaw.faced(skin, 1.4)
            keep &= ~wall
            self.teeth.append((P, I, skin, Neck(P, I, on, jaw.S[wall])))
        if self.canal is not None:
            keep &= cKDTree(self.canal[:, :3]).query(jaw.S)[0] > self.canal[:, 3].max() + 0.5
        self.bone = Skin(jaw.S[keep], jaw.N[keep])                    # (without the walls of the sockets and of the canal)
        self.back, beyond = self.lo[2], BLOCK.get(n) or BLOCK[n[0]]
        if T.seen == 'mesial':
            self.back = root[root[:, 1] < -1][:, 2].min() - 0.9
            self.ends = [(np.array([0, 0, self.back]), np.array([0, 0, -1.0]))]
            for k, far in zip((np.sign(T.f[0]), -np.sign(T.f[0])), beyond[1:]):
                if far:
                    self.ends.append((np.array([k * ((root[:, 0] * k).max() + far), 0, 0]), np.array([k, 0, 0])))
        low = self.tip - beyond[0]
        if self.canal is not None:
            low = min(low, self.canal[np.abs(self.canal[:, 2 if T.seen == 'mesial' else 0]) < 6][:, 1].min() - HOLLOW - 0.75)
        self.ends.append((np.array([0, low, 0]), np.array([0, -1.0, 0])))

    def hollow(self):
        """The middle line of the jaw's canal under a back tooth, from the hollow in the model: x, y, z and its half width there."""
        T, ax = self.T, 0 if self.T.seen == 'facial' else 2
        out = {}
        for start, step in ((0, 0.5), (0, -0.5)):
            last = None
            for s in np.arange(start, 9.1 * np.sign(step), step):
                g = section(*self.jaws[0], ax, s)
                holes = [Polygon(q) for p in polys_of(g) for q in p.interiors] if g is not None else []
                at = lambda q: np.insert(np.array(q.centroid.coords[0]), ax, s)
                holes = [q for q in holes if 0.15 < q.area < 3.4 and at(q)[1] < self.tip + 1.5 and abs(at(q)[2 - ax]) < 6]
                if last is not None:
                    holes = [q for q in holes if np.linalg.norm(at(q) - last) < 1.6]
                if holes:
                    q = min(holes, key=lambda q: np.linalg.norm(at(q) - (last if last is not None else [0, self.tip - 2.5, 0])))
                    last = at(q)
                    out[s] = [*last, math.sqrt(q.area / math.pi)]
        L = np.array([out[s] for s in sorted(out)])
        for q in L:                                                   # (it keeps clear of the roots: in the model it touches one)
            near = self.root[(np.abs(self.root[:, [0, 2]] - q[[0, 2]]) < 1.6).all(1)]
            q[1] = min(q[1], near[:, 1].min(initial=99) - HOLLOW - UNDER)
        for _ in range(8):
            L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
        return L

    def from_canal(self, X):
        """How far places lie from the middle line of the jaw's canal. Where the cut runs along it, it is open toward the viewer, also
        where it lies deeper than the cut."""
        q = np.linspace(0, 1, 200)
        c = np.array([np.interp(q, np.linspace(0, 1, len(self.canal)), k) for k in self.canal.T[:3]]).T
        far = np.minimum(cKDTree(c).query(X, distance_upper_bound=4)[0], 9)
        if self.T.seen == 'facial':
            d, j = cKDTree(c[:, :2]).query(X[:, :2])
            far = np.where((d < 4) & (X[:, 2] > c[j, 2]), d, far)
        return far

    def septum(self, P, I):
        """The plane in the middle between this tooth's roots and a neighbour's (P, I): a point and the direction toward it."""
        own, mid, way = self.T.P / MM, [], []
        for v in np.arange(-2.0, self.tip + 2, -1.0):
            g, h = section(own, self.T.I, 1, v), section(P, I, 1, v)
            if h is None or h.is_empty:
                break
            a, b = np.array(shapely.shortest_line(g, h).coords)
            mid.append([(a[0] + b[0]) / 2, v, (a[1] + b[1]) / 2])
            way.append((b - a) / (np.linalg.norm(b - a) + 1e-9))
        o, d = np.mean(mid, 0) * [1, 1, 0], np.array([np.sign(np.mean(way, 0)[0]), 0, 0])                                              # (square to the plane of the cut)
        return o + d * max(0, (self.root[self.root[:, 1] < -2] @ d).max() + 0.9 - o @ d), d

    def grid(self, step, window=None):
        """The places at which the fields are worked out; window: only in the plane of the cut, between two corners there."""
        lo, hi = self.lo.copy(), self.hi.copy()
        lo[2] = max(lo[2], self.back - 2 * step)
        hi[1], hi[2] = 6.5, 2 * step
        if window is not None:
            lo, hi = np.append(window[0], -step), np.append(window[1], step)
        n = np.ceil((hi - lo) / step).astype(int) + 1
        lo[2] = hi[2] - (n[2] - 1) * step                             # (one layer of it lies in the plane of the cut)
        at = [lo[i] + np.arange(n[i]) * step for i in range(3)]
        return lo, n, at, np.stack(np.meshgrid(*at, indexing='ij'), -1).reshape(-1, 3)

    def filled(self, n, at, X):
        """The model's jaw as a field, its sockets and its canal filled, and its edge brought down to where it is in life; and how
        much the bone faces up at the nearest place."""
        inside, (u, w), c = np.zeros(n, bool), np.meshgrid(at[0], at[2], indexing='ij'), self.canal
        for j, v in enumerate(at[1]):
            g = unary_union([q for q in (section(*b, 1, v) for b in self.jaws) if q is not None])
            if g.is_empty:
                continue
            if len(self.jaws) > 1:
                g = g.buffer(0.5).buffer(-0.5)
            for P, I, _, _ in self.teeth:
                q = section(P, I, 1, v)
                if q is not None and not q.is_empty and v < 1:
                    g = g.union(g.union(q).buffer(0.55).buffer(-0.55).intersection(q.buffer(1.3)))
            if c is not None and (k := np.abs(c[:, 1] - v) < c[:, 3] + 0.4).any():
                g = g.union(unary_union(shapely.buffer(shapely.points(c[k][:, [0, 2]]), c[k][:, 3] + 0.4)))
            shapely.prepare(g)
            inside[:, j] = shapely.contains_xy(g, u, w)
        d, up = self.bone(X, 5.0, look=True)
        jaw = gaussian_filter(np.where(inside, -1, 1) * np.abs(d).reshape(n), 0.45 / (at[1][1] - at[1][0]), mode='nearest')            # (the facets of the model are evened)
        q = np.stack([u.ravel(), np.full(u.size, -1.0), w.ravel()], 1)
        near = np.array([1 / (np.maximum(s(q, 9.0), 0) + 0.3) ** 2 for _, _, s, _ in self.teeth])
        over = (np.array([k(q, 'over') for _, _, _, k in self.teeth]) * near).sum(0) / near.sum(0)
        j = np.clip((over.reshape(u.shape)[:, None] * ramp(at[1], -10, -CREST)[None, :, None] / (at[1][1] - at[1][0])) + np.arange(n[1])[None, :, None], 0, n[1] - 1.001)
        i, f = j.astype(int), j % 1
        return (np.take_along_axis(jaw, i, 1) * (1 - f) + np.take_along_axis(jaw, i + 1, 1) * f).ravel(), up

    def fields(self, step, window=None):
        """The jaw, the gum, and the jaw without the tooth's socket on a grid (see grid), below 0 inside them: (the grid's first
        corner, the three)."""
        T, (lo, n, at, X) = self.T, self.grid(step, window)
        jaw, up = self.filled(n, at, X)
        far = np.array([s(X, 6.0) for _, _, s, _ in self.teeth])
        neck = np.array([k(X) for _, _, _, k in self.teeth])
        near = 1 / (np.maximum(far, 0) + 0.3) ** 2
        crest = ((neck - CREST) * near).sum(0) / near.sum(0)
        wide = self.wide(X[:, 1])
        jaw = smin(jaw, far[0] - wide - PLATE, 0.8)                   # (some bone stands round the whole root)
        gap = far[0] + far[1:].min(0) if len(far) > 1 else np.full(len(X), 9.0)
        q, m = X[:, [0, 2]] - self.teeth[0][3].c, T.m[[0, 2]] / np.linalg.norm(T.m[[0, 2]])
        gap += 9 * ramp(np.abs(q @ m) / np.maximum(np.linalg.norm(q, axis=1), 1e-9), 0.7, 0.4)                                            # (between two teeth: beside this one, not in front of it)
        jaw = smax(jaw, X[:, 1] - crest - 0.25, 0.5)
        jaw = smax(jaw, far[0] - wide - BEVEL[0] - BEVEL[1] * (crest - X[:, 1]) - 9 * ramp(gap, 3.2, 2.2), 0.4)
        # the gum: over the bone where that faces the mouth, and as a collar round the necks of the teeth
        end = neck[0] - ATTACHED
        thick = GUM[2] * ramp(gaussian_filter(up.reshape(n), 0.6 / step, mode='nearest').ravel(), -0.4, 0.1)
        if T.upper:                                                   # (on the side of the palate it goes on as far as the block)
            palate = T.f[0] * X[:, 0] + T.f[2] * X[:, 2] < 0
            end = np.where(palate, -99, end)
        gum = jaw + 0.12 - (thick + 0.12) * (0.4 + 0.6 * np.sqrt(np.clip((X[:, 1] - end) / 2.5, 0, 1)))                                       # (cut off blunt where the lining of the mouth would go on)
        for d, k in zip(far, neck):
            high = k + GUM[0] + GUM[3] * ramp(gap, 3.2, 0.9) - X[:, 1]
            gum = smin(gum, np.maximum(d - GUM[1] * np.sqrt(np.clip((high + 0.25) / 2.2, 0, 1)), -high), 1.2)                         # (its free edge is blunt)
        gum = gaussian_filter(gum.reshape(n), 0.3 / step, mode='nearest').ravel()
        gum = np.max([gum, end - X[:, 1], -0.25 - jaw, 1.4 - 4 * thick, -0.25 - far[0]], 0)                             # (where a neighbour stands the block is full)
        whole = jaw
        jaw = smax(jaw, wide - far[0], 0.12)
        if self.canal is not None:
            jaw = np.maximum(jaw, HOLLOW - self.from_canal(X))
        out = []
        for F in (jaw, gum, whole):
            F = F.reshape(n)
            for i in range(3):                                        # (closed at the grid's border)
                for k in (0, -1):
                    F[(slice(None),) * i + (k,)] = np.maximum(F[(slice(None),) * i + (k,)], 1e-3)
            out.append(F)
        return lo, *out

    def wide(self, v):
        """How thick the periodontal ligament is at these heights."""
        return np.interp((-CREST - v) / (-CREST - self.tip), *LIGAMENT)


# ------------------------------------------------------------------ the pieces
HERE = Frame(np.eye(3))                                               # (all shapes are given in the frame of the cut already)
DEEP = 0.2 * MM                                                       # how far the layers of a cut face reach into the piece


def lean(P, I, astray):
    """The same closed surface with fewer triangles, nowhere farther than astray from where it was. Returns its points, its
    triangles and the directions out of the fine surface at the points."""
    N = vertex_normals(P, I)
    head = np.array([len(P), len(I)], np.uint32).tobytes() + np.array([astray], np.float32).tobytes()
    out = subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'simplify.mjs')], check=True, stdout=subprocess.PIPE,
                         input=head + P.astype(np.float32).tobytes() + I.astype(np.uint32).tobytes()).stdout
    on, I = np.unique(np.frombuffer(out, np.uint32).reshape(-1, 3), return_inverse=True)
    return P[on], I.reshape(-1, 3), N[on]


def behind(P, I, N=None):
    """A closed surface cut by the plane of the picture: its part behind it, and the shape of the cut."""
    pos, nrm, tri, _ = clip_back(P, vertex_normals(P, I) if N is None else N, I)
    g = section(P, I, 2, 0.0)
    return Mesh(pos, nrm, tri), Polygon() if g is None else _area(g)


def between(P, Q, I):
    """The closed surface of a layer between two surfaces with the same corners (P the outer one)."""
    n = len(P)
    d = np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])
    d = d[~np.isin(d @ [n, 1], d @ [1, n])]                           # (its rim: the sides that no neighbour has the other way round)
    d = d[np.abs(P[d] - Q[d]).max((1, 2)) > 1e-9]
    wall = np.vstack([np.column_stack([d[:, 0], d[:, 0] + n, d[:, 1] + n]), np.column_stack([d[:, 0], d[:, 1] + n, d[:, 1]])])
    return np.vstack([P, Q]), np.vstack([I, I[:, ::-1] + n, wall])


def tucked(m, shape):
    """A piece behind a cut face: where its surface ends there inside of a neighbour (not on the border of its own shape), it
    stays a hair behind the face, so that no line of it shows."""
    rim = np.flatnonzero(np.abs(m.pos[:, 2]) < 1e-9)
    far = shapely.distance(shapely.points(m.pos[rim, :2]), shape.boundary) > 0.06 * MM
    pos = m.pos.copy()
    pos[rim[far], 2] = -0.03 * MM
    return Mesh(pos, m.nrm, m.tri)


def flat(g, z=0.0):
    return prism(g, z, z, bottom=False, walls=False)


class Seat:
    """The bone, the gum and the periodontal ligament of a tooth as closed surfaces. tissues: the tooth's; step: how fine (mm)."""

    def __init__(self, tissues, step):
        T = tissues.T
        self.T, self.tissues, self.bed = T, tissues, Bed(T)
        lo, jaw, gum, _ = self.bed.fields(step)
        grid = np.full(3, step)
        self.bone, self.gum = [self.main(*iso(F, lo, grid)) for F in (jaw, gum)]
        # the ligament lies on the root where there is bone beyond it; where the roots part it fills the space up to the bone
        P, I, N = tissues.P, tissues.I, tissues.N
        wide = self.bed.wide(P[:, 1] / MM)

        def jaw_at(far):
            X = ((P / MM + N * far[:, None]) - lo) / step
            i = np.clip(X.astype(int), 0, np.array(jaw.shape) - 2)
            f = X - i
            out = sum(jaw[tuple((i + c).T)] * np.prod(np.where(c, f, 1 - f), 1) for c in np.ndindex(2, 2, 2))
            out = np.where((X >= 0).all(1), out, 1.0)
            return np.where(X[:, 2] >= jaw.shape[2] - 1, np.where(P[:, 1] < -CREST * MM, -1.0, 1.0), out)                            # (in front of the cut)
        near = jaw_at(wide + 0.12)
        for more in np.arange(0.1, 1.5, 0.1):
            open_ = (near > 0) & (P[:, 1] < -(CREST + 1.5) * MM)
            on = open_ & (jaw_at(wide + more + 0.12) < 0)
            wide, near = np.where(on, wide + more, wide), np.where(on, -0.5, near)
        wide = eased(I, wide, 3, near > 0) * MM
        near = np.where(np.abs(near) < 0.03, 0, near)
        near = np.where(tissues.on >= 0, np.maximum(near, 0.5), near)
        e, s = sides(I)
        cut = near[e[:, 0]] * near[e[:, 1]] < 0
        k = (near[e[cut, 0]] / (near[e[cut, 0]] - near[e[cut, 1]]))[:, None]
        mix = lambda q: np.concatenate([q, q[e[cut, 0]] * (1 - k.reshape(-1, *[1] * (q.ndim - 1))) + q[e[cut, 1]] * k.reshape(-1, *[1] * (q.ndim - 1))])
        T_ = cut_sides(I, s, cut, len(P))[0]
        P, N, wide, near = mix(P), mix(N), mix(wide), np.append(near, np.zeros(int(cut.sum())))
        T_ = T_[near[T_].min(1) < 0]
        self.ligament = between(P + N * wide[:, None], P + N * 0.004 * MM, T_)

    @staticmethod
    def main(P, I):
        """Only the largest piece of a surface, in the view's metres."""
        own = pieces(I, len(P))
        ids, many = np.unique(own, return_counts=True)
        return P * MM, I[own == ids[many.argmax()]]

    def compact(self, X, N, end=None):
        """How thick the compact bone is at places X of the bone's surface (mm) with the directions N out of it. end: at which of
        the block's ends the places lie."""
        T, bed = self.T, self.bed
        cheek = N @ T.f
        deep, front, back = PLATES['1' if T.upper else '4']
        t = np.where(cheek > 0, np.interp(-X[:, 1], deep, front), np.interp(-X[:, 1], deep, back))
        t = np.where(np.abs(cheek) < 0.35, RIDGE, t)                   # (between two teeth)
        t[bed.teeth[0][2](X, 2.0) < bed.wide(X[:, 1]) + 0.25] = SOCKET
        if bed.canal is not None:
            t[bed.from_canal(X) < HOLLOW + 0.25] = SOCKET
        for i, (o, d) in enumerate(bed.ends):                         # (none where the block is cut off)
            if i != end:
                t[np.abs((X - o) @ d) < 0.06] = 0
        t[(np.abs(X[:, 2]) < 0.06) & (np.abs(N[:, 2]) > 0.5)] = 0
        return t


def spongy_in(g, deep, wall, lv, rng, wide=1.0):
    """The cut face of the jaw: the rooms inside its compact bone and the marrow between the struts there. deep: what is still
    bone below the cut face; wall: see lined_in; wide: how much longer than tall the spaces are."""
    sp, st = lv['sp'] * MM, lv['st'] * MM
    rooms = [q for b in polys_of(g) if b.area > 0.3 * MM ** 2 for q in polys_of(lined_in(b, wall).intersection(deep)) if q.area > 1.5 * sp * sp]
    if not rooms:
        return Polygon(), Polygon()
    return unary_union(rooms), unary_union([_area(trabecular_holes(q, sp * math.sqrt(wide), st, 1 / wide, rng)) for q in rooms])


def ring(g, r, nsides, z=0.0):
    """A thin line round a flat shape: it marks a space."""
    p = shapely.get_coordinates(shapely.segmentize(largest(smooth_outline(largest(g), 2 * r)).exterior, 6 * r))
    return tube(np.column_stack([p, np.full(len(p), z)]), r, nsides, caps=False)


def curve(p, d, q, e, n):
    """n points on the way from p, where it sets out in the direction d, to q, where it arrives in the direction e."""
    s, far = np.linspace(0, 1, n)[:, None], np.linalg.norm(np.subtract(q, p))
    return (1 + 2 * s) * (1 - s) ** 2 * p + s * (1 - s) ** 2 * far * np.asarray(d) + s * s * (3 - 2 * s) * q + s * s * (s - 1) * far * np.asarray(e)


class Supply:
    """The nerve, the artery and the vein of a tooth: lines (mm) with their half widths. shape: the pulp's in the cut (mm); sinus:
    where the sinus over an upper molar ends toward the cheek."""

    def __init__(self, T, bed, pulp, shape, sinus=None):
        self.T, self.bed, self.sinus, self.lines = T, bed, sinus, {k: [] for k in TWIGS}
        self.side = 'b' if T.seen == 'facial' else 'a'          # (which of a canal's half widths lies in the plane)
        for c in pulp.canals:
            if np.abs(c['mid'][:, 1]).max() < 1e-6:
                self.enter(c, pulp, shape)
        if bed.canal is not None:
            self.through_the_jaw()

    def through_the_jaw(self):
        """Along the jaw's canal, from one end of the block to the other and a little beyond."""
        c = self.bed.canal[:, :3]
        along = np.gradient(c, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        tongue = -self.T.f - along * (along @ -self.T.f)[:, None]
        tongue /= np.linalg.norm(tongue, axis=1, keepdims=True)
        up = np.cross(along, tongue)
        up *= np.sign(up[:, 1:2])
        on = np.ones(len(c), bool)
        for o, d in self.bed.ends[:-1]:
            on &= (c - o) @ d < 1.6
        if self.T.seen == 'mesial':                                   # (the canal is cut across: they end a little in front of the cut)
            on &= c[:, 2] < 0.3
        for k, (r, high, beside) in BUNDLE.items():
            self.lines[k].append(((c + up * high + tongue * beside)[on], np.full(int(on.sum()), r)))

    def enter(self, c, pulp, shape):
        """Into a root: from the jaw to the opening at its tip, up its canal and into the chamber."""
        v0 = c['end']
        single = len(pulp.canals) == 1
        high = pulp.floor + 0.25 * pulp.k
        if single:                                                    # (as far as the pulp is whole across, then they part)
            x0, _, x1, y1 = shape.intersection(shapely.box(-99, 0, 99, 99)).bounds
            high = min(max(shapely.get_coordinates(shape.intersection(LineString([(x, 0), (x, 99)])))[:, 1], default=y1) for x in np.linspace(x0, x1, 9)[2:-2]) - 1.3 * pulp.k
        v = np.linspace(v0 - 0.15, high, 40)
        mid, half = np.interp(v, c['v'], c['mid'][:, 0]), np.interp(v, c['v'], c[self.side])
        for k, beside in TWIGS.items():
            r = np.clip(0.24 * half, 0.035, 0.085)
            x = mid + beside * (half - 0.6 * r)
            line = np.column_stack([x, v, np.zeros(len(v))])
            self.lines[k].append((np.vstack([self.root(k, line[0], beside), line]), np.concatenate([np.full(14, r[0]), r])))
            self.spread(k, line[-1], line[-1] - line[-4], r[-1], shape, beside)

    def root(self, k, p, beside):
        """The way to the opening of a root (p) from the jaw's canal, or from the depth of the bone."""
        T, bed = self.T, self.bed
        back = -np.sign(T.m[0]) if T.seen == 'facial' else np.sign(T.f[0]) * 0.4                         # (they come from behind)
        if bed.canal is not None:
            r, high, away = BUNDLE[k]
            c = bed.canal[:, :3]
            i = np.abs(c[:, 0] - (p[0] + back * 1.6)).argmin() if T.seen == 'facial' else np.abs(c[:, 2]).argmin()
            start = np.array([c[i][0], c[i][1] + high + 0.5 * r, c[i][2] if T.seen == 'facial' else 0])
        elif self.sinus is not None:
            start = np.array([(self.sinus + bed.ends[1][0][0]) / 2 + beside * 0.3, bed.ends[-1][0][1], 0])
            return curve(start, [0, 0.8, 0], p, [0, 0.8, 0], 15)[:-1]
        elif T.n in ('11', '12', '41', '42', '43', '44'):                   # (from the side, out of the bone behind the cut, and a little way on its face)
            q = curve([p[0] - np.sign(T.f[0]) * 1.9, p[1] - 1.0 - beside * 0.5, 0], [np.sign(T.f[0]) * 0.8, 0.2, 0], p, [0, 1.0, 0], 15)[:-1]
            return q - np.outer(1.6 * (1 - ramp(np.arange(14), -1, 7)), [0, 0, 1])
        else:
            start = np.array([p[0] + back * 1.5, bed.ends[-1][0][1], 0])
        return curve(start, [-back * 0.6, 0.8, 0], p, [0, 1.0, 0], 15)[:-1]

    def spread(self, k, p, d, r, shape, beside):
        """The twigs of a strand in the chamber, to its horns and walls."""
        d = d[:2] / np.linalg.norm(d[:2])
        room = shape.buffer(-1.6 * r)
        top = shapely.get_coordinates(shapely.segmentize(shape.exterior, 0.1))
        top = top[top[:, 1] > p[1] + 0.3 * (top[:, 1].max() - p[1])]
        for far, s in ((0.98, 0.0), (0.8, 0.35), (0.62, -0.35)):
            to = top[np.abs((top[:, 0] - top[:, 0].min()) / np.ptp(top[:, 0]) - np.clip(0.5 + 0.5 * (p[0] - shape.centroid.x) / np.ptp(top[:, 0]) + s + 0.12 * beside, 0.04, 0.96)).argsort()[:6]]
            to = to[to[:, 1].argmax()]
            q = curve(p[:2], 1.2 * d, p[:2] + (to - p[:2]) * far, (to - p[:2]) / np.linalg.norm(to - p[:2]), 16)
            on = shapely.contains_xy(room, *q.T)
            n = len(q) if on[1:].all() else max(int(np.argmin(on[1:])) + 1, 2)
            self.lines[k].append((np.column_stack([q[:n], np.zeros(n)]), np.linspace(r, 0.45 * r, 16)[:n]))


HAIR = 0.00005                                                        # what is drawn behind a cut face to close it


def main_piece(n, lv, rng):
    """The tooth in its socket, cut open."""
    T, out = Tooth(n), Parts()
    L = Tissues(T, lv['h'] * MM)
    seat, pulp = Seat(L, lv['step']), Pulp(T)
    fine = lv['astray'] * MM
    ends = [plane(o * MM, d) for o, d in seat.bed.ends]
    closed = {'bc_enamel': between(L.P, L.D, L.I[L.crown]), 'bc_dentine': (L.D, L.I), 'bc_cementum': between(L.P, L.D, L.I[~L.crown]),
              'bc_dental_pulp': pulp.surface(lv['pulp']), 'lig.periodontal': seat.ligament, 'bone': seat.bone, 'bc_gingiva': seat.gum}
    closed = {k: lean(*q, fine) for k, q in closed.items()}
    solid, cut = {}, {}
    for k, q in closed.items():
        solid[k], cut[k] = behind(*q)
        if k in ('bone', 'bc_gingiva'):
            solid[k], cut[k] = ended(solid[k], HERE, ends), _area(within(cut[k], HERE, ends))
    cut['bone'] = _area(cut['bone'].buffer(-0.12 * MM).buffer(0.12 * MM))                                   # (no thin spurs)
    tooth = unary_union([cut[k] for k in ('bc_enamel', 'bc_dentine', 'bc_cementum', 'bc_dental_pulp')])
    full = unary_union([tooth, cut['lig.periodontal'], cut['bone']])
    gaps = [q for q in polys_of(full.buffer(0.6 * MM).buffer(-0.6 * MM).difference(full)) if q.centroid.y < -(CREST + 1.5) * MM and q.distance(tooth) < 1e-9]
    cut['lig.periodontal'] = _area(unary_union([cut['lig.periodontal'], *(q.buffer(0.02 * MM) for q in gaps)]).difference(tooth.union(cut['bone'])))   # (it fills the room between roots that stand so close that no bone fits in)
    # the cut face
    flat3 = lambda q: np.column_stack([q / MM, np.zeros(len(q))])
    wall = lambda o, q: seat.compact(flat3(q), np.column_stack([o, np.zeros(len(o))])) * MM
    deep = within(section(*closed['bone'][:2], 2, -DEEP), HERE, ends)
    rooms, spaces = spongy_in(cut['bone'], deep, wall, lv, rng, 1.0 if T.upper else 1.5)
    order = 'bc_dental_pulp', 'bc_enamel', 'bc_cementum', 'bc_dentine', 'lig.periodontal'
    drawn = fitted({**{k: cut[k] for k in order}, 'wall': cut['bone'].difference(rooms), 'spaces': spaces, 'struts': rooms.difference(spaces), 'bc_gingiva': cut['bc_gingiva']}, lv['tol'] * MM, slit=0.5 * MM)      # (the jaw's canal stays open)
    for k in (*order, 'bc_gingiva'):
        out.put(k, tucked(solid[k], drawn[k]), flat(drawn[k]))
    out.put('bc_compact_bone', tucked(solid['bone'], unary_union([drawn[k] for k in ('wall', 'struts', 'spaces')])))
    out.bone(drawn, rooms, [cut['bone']], DEEP, 1.2 * lv['tol'] * MM, marrow='bc_yellow_marrow')
    # the faces where the block ends
    full = {}
    for p, g in faces_at(*closed['bone'][:2], HERE, ends):
        there = lambda o, q: seat.compact(p.back(np.column_stack([q, np.zeros(len(q))])) / MM, np.column_stack([o, np.zeros(len(o))]) @ p.R, ends.index(p)) * MM
        inner = p(closed['bone'][0]) + [0, 0, DEEP]
        g = full[ends.index(p)] = _area(g)
        rooms, spaces = spongy_in(g, _area(section(inner, closed['bone'][1], 2, 0.0)), there, lv, rng)
        own = Parts()
        own.bone(fitted({'wall': g.difference(rooms), 'spaces': spaces, 'struts': rooms.difference(spaces)}, lv['tol'] * MM, slit=0.5 * MM), rooms, [g], DEEP, 1.2 * lv['tol'] * MM, marrow='bc_yellow_marrow')
        for k, m in own.items():
            out.put(k, ended(m.transformed(p.to(HERE)), HERE, []))
    for p, g in faces_at(*closed['bc_gingiva'][:2], HERE, ends):
        out.put('bc_gingiva', flat(_area(g.difference(full.get(ends.index(p), Polygon())))).transformed(p.to(HERE)))
    # the spaces, marked with a line round each; the openings at the tips of the roots
    shape = largest(drawn['bc_dental_pulp'])
    r = 0.05 * MM
    floor = (pulp.floor - 0.1 * pulp.k if len(pulp.canals) > 1 else -0.5 * pulp.k) * MM
    half = lambda a, b: Polygon([(-1, a), (1, a), (1, b), (-1, b)])
    out.put('bc_pulp_chamber', ring(shape.intersection(half(floor, 1)), r, lv['tsides']))
    for g in polys_of(shape.intersection(half(-1, floor - 2.4 * r))):
        if g.area > 0.3 * MM ** 2:
            out.put('bc_root_canal', ring(g, r, lv['tsides']))
    t = np.linspace(0, 2 * math.pi * 25 / 24, 26)                    # (once round and one step more, so that the ring closes)
    for p, q in pulp.openings(largest(unary_union([cut[k] for k in order[1:4]]).buffer(0.03 * MM).buffer(-0.03 * MM)).exterior, lv['pulp']):
        a = np.linalg.norm(q - p) / 2 + 0.1 * MM                     # (a ring round the opening, flat on the cut face like the other marks)
        out.put('bc_apical_foramen', tube(np.column_stack([(p + q) / 2 + a * np.column_stack([np.cos(t), np.sin(t)]), np.zeros(len(t))]), r, lv['tsides'], caps=False))
    # the jaw's canal; over the upper molars the sinus
    block = within(shapely.box(-1, -1, 1, 1), HERE, ends)
    free = polys_of(block.difference(unary_union([drawn[k] for k in ('wall', 'struts', 'spaces', *order, 'bc_gingiva')])).buffer(-0.6 * r))
    c, low = seat.bed.canal, block.bounds[1] + 0.1 * MM
    canal = None if c is None else shapely.points(c[np.abs(c[:, 2]).argsort()[:1] if T.seen == 'mesial' else slice(None)][:, :2] * MM)
    sinus = None
    for g in free:
        space = 'space.mandibular_canal' if canal is not None and shapely.intersects(g, canal).any() else 'space.maxillary_sinus' if n in ('16', '17') and g.bounds[1] < low and g.bounds[3] < seat.bed.tip * MM else None
        if space == 'space.maxillary_sinus':
            sinus = shapely.get_coordinates(g)[:, 0][(shapely.get_coordinates(g)[:, 0] * T.f[0]).argmax()] / MM
        if space:
            edge = g.exterior.difference(block.exterior.buffer(1.2 * r))
            for k in shapely.get_parts(shapely.line_merge(edge)):
                q = shapely.get_coordinates(shapely.segmentize(k, 6 * r))
                out.put(space, tube(np.column_stack([q, np.zeros(len(q))]), r, lv['tsides']))
    for k, lines in Supply(T, seat.bed, pulp, shapely.transform(shape, lambda q: q / MM), sinus).lines.items():
        out.put(SUPPLY[max(q for q in SUPPLY if q <= n)][('nerve', 'artery', 'vein').index(k)], *[tube(p * MM, w * MM, lv['tsides'] + (10 if w[0] > 0.2 else 0)) for p, w in lines])
    return out


# ------------------------------------------------------------------ the edge of the gum, enlarged
TIMES = 4                                                             # how many times larger than the whole tooth
EDGE = -3.6, 2.5                                                      # from where to where it goes (above the neck line)
THICK = 1.1                                                           # how deep the piece is
SULCUS = 0.69, 0.20                                                   # how deep and how wide (at its opening) the furrow between gum and tooth is
SKIN = 0.24, 0.13                                                     # how thick the gum's epithelium is on the outside and in the furrow (from there it thins out down to the neck line)
PEN = 0.015                                                           # half the width of a drawn fibre


def strokes(lines, half, room, z=0.0):
    """Lines drawn on a cut face inside a shape (room), one tone darker than the part they belong to; a single point: a dot."""
    m = flat(_area(unary_union([(LineString(q) if len(q) > 1 else Point(q[0])).buffer(half if len(q) > 1 else 1.8 * half, quad_segs=2, cap_style=2 if len(q) > 1 else 1) for q in lines]).intersection(room)), z)
    return Mesh(m.pos, m.nrm, m.tri, line=1.0)


class Edge:
    """The shapes of the enlarged piece (mm, in the plane of the cut): the edge of the gum on the side of the cheek or the lip."""

    def __init__(self, n):
        T = self.T = Tooth(n, ('mesial', {'mesial': 0.0}) if n in ('46', '47') else None)
        L, bed = Tissues(T, 0.35 * MM, THIN), Bed(T)
        k = self.k = np.sign(T.f[0])                                  # (toward the cheek)
        flat2 = lambda P, I: shapely.transform(_area(section(P, I, 2, 0.0)), lambda q: q / MM)
        enamel, cement = (flat2(*between(L.P, L.D, L.I[on])) for on in (L.crown, ~L.crown))
        cheek = Polygon([(0, -99), (0, 99), (k * 99, 99), (k * 99, -99)])
        self.neck = q0 = min(shapely.get_coordinates(enamel.intersection(cheek)), key=lambda q: q[1])
        lo, hi = np.sort([q0[0] - k * 1.5, q0[0] + k * 3.6]), q0[1] + np.array(EDGE)
        corner = np.array([[lo[0], hi[0]], [lo[1], hi[1]]])
        window = shapely.box(*corner[0], *corner[1])
        step = 0.06
        first, _, gum, bone = bed.fields(step, corner + np.array([[-2], [2]]) * step)
        gum, bone = (_area(section(*iso(f, first, np.full(3, step)), 2, 0.0)) for f in (gum, bone))
        tooth = largest(flat2(L.P, L.I))
        q = shapely.get_coordinates(tooth.exterior.segmentize(0.05))
        q = q[q[:, 1] < 0]
        held = unary_union(shapely.buffer(shapely.points(q), bed.wide(q[:, 1])))                              # (as far as the ligament reaches)
        bone = smooth_outline(largest(unary_union([bone, tooth, held.intersection(shapely.box(-99, -99, 99, bone.bounds[3]))])).buffer(0.8).buffer(-0.8), 0.12)
        bone = _area(bone.difference(tooth).intersection(shapely.box(-99, -99, 99, q0[1] - CREST + 0.3)))
        lig = largest(_area(bone.intersection(held).intersection(cheek)))
        bone = max(shapely.get_parts(_area(bone.difference(held).intersection(cheek))), key=lambda g: g.intersection(window).area)
        # the gum: its outside, the furrow between it and the tooth, the epithelium on both and down to the neck line
        gum = largest(_area(gum.buffer(1.2).buffer(-1.2).difference(unary_union([tooth, bone, lig]))))
        top = max(shapely.get_coordinates(gum), key=lambda q: q[1])
        line = tooth.exterior
        s0, s1 = (shapely.line_locate_point(line, Point(q)) for q in (q0, top))
        up = 1 if (s1 - s0) % line.length < line.length / 2 else -1
        along = lambda s: shapely.get_coordinates(shapely.line_interpolate_point(line, np.asarray(s) % line.length))
        self.along = lambda d: along(s0 + up * np.asarray(d))          # (the tooth's surface, by the way from the neck line toward the crown)
        far = lambda q: ((shapely.line_locate_point(line, Point(q)) - s0) * up + line.length / 2) % line.length - line.length / 2
        self.rim = far(top)
        d = np.linspace(self.rim - SULCUS[0], self.rim + 0.3, 24)
        out = self.outward(d)
        open_ = np.clip((d - d[0]) / SULCUS[0], 0, 1.3)[:, None] * SULCUS[1] * out
        furrow = Polygon(np.vstack([self.along(d) - 0.05 * out, (self.along(d) + open_)[::-1]])).buffer(0)
        furrow = _area(furrow.difference(tooth).buffer(-0.03).buffer(0.03))                                                              # (its bottom is round)
        gum = largest(_area(gum.difference(furrow)))
        gum = largest(_area(smooth_outline(gum, 0.09).buffer(0.1).difference(unary_union([tooth, bone, lig, furrow])).intersection(gum.buffer(0.02))))
        self.furrow = largest(_area(furrow.difference(tooth.union(gum)).intersection(shapely.box(-99, -99, 99, gum.bounds[3] - 0.04))))
        inside = LineString((self.along(d) + open_)[d < self.rim + 0.05])
        free = gum.exterior.difference(unary_union([tooth, bone, lig, furrow]).buffer(0.03)).difference(window.exterior.buffer(0.02)).intersection(window)
        taper = unary_union([Point(q).buffer(r) for q, r in zip(self.along(np.linspace(0, d[0], 40)), np.linspace(0.03, SKIN[1], 40))])
        self.skin = _area(unary_union([free.buffer(SKIN[0]), inside.buffer(SKIN[1]), taper]).intersection(gum))
        self.gum = _area(smooth_outline(largest(_area(gum.difference(self.skin))), 0.05).intersection(gum))
        self.skin = _area(gum.difference(self.gum))
        self.shapes = {'bc_enamel': enamel, 'bc_cementum': cement, 'bc_dentine': tooth.difference(enamel.union(cement)), 'lig.periodontal': lig, 'bc_compact_bone': bone, 'skin': self.skin, 'bc_gingiva': self.gum}
        self.shapes = {q: _area(g.intersection(window)) for q, g in self.shapes.items()}
        self.window, self.bone, self.tooth, self.lig = window, bone, tooth, lig

    def outward(self, d, wide=0.05):
        """The directions out of the tooth at these places of its surface (wide: over how much of it)."""
        t = self.along(np.asarray(d) + wide) - self.along(np.asarray(d) - wide)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        out = np.column_stack([t[:, 1], -t[:, 0]])
        return out * np.sign(out[:, :1] * self.k)


    def fibres(self):
        """The drawn lines: the fibres of the periodontal ligament and of the gum, and the directions of the dentine's tubules and
        of the enamel's rods."""
        out, k, up = {}, self.k, np.array([0, 1.0])
        to = lambda d, off: self.along([d])[0] + self.outward([d])[0] * off
        crest = max(d for d in np.arange(-3, 0, 0.02) if self.lig.distance(Point(to(d, 0.12))) < 1e-9)
        wide = self.lig.intersection(LineString([to(crest - 0.6, -0.1), to(crest - 0.6, 1.0)])).length
        # the ligament: from the cement down to the edge of the bone; straight across; and, most of them, from the cement up to the bone
        own = []
        for t in np.arange(-0.34, 4, 0.115):
            rise = np.interp(t, (-0.34, 0.12, 0.35, 0.8, 1.5), (-0.34, -0.10, 0, 0.05, 0.34))
            p, q = to(crest - t, -0.04), to(crest - t + rise, wide + 0.11)
            own.append(curve(p, self.outward([crest - t])[0], q, self.outward([crest - t])[0], 9))
        out['lig.periodontal'] = own
        # the gum: from the cement up into its free edge, out to its surface, and over the edge of the bone down its outside; round the tooth (cut across: dots)
        x = lambda d: self.outward([d])[0]
        tip = self.rim - 0.35
        gum = [curve(to(-0.10 - 0.09 * i, -0.02), x(-0.2), to(tip - 0.32 * i, 0.30 + 0.16 * i), up, 15) for i in range(4)]
        gum += [curve(to(-0.50 - 0.13 * i, -0.02), x(-0.5), to(-0.18 - 0.42 * i, 3.0), x(-0.5), 15) for i in range(3)]
        edge = self.bone.exterior
        over = [p for p in shapely.get_coordinates(edge.segmentize(0.05)) if p[1] > edge.bounds[3] - 1.7 and not self.lig.buffer(0.1).contains(Point(p))]
        high = max(over, key=lambda p: p[1])
        side = sorted((p for p in over if (p[0] - high[0]) * k > 0.12), key=lambda p: -p[1])
        for i, share in enumerate((0.35, 0.6, 0.85)):
            q = side[int(share * (len(side) - 1))]
            gum.append(curve(to(-0.92 - 0.09 * i, -0.02), x(-0.9), q + [k * 0.02, 0], [-0.25 * k, -1.0], 21) + np.sin(np.linspace(0, math.pi, 21))[:, None] * [k * 0.10 * (2 - i), 0.16 * (2 - i)])
        out['bc_gingiva'] = gum
        ring = Point(to(self.rim - 0.95, 0.62)).buffer(0.55).intersection(self.shapes['bc_gingiva'].buffer(-0.09)).difference(unary_union([LineString(q) for q in gum]).buffer(0.06))
        spots = np.array([ring.centroid.coords[0] + np.array([0.15 * (i + 0.5 * (j % 2)), 0.13 * j]) for i in range(-6, 7) for j in range(-6, 7)])
        rings = [q[None] for q in spots[shapely.contains_xy(ring, *spots.T)]]
        # dentine's tubules, from its surface inward and a little toward the tip of the root; enamel's rods, from the dentine out to the surface
        d = np.arange(-4, 4, 0.15)
        at, way = self.along(d), self.outward(d, 0.5)
        out['bc_dentine'] = [curve(p, -o, p - o * 2.4 - up * 0.30, -o, 15) for p, o in zip(at, way)]
        out['bc_enamel'] = [curve(p - o * 1.2 + up * 0.20, o, p + o * 0.05, o - up * 0.15, 9) for p, o in zip(at[d > -0.1], way[d > -0.1])]
        self.room = {**self.shapes, 'lig.periodontal': _area(unary_union([self.shapes[q] for q in ('lig.periodontal', 'bc_cementum', 'bc_compact_bone')]))}
        lines = {}
        for q, own in out.items():
            room = self.room[q].buffer(-0.002 if q in ('lig.periodontal', 'bc_gingiva') else -0.05)
            lines[q] = [np.array(g.coords) for line in own for g in shapely.get_parts(LineString(line).intersection(room)) if g.geom_type == 'LineString' and g.length > 0.05]
        lines['bc_gingiva'] += rings
        return lines


_EDGES = {}


def edge_of(n):
    """The shapes and the drawn lines of a tooth's enlarged piece (the same at every level of detail)."""
    if n not in _EDGES:
        E = Edge(n)
        _EDGES[n] = E, E.fibres()
    return _EDGES[n]


def edge_piece(n, lv, rng):
    """The edge of the gum on the side of the cheek or the lip, cut from there to the tongue, enlarged."""
    (E, lines), out, big = edge_of(n), Parts(), TIMES * MM
    o = np.array(E.window.centroid.coords[0])
    view = lambda g: shapely.transform(g, lambda q: (q - o) * big)
    drawn = fitted({k: view(g) for k, g in E.shapes.items()}, 0.7 * lv['tol'] * MM)
    for k, g in drawn.items():
        m = prism(g, -THICK * big, 0.0)
        out.put('bc_gingiva' if k == 'skin' else k, Mesh(m.pos, m.nrm, m.tri, pale=k == 'skin'))
    for k, q in lines.items():
        out.put(k, strokes([(p - o) * big for p in q], (PEN if k in ('lig.periodontal', 'bc_gingiva') else 0.6 * PEN) * big, view(E.room[k]), HAIR))
    out.put('bc_gingival_sulcus', ring(view(E.furrow), 0.05 * MM, lv['tsides']))
    return out


GAP = 0.007                                                           # room between the two pieces of a view
_ROOM = {}


def tooth_view(lv, rng, n, piece):
    """One piece of the view, where it stands: the whole tooth on the left, the edge of its gum on the right, side by side round
    the origin."""
    out = {'whole': main_piece, 'edge': edge_piece}[piece](n, lv, rng)
    turn = rot_z(math.pi) if n[0] == '1' else np.eye(4)               # (the crowns of the upper teeth point down)
    out = {k: m.transformed(turn) for k, m in out.items()}
    if n not in _ROOM:                                                # (the same at every level of detail)
        T = Tooth(n)
        bed, q = Bed(T), T.P[T.P[:, 2] <= 0]
        ends = np.array([o * MM for o, d in bed.ends if abs(d[0]) > 0.5])
        whole = np.array([np.min([q.min(0), *ends], 0), np.max([q.max(0), *ends], 0)])[:, :2] if len(ends) else np.array([q.min(0), q.max(0)])[:, :2]
        if not T.upper and T.seen == 'mesial':                         # (as wide as the jaw is there)
            g = min(polys_of(section(*bed.jaws[0], 2, 0.0)), key=lambda q: q.distance(Point(0, bed.tip / 2))).bounds
            whole[:, 0] = [min(whole[0, 0], g[0] * MM), max(whole[1, 0], g[2] * MM)]
        whole[0, 1] = bed.ends[-1][0][1] * MM
        big = (np.array(edge_of(n)[0].window.bounds).reshape(2, 2) - np.array(edge_of(n)[0].window.centroid.coords[0])) * TIMES * MM
        if T.upper:
            whole, big = -whole[::-1], -big[::-1]
        wide = np.ptp(whole[:, 0]) + GAP + np.ptp(big[:, 0])
        _ROOM[n] = {'whole': (-wide / 2 - whole[0, 0], -whole[:, 1].mean()), 'edge': (wide / 2 - big[1, 0], -big[:, 1].mean())}
    out = {k: m.transformed(translate(*_ROOM[n][piece], 0.0)) for k, m in out.items()}
    return out
