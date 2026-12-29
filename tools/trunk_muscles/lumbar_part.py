"""The lumbar part of the diaphragm, laid in front of what it springs from; the back border of its central tendon; its dome without dents.
In the Z-Anatomy model the lumbar part runs through its neighbours: up to 5 mm deep in psoas major, 3.7 mm in the second lumbar
vertebra, 3 mm in the twelfth rib. Textbooks draw it in front of them (VTT p. 66, figure 3.19; Hà Nội "Các cơ và mạc của cổ và
thân" 2.4; Gray):

  crura                      lie flat on the front of the lumbar vertebrae, their discs and the anterior longitudinal ligament,
                             the right one down to L3, the left one to L2
  medial arcuate ligament    crosses the front of psoas major, from the body of L1 (or L2) to the tip of its transverse process
  lateral arcuate ligament   crosses the front of quadratus lumborum, from there to the twelfth rib

The central tendon: the source's tendon faces run round the opening for the oesophagus and 25 mm down behind it. The oesophagus
passes through the FLESH of the right crus (Gray; Hà Nội 2.4), so the tendon ends in front of that opening (tendon_ends).

Method: S is the solid of everything the lumbar part passes in front of, with the cracks between the pieces closed, as a signed
depth on a grid. The part is a net of springs that wants to keep every length it has; each point (on the light models also the
middle of each edge and face) that lies in S is pushed out along the way S gets shallower, a little per round, while the springs
settle. Two pulls lead it: the crura are laid flat on the bone (crura), and the two arches meet on the tip of the first lumbar
transverse process (anchors). Above TOP nothing moves by this.

The atlas' close-up model has small dents all over the dome (the light ones do not): even_sheet.py takes them out, half of the
points by less than 0.2 mm, the deepest by 3 mm; the openings of the vena cava and the oesophagus stay as they are.

The light models are the finished close-up one with fewer triangles (light), settled once more in front of S. (Those of the atlas
span the side of the rib cage with triangles up to 10 cm long, so that their two faces cut through each other: dark slits.)

Between the crura and the spine above the first lumbar vertebra run the aorta and the azygos and hemiazygos veins; the vena cava and
the oesophagus pass through the dome. passages.py brings the back of the crura forward in front of the first three and fits the two
openings to the others (the vessels and organs come into the app later; tools/trunk_muscles/passages.json says where they run).

Last the triangles are cut along the borders between the parts that textbooks name (bordered), so that the areas that
diaphragm_places.py paints end in clean lines. That changes no shape.

The shape and its tendon mark are read from git (SOURCE), so the tool can run again at any time; the neighbours are read from the
models as they are.

    /tmp/v/bin/python tools/trunk_muscles/lumbar_part.py [--check]          (numpy, scipy, trimesh, embreex, fast-simplification; 1 minute)
then  WORK=<any folder> python tools/soft_landmarks/build.py thorax_muscles --only muscle.diaphragm  and  diaphragm_places.py
--check (seconds) writes nothing; it exits 1 when the stored diaphragm runs into a neighbour again, for instance after that has changed."""
import json, os, subprocess, sys, tempfile
import fast_simplification
import numpy as np
import trimesh
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402
import chest_wall as CW     # noqa: E402
import passages as PS       # noqa: E402
from even_sheet import by_area, calm, patches, turned, unfolded  # noqa: E402
from mesh_cuts import finer, split  # noqa: E402
from sps_ribs import shade  # noqa: E402

SOURCE = 'f31aa85'
DIR = 'models/thorax_muscles'; PART = 'muscle.diaphragm'; LEVELS = ('full', 'medium', 'low')
H = 0.5; LO = np.array([-78., 1028., -84.]); HI = np.array([78., 1200., 44.]); SHAPE = tuple(np.round((HI - LO) / H).astype(int) + 1)      # the grid of S, mm
CRACK = 1.0                                                  # mm: gaps up to twice this between two neighbours are closed
AXIS = np.array([0., -20.])                                  # x, z of the middle of the vertebral bodies
FILLED = 1096.0                                              # mm: above this height the hollow between psoas and the spine is filled as well
TOP = (1158.0, 1175.0)                                       # mm: the movement fades out between these heights
CLEAR = {'full': 0.4, 'medium': 0.6, 'low': 1.0}             # mm the part keeps from S
EDGE = 5.0                                                   # mm: the longest edge of the close-up model where it lies against S
COUNT = {'medium': 3000, 'low': 1200}                        # triangles of the light models before they are cut along the borders
ROUNDS = {'full': 1500, 'medium': 500, 'low': 500}
NEAR = {'full': 1.0, 'medium': 2.0, 'low': 3.0}              # mm: a point this close to a border (of the tendon, of a named part) is put on it
INTO = {'full': 9.0, 'medium': 20.0, 'low': 40.0}            # mm: so far into the central tendon the cuts along the other borders run (about an edge of its triangles)
TENDON = 1185.0                                              # mm: a pale mark below this height is a crus or an arch, not the central tendon
RIM = -0.15                                                  # mm: the mark of the points on the border of the tendon
RAMP = 20.0                                                  # mm: the mark of the tendon runs from 0 to 1 over this distance on both sides of its border (tools/tendons/apply.py)
BODIES = ('t10', 't11', 't12', 'l1', 'l2', 'l3', 'l4')


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- the models
def pack(name, level='full'):
    d = os.path.join(ROOT, 'models', name); f = next(x for x in sorted(os.listdir(d)) if x.endswith(f'_{level}.glb')); return IX.parts_of(*IX.read_glb(os.path.join(d, f)))


def in_mm(d, mirrored=False):
    v = np.asarray(d['POSITION'], float) * 1000; f = np.asarray(d['indices']).reshape(-1, 3)
    return trimesh.Trimesh(v * [-1, 1, 1], f[:, ::-1], process=False) if mirrored else trimesh.Trimesh(v, f, process=False)


def neighbours(level='full'):
    """what the lumbar part passes in front of. The app shows the left leg's muscles as the right ones mirrored"""
    B, L, T, C, M, Q = [pack(n, level) for n in ('vertebral_column', 'vertebral_column_ligaments', 'thorax', 'thorax_ligaments', 'lower_limb_muscles', 'thorax_muscles')]
    out = {'vertebra_' + k: in_mm(B['vertebra_' + k]) for k in BODIES}
    out |= {k: in_mm(d) for k, d in L.items() if k == 'lig.anterior_longitudinal' or k.startswith('lig.intervertebral_disc_') and k[24:].split('_')[0] in BODIES[:-1] and k[24:].split('_')[1] in BODIES}
    out |= {f'rib_{i}_{s}': in_mm(T[f'rib_{i}_{s}']) for i in (11, 12) for s in 'rl'}
    out |= {k: in_mm(d) for P in (C, L) for k, d in P.items() if 'superior_costotransverse' in k or 'lumbocostal' in k}
    out |= {'muscle.psoas_major_r': in_mm(M['muscle.psoas_major_r']), 'muscle.psoas_major_l': in_mm(M['muscle.psoas_major_r'], True)}
    out |= {k: in_mm(M[k]) for k in ('muscle.psoas_minor_r',) if k in M}
    return out | {f'muscle.quadratus_lumborum_{s}': in_mm(Q[f'muscle.quadratus_lumborum_{s}']) for s in 'rl'}


def spine():
    """points all over the spine where vessels run between it and the diaphragm"""
    B, L = pack('vertebral_column'), pack('vertebral_column_ligaments'); ms = [B['vertebra_' + k] for k in ('t9', 't10', 't11', 't12', 'l1')] + [d for k, d in L.items() if k == 'lig.anterior_longitudinal' or k.startswith('lig.intervertebral_disc_t')]
    return np.concatenate([spots(in_mm(d), 0.6) for d in ms])


# ---------------------------------------------------------------- S: the solid of all of them
def spots(m, step=0.3):
    return trimesh.sample.sample_surface(m, int(m.area / step ** 2 * 1.3) + 10, seed=1)[0]


def solid(ms):
    """the signed depth (mm, > 0 inside) in the solid of these meshes with its cracks closed"""
    P = {k: spots(m) for k, m in ms.items() if (m.bounds[0] < HI).all() and (m.bounds[1] > LO).all()}; G = np.zeros(SHAPE, bool)
    q = np.concatenate(list(P.values())); i = np.round((q - LO) / H).astype(int); i = i[((i >= 0) & (i < SHAPE)).all(1)]; G[tuple(i.T)] = True
    d = ndi.distance_transform_edt(~G) * H; lab, n = ndi.label(d > CRACK); size = np.bincount(lab.ravel()); big = np.flatnonzero(size > 0.02 * G.size); outside = np.isin(lab, big[big != 0])
    r = ndi.distance_transform_edt(~outside) * H; S = np.where(r > 0, r - CRACK, -d); C = column(P)
    return np.maximum(S, np.where(C, ndi.distance_transform_edt(C), -ndi.distance_transform_edt(~C)) * H)


def column(P):
    """the cells between the middle of the spine and the outermost point of vertebra, disc, ligament or psoas in every direction"""
    p = np.concatenate([q for k, q in P.items() if k.startswith(('vertebra', 'lig.intervertebral', 'lig.anterior', 'muscle.psoas'))]); q = p[:, [0, 2]] - AXIS; r = np.hypot(*q.T); k = r < 50; p, q, r = p[k], q[k], r[k]
    i = np.floor(np.degrees(np.arctan2(q[:, 0], q[:, 1])) + 180).astype(int) % 360; j = np.round((p[:, 1] - LO[1]) / H).astype(int); ok = (j >= 0) & (j < SHAPE[1]); R = np.zeros((360, SHAPE[1])); np.maximum.at(R, (i[ok], j[ok]), r[ok])
    R = ndi.gaussian_filter(ndi.grey_closing(np.concatenate([R, R, R]), size=(5, 7))[360:720], (1.5, 1.0), mode=('wrap', 'nearest'))
    X, Z = np.meshgrid(LO[0] + np.arange(SHAPE[0]) * H - AXIS[0], LO[2] + np.arange(SHAPE[2]) * H - AXIS[1], indexing='ij'); rr = np.hypot(X, Z); a = (np.degrees(np.arctan2(X, Z)) + 180) % 360; G = np.zeros(SHAPE, bool)
    for y in range(int(round((FILLED - LO[1]) / H)), SHAPE[1]):
        G[:, y] = rr < ndi.map_coordinates(R[:, y], [a.ravel()], order=1, mode='grid-wrap').reshape(a.shape)
    return G


def at(F, p):
    return ndi.map_coordinates(F, ((p - LO) / H).T, order=1, mode='nearest')


class Way:
    """out of S by the way it gets shallower, S smoothed over so many mm"""
    def __init__(self, S, mm):
        self.S = ndi.gaussian_filter(S, mm / H); self.g = [-c / H for c in np.gradient(self.S)]

    def __call__(self, p):
        return unit(np.stack([at(c, p) for c in self.g], 1))


# ---------------------------------------------------------------- the first push
def middle(m):
    """for every point the middle between the two faces of the sheet there, and how thick the sheet is"""
    v, n = m.vertices, m.vertex_normals; o = v - n * 0.02; loc, ray, _ = RayMeshIntersector(m, scale_to_box=False).intersects_location(o, -n, multiple_hits=False)
    thick = np.full(len(v), np.nan); thick[ray] = np.linalg.norm(loc - o[ray], axis=1); thick[~(thick < 9)] = np.nan; ok = np.isfinite(thick)
    mid = v - n * (thick / 2)[:, None]; _, i = cKDTree(mid[ok]).query(v[~ok], k=6); mid[~ok] = mid[ok][i].mean(1); thick[~ok] = np.median(thick[ok][i], 1); return mid, thick


def pushed(m, S, clear, soft=4.0):
    """how far each point goes so that the middle of the sheet comes to lie half its thickness in front of S, both faces by the same way"""
    mid, thick = middle(m); W = Way(S, 2.5); want = -(clear + thick / 2); inside = ((mid > LO + 2) & (mid < HI - 2)).all(1); p = mid.copy(); need = np.zeros(len(p)); live = inside & (at(W.S, p) > want) & (mid[:, 1] < TOP[1])
    while live.any() and need.max() < 40:
        i = np.flatnonzero(live); p[i] += W(p[i]) * 0.25; need[i] += 0.25; live[i] = at(W.S, p[i]) > want[i]
    # the neighbours of a point that moves come along, less and less with the distance
    d, i = cKDTree(mid).query(mid, k=60, distance_upper_bound=3 * soft); w = np.exp(-(np.where(np.isfinite(d), d, 1e9) / soft) ** 2 / 2); i = np.where(np.isfinite(d), i, 0); w /= w.sum(1, keepdims=True); far = need.copy()
    for _ in range(3000):
        b = np.maximum(need, 0.97 * (far[i] * w).sum(1)); done = np.abs(b - far).max() < 1e-3; far = b
        if done:
            break
    left = far * inside; q = mid.copy()
    while left.max() > 1e-6:
        s = np.minimum(left, 0.25); k = s > 0; q[k] += W(q[k]) * s[k, None]; left = left - s
    D = q - mid
    for _ in range(3):
        D = (D[i] * w[..., None]).sum(1) * 0.5 + D * 0.5
    return D


# ---------------------------------------------------------------- the two pulls
def turns(a, b):
    return a[0] * b[1] - a[1] * b[0]


def front(S, y, side):
    """the taut line round the front of S at the height y, from 20 degrees across the midline out to the side: its points (x, z), 0.25 mm apart"""
    th = np.radians(np.arange(-20, 111)) * side; r = np.arange(4, 62, 0.25); p = np.stack([AXIS[0] + r * np.sin(th)[:, None], np.full((len(th), len(r)), y), AXIS[1] + r * np.cos(th)[:, None]], -1)
    v = at(S, p.reshape(-1, 3)).reshape(len(th), -1) > 0; far = np.where(v.any(1), len(r) - 1 - np.argmax(v[:, ::-1], 1), 0); q = p[np.arange(len(th)), far][:, [0, 2]]
    keep = [0]                                               # the hull: a string pulled taut round these points
    for i in range(1, len(q)):
        while len(keep) > 1 and side * turns(q[keep[-1]] - q[keep[-2]], q[i] - q[keep[-1]]) >= 0:
            keep.pop()
        keep.append(i)
    q = q[keep]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.arange(0, s[-1], 0.25); return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)


def crura(x0, S, clear):
    """where the points of the two crura belong. In the source a crus is a band that stands on edge beside the vertebra. Here it is folded
    outwards round its front edge, which keeps its place, so that the face that looked at the vertebra lies on the front of it"""
    ys = np.arange(1038, 1112, 1.0); to = x0.copy(); pull = np.zeros(len(x0)); g1 = ndi.gaussian_filter1d
    for side in (-1, 1):
        k = np.flatnonzero((x0[:, 1] < 1114) & (x0[:, 0] * side > 0) & (x0[:, 0] * side < 34) & (x0[:, 2] > -22)); q = x0[k][:, [0, 2]]; y = x0[k, 1]; by = lambda v: np.interp(y, ys, v)   # noqa: E731,B023
        cut = [np.flatnonzero(np.abs(y - h) < 4) for h in ys]; long = np.full((len(ys), 2), np.nan)                  # the long way across the band, from its front edge backwards
        for n, i in enumerate(cut):
            if len(i) > 5:
                _, sv, vt = np.linalg.svd(q[i] - q[i].mean(0), full_matrices=False)
                if sv[0] > 1.6 * sv[1]:
                    long[n] = vt[0] * np.sign(vt[0] @ [side, -1])
        ok = np.isfinite(long[:, 0]); long = unit(np.stack([g1(np.interp(ys, ys[ok], long[ok, j]), 5) for j in (0, 1)], 1)); out = np.stack([-long[:, 1], long[:, 0]], 1) * side      # out: the side of the band that comes to look forwards
        lo = np.full((len(ys), 2), np.nan)                   # the front edge and the inner face at each height, in the band's own two directions
        for n, i in enumerate(cut):
            if len(i) > 5:
                lo[n] = (q[i] @ long[n]).min(), (q[i] @ out[n]).min()
        ok = np.isfinite(lo[:, 0]); lo = np.stack([g1(np.interp(ys, ys[ok], lo[ok, j]), 4) for j in (0, 1)], 1); edge = long * lo[:, :1] + out * lo[:, 1:]
        L, O = [np.stack([by(v[:, 0]), by(v[:, 1])], 1) for v in (long, out)]; u, v = (q * L).sum(1) - by(lo[:, 0]), (q * O).sum(1) - by(lo[:, 1])
        us = np.arange(0, 40.0); line = np.zeros((len(ys), len(us), 2)); off = np.zeros_like(line)
        for n, h in enumerate(ys):
            c = front(S, h, side); i = np.argmin(np.linalg.norm(c - edge[n], axis=1)); j = np.clip(i + np.round(us / 0.25).astype(int), 0, len(c) - 2); line[n] = c[j]
            t = c[np.minimum(j + 8, len(c) - 1)] - c[np.maximum(j - 8, 0)]; off[n] = unit(np.stack([-t[:, 1], t[:, 0]], 1) * side)
        line, off = [ndi.gaussian_filter(m, (3, 2, 0)) for m in (line, off)]; off = unit(off); c = [y - ys[0], np.clip(u, 0, 39)]; on = lambda m: np.stack([ndi.map_coordinates(m[..., j], c, order=1, mode='nearest') for j in (0, 1)], 1)   # noqa: E731,B023
        P = on(line) + on(off) * (clear + v)[:, None]; to[k] = np.stack([P[:, 0], y, P[:, 1]], 1); pull[k] = np.clip((1106 - y) / 16, 0, 1) * 0.8
    return to, pull


def anchors(x0, l1, to, pull):
    """the point where the two arches of a side meet goes to the tip of the first lumbar transverse process"""
    for s in (-1, 1):
        v = l1.vertices[l1.vertices[:, 0] * s > 0]; tip = v[np.argmax(v[:, 0] * s)] + [0, 0, 1.2]
        r = np.flatnonzero((x0[:, 0] * s > 28) & (x0[:, 0] * s < 52) & (x0[:, 1] < 1140) & (x0[:, 2] < -30)); meet = x0[r[np.argmin(np.linalg.norm(x0[r] - tip, axis=1))]]
        f = np.exp(-(np.linalg.norm(x0 - meet, axis=1) / 5) ** 2); k = f > 0.05; to[k] = x0[k] + (tip - meet) * f[k, None]; pull[k] = np.maximum(pull[k], 0.25 * f[k])
    return to, pull


# ---------------------------------------------------------------- springs and contact
def evened(x0, k, reach=10.0):
    """the matrix that puts the movement of each of the points k on the plane that fits the movements round it best: stretching, turning and
    bending over more than `reach` mm pass, creases do not"""
    tree = cKDTree(x0); near = tree.query_ball_point(x0[k], reach); r, c, w = [], [], []
    for n, (i, j) in enumerate(zip(k, near)):
        j = np.array(j); d = x0[j] - x0[i]; g = np.exp(-(d ** 2).sum(1) / (reach / 2) ** 2); A = np.c_[np.ones(len(j)), d]; N = (A * g[:, None]).T @ A + np.diag([0, 1, 1, 1]) * g.sum() * 0.3; m = np.linalg.solve(N, (A * g[:, None]).T)[0]
        r.append(np.full(len(j), n)); c.append(j); w.append(m)
    return coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(len(k), len(x0))).tocsr()


def settled(x0, F, start, S, clear, rounds, to=None, pull=None, moves=None, zone=30.0, near=9.0):
    """the net of springs x0 (triangles F), from `start` on, out of S: each spring keeps its length, no point, edge or face stays in S.
    Only what lies within zone mm of a point that has moved, or of one of `moves`, gives way"""
    x = start.copy(); W = Way(S, 1.0); e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    d, i = cKDTree(x0).query(x0, k=14, distance_upper_bound=near); a = np.repeat(np.arange(len(x0)), 14).reshape(-1, 14); ok = np.isfinite(d) & (i != a); q = np.unique(np.sort(np.concatenate([e, np.stack([a[ok], i[ok]], 1)]), 1), axis=0)
    L = np.linalg.norm(x0[q[:, 0]] - x0[q[:, 1]], axis=1); w = 1 / np.maximum(L, 1.0); sums = np.bincount(q.ravel(), np.repeat(w, 2), minlength=len(x))
    moves = np.linalg.norm(start - x0, axis=1) > 0.3 if moves is None else moves
    if pull is not None:
        moves |= pull > 0
    free = np.clip((zone - cKDTree(x0[moves]).query(x0)[0]) / 10, 0, 1) * ((x0 > LO + 3) & (x0 < HI - 3)).all(1) * np.clip((TOP[1] - x0[:, 1]) / (TOP[1] - TOP[0]), 0, 1)
    x = x0 + (x - x0) * np.minimum(free * 3, 1)[:, None]
    # the places that are held against S: every point, the middle of every edge and of every face
    n = len(x); m = np.concatenate([np.arange(n)[:, None].repeat(6, 1), e.repeat(3, 1), F.repeat(2, 1)]); use = free[m].min(1) > 0; m = m[use]; K = coo_matrix((np.full(m.size, 1 / 6), (np.arange(len(m)).repeat(6), m.ravel())), shape=(len(m), n)).tocsr(); KT = K.T.tocsr()
    k0 = np.flatnonzero(free > 0); E = evened(x0, k0)
    for turn in range(rounds):
        x[k0] += (E @ (x - x0) - (x - x0)[k0]) * (0.5 * free[k0] * np.clip(2 - 2 * turn / rounds, 0.5, 1))[:, None]
        d = x[q[:, 1]] - x[q[:, 0]]; l = np.linalg.norm(d, axis=1); c = (0.5 * w * (l - L) / np.maximum(l, 1e-9))[:, None] * d
        x += np.stack([np.bincount(q[:, 0], c[:, a], minlength=n) - np.bincount(q[:, 1], c[:, a], minlength=n) for a in range(3)], 1) * (1.6 * free / sums)[:, None]
        if pull is not None:
            x += (to - x) * (pull * free)[:, None]
        p = K @ x; s = at(W.S, p) + clear; k = np.flatnonzero(s > 0)            # (against the smoothed S: the grid's own steps would show as ripples)
        if len(k):
            hit = np.zeros(len(p)); hit[k] = 1; way = np.zeros_like(p); way[k] = W(p[k]) * np.minimum(s[k], 0.8)[:, None]; x += (KT @ way) / np.maximum(KT @ hit, 1e-9)[:, None] * (KT @ hit > 0)[:, None]
    p = K @ x; s = at(S, p) + clear; l = np.linalg.norm(x[q[:, 1]] - x[q[:, 0]], axis=1); stretch = np.abs(l / L - 1)
    print('  points', n, '| still in S by at most %.2f mm' % max(0, s.max() - clear), '| springs changed by more than 25 %%: %d of %d' % ((stretch > 0.25).sum(), len(q)), '| a point moves at most %.1f mm' % np.linalg.norm(x - x0, axis=1).max())
    return x


# ---------------------------------------------------------------- the central tendon
def tendon_ends(p, g):
    """how deep in the pale tendon the points p (mm) lie, where the source says g. Seen from above and behind (the way the slope behind the
    dome faces) the back border of the central tendon runs in front of the opening for the oesophagus, whose middle lies 4 mm to the left
    of the midline, and meets the source's own border 25 mm to either side. The pale crura and arches, further down, stay"""
    a = np.radians(130); down = (p[:, 1] - 1235) * np.cos(a) - (p[:, 2] - 10) * np.sin(a); x = np.abs(p[:, 0] - 5)
    border = 6 - 9.5 * np.exp(-(x / 13) ** 2) + 0.02 * np.clip(x - 20, 0, None) ** 2; return np.where((x < 45) & (down > -20) & (p[:, 1] > 1185), np.minimum(g, border - down), g)


# ---------------------------------------------------------------- the levels
def source(level):
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:{DIR}/muscles_{level}.glb'], check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(raw); f.flush(); return IX.parts_of(*IX.read_glb(f.name))[PART]


def marked(d, g, level):
    """the part with its triangles cut along the border of the tendon, g = 0 (MARK: how deep in the tendon a point lies, mm). A point on the
    border counts as flesh by a hair: an edge between two of them would show as a pale line where it crosses flesh"""
    d, g = split(d, g, NEAR[level], onto=True); d['MARK'] = np.where(g == 0, RIM, g)[:, None]; used = np.unique(d['indices']); to = np.full(len(g), -1); to[used] = np.arange(len(used))
    return {k: to[v] if k == 'indices' else v[used] for k, v in d.items()}


def sheet(S):
    """the close-up model before it moves: without dents, cut along the border of the tendon, and finer where it will lie against S"""
    d = source('full'); x = np.asarray(d['POSITION'], float) * 1000; F = np.asarray(d['indices']).reshape(-1, 3); g = (0.5 - np.asarray(d['COLOR_0'], float)[:, 3] / 65535) * 2 * RAMP
    go, n, inner = patches(x, F); x = x + go; F = turned(x, F, inner); g = tendon_ends(x, g); g = np.where((np.abs(g) < 15) & (x[:, 1] > TENDON), calm(x, F, g), g)
    return finer(marked({'POSITION': x, 'NORMAL': n, 'indices': F}, g, 'full'), lambda q: (q[:, 1] < TOP[0] + 7) & (np.abs(q[:, 0]) < 62) & (q[:, 2] < 25) & (at(S, q) > -6), EDGE, longest=True)


def light(full, level):
    """a light model: the finished close-up one with fewer triangles, its shading and the border of its tendon"""
    x, F = fast_simplification.simplify(full['POSITION'].astype(np.float32), full['indices'].astype(np.int32), target_count=COUNT[level], agg=7); x = x.astype(float)
    v = on_part(full, np.c_[full['NORMAL'], full['MARK']])(x, by_area(x, F)); return marked({'POSITION': x, 'NORMAL': unit(v[:, :3]), 'indices': F}, v[:, 3], level)


def on_part(d, values, alike=4):
    """a function of places (mm; and the way each looks, where it is known): the values of the part's points at the nearest places of its
    surface. alike: so many mm of distance weigh as much as looking square to the way"""
    m = trimesh.Trimesh(d['POSITION'], d['indices'], process=False); q, f = trimesh.sample.sample_surface(m, int(m.area / 1.5), seed=1); b = trimesh.triangles.points_to_barycentric(m.triangles[f], q)
    v = (values[m.faces[f]] * b[..., None]).sum(1); near, like = cKDTree(q), cKDTree(np.c_[q, alike * m.face_normals[f]])

    def find(p, n=None):
        r, i = near.query(p, k=4) if n is None else like.query(np.c_[p, alike * n], k=4); w = 1 / (r + 0.1); return (v[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    return find


# ---------------------------------------------------------------- the borders of the named parts
def reaches():
    """how far to the side the lumbar part goes: 3 mm beyond the outer border of quadratus lumborum, where the lateral arcuate ligament
    ends at the twelfth rib; and half the width of the sternal part, which is as wide as the lower end of the xiphoid process"""
    q = in_mm(pack('thorax_muscles')['muscle.quadratus_lumborum_r']).vertices; q = q[(q[:, 1] > 1090) & (q[:, 1] < 1125)]; x = in_mm(pack('thorax')['xiphoid_process']).vertices
    return float(-q[:, 0].min()) + 3, float(np.abs(x[x[:, 1] < x[:, 1].min() + 12, 0]).max()) + 2.5


def borders(p, rib, xiphoid):
    """for the points p (mm) the distance to each border between named parts, < 0 on the side of the named one, and where the border runs"""
    x, y, z = p.T; back = z < 30
    return {'lumbar': (np.abs(x) - rib, back), 'sternal': (np.abs(x + 0.5) - xiphoid, z > 45),
            'crura': (np.abs(x) - np.where(y < 1088, 99, np.interp(y, [1088, 1096, 1240], [30, 24, 34])), back & (y > 1088)),
            'right crus': (x - np.interp(y, [1150, 1170, 1205, 1225], [4, 9, 18, 21]), back & (y > 1120) & (np.abs(x) < 34))}


def bordered(d, level, reach):
    """the settled part with its triangles cut along these borders, as far as the central tendon"""
    for name in ('lumbar', 'sternal', 'crura', 'right crus'):
        tree, mark = cKDTree(d['POSITION']), d['MARK'][:, 0]; near = np.where(mark == RIM, 0.1, NEAR[level])         # (the border of the tendon keeps its place)
        flesh = lambda p: (mark[tree.query(p)[1]] < INTO[level]) | (p[:, 1] < TENDON)   # noqa: E731,B023
        d, _ = split(d, borders(d['POSITION'], *reach)[name][0], near, lambda p: borders(p, *reach)[name][1] & flesh(p), onto=True)      # noqa: B023
    used = np.unique(d['indices']); to = np.full(len(d['POSITION']), -1); to[used] = np.arange(len(used)); return {k: to[v] if k == 'indices' else v[used] for k, v in d.items()}


def made():
    """the new part on every level: points and marks (mm), normals, triangles"""
    ms = neighbours(); S = solid(ms); reach = reaches(); d = sheet(S); x0 = d['POSITION']; clear = CLEAR['full']; print('full', flush=True)
    start = x0 + pushed(trimesh.Trimesh(x0, d['indices'], process=False), S, clear); x = settled(x0, d['indices'], start, S, clear, ROUNDS['full'], *anchors(x0, ms['vertebra_l1'], *crura(x0, S, clear)))
    R = PS.room(spine()); d = PS.cleared({**d, 'POSITION': x}, R, 'full'); x = unfolded(d['POSITION'], d['indices'], lambda p: (p[:, 1] < TOP[0]) & (np.abs(p[:, 0]) < 62) & (p[:, 2] < 25))      # (the net leaves small folds where the arches meet the crura)
    _, way, has = patches(x, d['indices']); full = {**d, 'POSITION': x, 'NORMAL': np.where(has[:, None], way, by_area(x, d['indices']))}; out = {'full': bordered(full, 'full', reach)}
    for level in LEVELS[1:]:
        d = light(full, level); x0 = d['POSITION']; print(level, flush=True)
        x = settled(x0, d['indices'], x0, S, CLEAR[level], ROUNDS[level], moves=(at(S, x0) + CLEAR[level] > 0) & ((x0 > LO + 3) & (x0 < HI - 3)).all(1)); out[level] = bordered(PS.behind({**d, 'POSITION': x}, R, level, 0.15), level, reach)
    return out


DEEP = {'full': 0.3, 'medium': 0.6, 'low': 1.2}             # mm the part may lie in a neighbour


def lies_in(m, p):
    """which of the points lie in the mesh: what rays in five directions say in the majority, so that open edges do no harm"""
    ray = RayMeshIntersector(m, scale_to_box=False); votes = np.zeros(len(p))
    for way in unit(np.array([[0.31, 0.12, 0.94], [-0.77, 0.21, 0.6], [0.05, -0.98, 0.19], [0.88, -0.3, -0.36], [-0.2, 0.7, -0.68]])):
        _, i, t = ray.intersects_location(p, np.tile(way, (len(p), 1)), multiple_hits=True); votes += np.bincount(i, np.sign(m.face_normals[t] @ way), len(p)) > 0.5
    return votes > 2


def check():
    """the stored part against its neighbours as they are now"""
    ms = neighbours(); bad = []
    for level in LEVELS:
        m = in_mm(pack('thorax_muscles', level)[PART]); p = np.concatenate([m.vertices, m.vertices[m.edges_unique].mean(1), m.triangles_center]); p = p[(p[:, 1] < TOP[1]) & (np.abs(p[:, 0]) < HI[0])]; most = 0, ''
        for name, b in ms.items():
            q = p[((p > b.bounds[0]) & (p < b.bounds[1])).all(1)]; q = q[lies_in(b, q)] if len(q) else q
            if len(q):
                deep = np.abs(trimesh.proximity.closest_point(b, q)[1]).max(); most = max(most, (deep, name))
                if deep > DEEP[level]:
                    bad.append(f'{level}: {deep:.1f} mm in {name}')
        p = np.concatenate([m.vertices, m.vertices[m.edges_unique].mean(1), m.triangles_center]); passing = {n: max(0., PS.depth(p, PS.tube(n)).max()) for n in PS.VESSELS}; bad += [f'{level}: {deep:.1f} mm in the place of {n}' for n, deep in passing.items() if deep > DEEP[level]]
        print(level, 'deepest in a neighbour: %.2f mm %s' % most, '| in a vessel behind the crura: %.2f mm' % max(passing.values()))
    print('THE LUMBAR PART OF THE DIAPHRAGM IN FRONT OF ITS NEIGHBOURS:', 'PASS' if not bad else 'FAIL (' + '; '.join(bad) + ': run the tool)'); sys.exit(1 if bad else 0)


def main():
    if '--check' in sys.argv:
        check()
    B = IX.bake_module(); new = made(); count, sizes = {PART: {}}, {}
    for level, d in new.items():
        x, n, g, F = d['POSITION'], d['NORMAL'], d['MARK'][:, 0], d['indices']; looks = {**B, 'vertex_normals': lambda v, f: (n, B['vertex_normals'](v, f)[1])}        # noqa: B023
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); alpha = np.round(np.clip(0.5 - g / (2 * RAMP), 0, 1) * 65535)
        P[PART] = d = {**P[PART], 'POSITION': x / 1000, 'indices': F, 'COLOR_0': np.tile(alpha[:, None], (1, 4))}; put = {PART: d}; shade(looks, P, put, level, IX.OCCLUDERS); IX.write_glb(path, j, b, put); count[PART][level] = len(F)
        sizes[level] = {'triangles': int(sum(len(d['indices']) for d in P.values())), 'vertices': int(sum(len(d['POSITION']) for d in P.values())), 'bytes': os.path.getsize(path)}
    x = new['full']['POSITION'] / 1000; CW.noted(count, {PART: (x.min(0), x.max(0))}, sizes, lambda name: None); print(count, sizes)


if __name__ == '__main__':
    main()
