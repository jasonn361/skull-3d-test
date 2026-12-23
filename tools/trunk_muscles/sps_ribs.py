"""Serratus posterior superior: its four slips on ribs 1 to 4 (person, 2026-12-22: "Follow the vtt book").
The Z-Anatomy sheet runs from the spinous processes of C6 to T2 to ribs 2 to 5, as Gray has it. The VTT book (p. 69) and the
Hà Nội lesson end it on the first four ribs, so the card says that, and a card may not name a place the model does not show.
Here the sheet keeps its origin, its mesh and its tendon mark, and every slip goes one rib up:

  slips 2 to 4   end where the atlas had the slips of ribs 2 to 4, a little lateral to the rib's angle (ZONE, LAND)
  slip 1         goes to the outer border of the first rib, 27 to 36 mm past its tubercle: the only stretch of that border
                 that is free. Medial to it the scalenus posterior, the first levator costae and the iliocostalis cover the
                 rib; lateral to it the serratus anterior starts. The slip runs straight down and out from C6 and C7, as the
                 others do, over the scalenus posterior, and turns in round that muscle's lateral edge onto the rib (TOP_UP,
                 TOP_LOW, BORDER); its last part is laid as two clean layers that taper to the tip (TIP, FRAY), where the
                 atlas tip is frayed

Method: everything is unrolled round an upright axis (arc, height, radius). The floor is what lies under the sheet, seen from
outside: ribs, vertebrae, the deep back muscles, the levatores costarum, the external intercostals and the two scalene
muscles behind. A sheet pulled taut over that floor inside its own outline is the highest of the floor and of every straight
chord between two floor points (taut). The atlas sheet is smooth and does not show every edge under it, so each of its points
keeps its height over that floor smoothed to the scale of the sheet (SOFT); then both faces move in or out, smoothly, until the
deep face lies on the taut floor. Over the sheet lie the trapezius, the rhomboids, the levator scapulae, the serratus anterior
and the shoulder blade with the subscapularis (ROOF): where they leave less room than the sheet is thick, it is as thin as the
room. In the unrolled plane the points move by one smooth map (thin plate spline) that keeps the origin edge and takes each
slip's end to its new rib; the top slip, which has the longest way, is laid out between two drawn margins.

The shape is read from git (SOURCE), so the tool can run again at any time; the floor is read from the models as they are.
The left side is the right one mirrored.

    /tmp/v/bin/python tools/trunk_muscles/sps_ribs.py [--check]      (numpy, scipy, trimesh, embreex, Pillow)
then  WORK=<any folder> python tools/soft_landmarks/build.py back_muscles --only muscle.serratus_posterior_superior_r,muscle.serratus_posterior_superior_l
--check writes nothing and exits 1 when the stored models are not what the tool makes."""
import json, os, subprocess, sys, tempfile
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline, LinearNDInterpolator, RBFInterpolator
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402
import chest_wall as CW     # noqa: E402
from chest_wall import unit  # noqa: E402

SOURCE = 'f31aa85'
DIR = 'models/back_muscles'; PART = 'muscle.serratus_posterior_superior_'; LEVELS = ('full', 'medium', 'low')
ZA, R0 = 20.0, 80.0                      # unrolled round x = 0, z = ZA (mm); arc = the angle from straight behind x R0
STEP = 0.5; GA = np.arange(-8, 112 + 1e-9, STEP); GB = np.arange(1322, 1482 + 1e-9, STEP)      # the grid: arc, height (mm)
FLOOR = {'models/thorax/thorax_full.glb': [f'rib_{i}_r' for i in range(1, 8)],
         'models/vertebral_column/vertebral_column_full.glb': ['vertebra_c4', 'vertebra_c5', 'vertebra_c6', 'vertebra_c7'] + [f'vertebra_t{i}' for i in range(1, 7)],
         'models/back_muscles/muscles_full.glb': ['muscle.iliocostalis_r', 'muscle.longissimus_r', 'muscle.spinalis_r', 'muscle.semispinalis_r', 'muscle.multifidus_r', 'muscle.rotatores_r',
                                                  'muscle.splenius_cervicis_r', 'muscle.splenius_capitis_r', 'muscle.intertransversarii_r'],
         'models/thorax_muscles/muscles_full.glb': ['muscle.levatores_costarum_r', 'muscle.external_intercostals_r'],
         'models/neck_muscles/muscles_full.glb': ['muscle.scalenus_posterior_r', 'muscle.scalenus_medius_r']}
ROOF = {'models/back_muscles/muscles_full.glb': ['muscle.trapezius_r', 'muscle.rhomboid_major_r', 'muscle.rhomboid_minor_r', 'muscle.levator_scapulae_r'],
        'models/upper_limb_muscles/muscles_full.glb': ['muscle.serratus_anterior_r', 'muscle.subscapularis_r'], 'models/upper_limb/upper_limb_full.glb': ['scapula_r']}
BONES_BEHIND = ('models/vertebral_column/vertebral_column_{level}.glb', 'models/thorax/thorax_{level}.glb')      # they shade the back muscles
SPAN = 28.0                              # mm: the longest chord a taut sheet bridges (from the scalenus posterior to the first rib it is 26)
CLEAR = 0.2                              # mm the deep face keeps over the taut floor
SOFT = 3.0                               # mm: the floor is smoothed to the scale of the sheet (the atlas sheet does not show every edge under it)
ROOM = 0.3                               # mm the outer face keeps under what lies over the sheet
THIN = {'full': 0.36, 'medium': 0.8, 'low': 0.9}      # the least share of its thickness the sheet keeps there; a light model has long flat faces, and the two faces of a thin sheet would cross
GAP = {'medium': 0.6, 'low': 0.8}        # mm the outer face stands over the deep face at least on the light models, 3 mm and more from the rim
HEIGHTS = (-1.5, 6.5)                    # mm: the heights over the smooth floor a point may keep (deep face about 0, outer face about 3.3)
# where the atlas slips sit on ribs 2 to 5 (stations past the tubercle, offsets across the rib, up positive; mm, unrolled) and where
# each goes: the rib above, the stations the atlas slip of that rib had, on the part of the rib that is seen from outside
ZONE = {3: (20, 51, -3.2, 7.0), 4: (43, 81, -6.4, 6.0), 5: (32, 59, -2.7, 7.9)}
LAND = {3: (2, 12, 33, -0.7, 3.2), 4: (3, 20, 51, -2.6, 4.2), 5: (4, 46, 75, -3.6, 4.2)}
# the top slip from where it leaves the sheet (arc 42) to its tip (arc 80): its two margins after the move, up to the first rib's
# border (the lower one then runs along the border, the upper one meets it at the tip: read from the rib, BORDER); between the
# top slip and the second one runs notch()
TOP_OLD = (42.0, 80.0)
TOP_UP = [(43, 1454), (58, 1447), (72, 1440), (80, 1433.5)]
TOP_LOW = [(43, 1443.5), (57.5, 1438), (72, 1432.5)]
BORDER = (78.5, 87.0)                    # arc: the stretch of the first rib's outer border the slip ends on
FRAY = (72.0, 0.94)                      # the atlas slip is frayed past this arc; that part makes the last 6 % of the new slip
TIP = (3.0, 1.0)                         # mm: how thick the top slip is before its end and at its very tip (a clean taper: the atlas tip is frayed)
SMOOTH = 2.0                             # of the spline: it need not hit every point of a slip's end exactly


def cyl(p):
    p = np.asarray(p, float); th = np.arctan2(-p[:, 0], -(p[:, 2] - ZA)); return np.stack([th * R0, p[:, 1], np.hypot(p[:, 0], p[:, 2] - ZA)], 1)


def uncyl(c):
    c = np.asarray(c, float); th = c[..., 0] / R0; return np.stack([-c[..., 2] * np.sin(th), c[..., 1], ZA - c[..., 2] * np.cos(th)], -1)


def at(G, a, b):
    """the value of a grid at (arc, height)"""
    return ndi.map_coordinates(G, [(np.asarray(b, float) - GB[0]) / STEP, (np.asarray(a, float) - GA[0]) / STEP], order=1, mode='nearest')


def atlas(level):
    """the back muscles as the atlas build left them"""
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:{DIR}/muscles_{level}.glb'], check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(raw); f.flush(); return IX.parts_of(*IX.read_glb(f.name))


def source(level):
    """both sides of the muscle"""
    P = atlas(level); return {s: P[PART + s] for s in 'rl'}


def solid(parts, was=False):
    """some parts of the models as one mesh (mm), and which part each face belongs to; was: the back muscles as the atlas has them"""
    vs, fs, owner, names, off = [], [], [], [], 0
    for path, ids in parts.items():
        P = atlas('full') if was and path.startswith(DIR) else IX.parts_of(*IX.read_glb(os.path.join(ROOT, path)))
        for pid in ids:
            v = np.asarray(P[pid]['POSITION'], float) * 1000; f = np.asarray(P[pid]['indices']).reshape(-1, 3)
            vs.append(v); fs.append(f + off); owner += [len(names)] * len(f); names.append(pid); off += len(v)
    return trimesh.Trimesh(np.concatenate(vs), np.concatenate(fs), process=False), np.array(owner), names


def floor():
    """the radius of what lies under the sheet in every cell of the grid, and which part that is"""
    mesh, owner, names = solid(FLOOR); aa, bb = np.meshgrid(GA, GB); th = aa.ravel() / R0; far = 300.0
    org = np.stack([-far * np.sin(th), bb.ravel(), ZA - far * np.cos(th)], 1); way = np.stack([np.sin(th), np.zeros_like(th), np.cos(th)], 1)
    loc, ray, tri = mesh.ray.intersects_location(org, way, multiple_hits=False)
    F = np.full(len(th), np.nan); Own = np.full(len(th), -1); F[ray] = far - np.linalg.norm(loc - org[ray], axis=1); Own[ray] = owner[tri]
    return filled(F.reshape(aa.shape)), Own.reshape(aa.shape), names


def room(T):
    """mm between the surface radius = T and what lies over the sheet, per cell (a large number where nothing does). The rhomboids as
    the atlas has them: spines.py moves them later, and lays them on this sheet"""
    mesh, _, _ = solid(ROOF, True); aa, bb = np.meshgrid(GA, GB); th = aa.ravel() / R0
    org = uncyl(np.stack([aa.ravel(), bb.ravel(), T.ravel() - 0.5], 1)); loc, ray, _ = mesh.ray.intersects_location(org, np.stack([-np.sin(th), np.zeros_like(th), -np.cos(th)], 1), multiple_hits=False)
    out = np.full(len(th), 99.0); out[ray] = np.linalg.norm(loc - org[ray], axis=1) - 0.5; return out.reshape(aa.shape)


def filled(G):
    """a grid with its empty cells (nan) taking the value of the nearest full one"""
    hole = np.isnan(G); return G[tuple(ndi.distance_transform_edt(hole, return_distances=False, return_indices=True))] if hole.any() else G


def spread(ab, values):
    """values known at scattered points, as a grid"""
    aa, bb = np.meshgrid(GA, GB); return filled(LinearNDInterpolator(ab, values)(np.stack([aa.ravel(), bb.ravel()], 1)).reshape(aa.shape))


def outline(ab, f, grow=0):
    """the cells a mesh covers in the unrolled plane"""
    im = Image.new('L', (len(GA), len(GB)), 0); dr = ImageDraw.Draw(im); x = (ab[:, 0] - GA[0]) / STEP; y = (ab[:, 1] - GB[0]) / STEP
    for t in f:
        dr.polygon([(x[i], y[i]) for i in t], fill=1, outline=1)
    m = np.array(im) > 0
    return ndi.binary_dilation(m, iterations=grow) if grow else m


def taut(F, mask, span=SPAN):
    """the sheet pulled taut over the floor inside its own outline: the highest of the floor and of every chord of up to `span` mm
    that rests on two floor points and runs inside the outline all the way; outside the outline the floor itself"""
    T = F.copy(); H, W = F.shape
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (1, 2), (2, -1), (1, -2)):
        n = int(span / (np.hypot(dx, dy) * STEP))

        def shifted(k, dx=dx, dy=dy):
            v = np.zeros_like(F); ok = np.zeros(F.shape, bool); sx, sy = k * dx, k * dy
            ys = slice(max(0, sy), min(H, H + sy)); yd = slice(max(0, -sy), min(H, H - sy)); xs = slice(max(0, sx), min(W, W + sx)); xd = slice(max(0, -sx), min(W, W - sx))
            v[yd, xd] = F[ys, xs]; ok[yd, xd] = mask[ys, xs]; return v, ok
        fw, bw = [], []
        for k, run in ((1, fw), (-1, bw)):
            inside = mask.copy()
            for i in range(1, n):
                v, ok = shifted(k * i); inside = inside & ok; run.append((v, inside))
        for i in range(1, n):
            a, oka = bw[i - 1]
            if not oka.any():
                break
            for j in range(1, n - i + 1):
                b, okb = fw[j - 1]; v = (a * j + b * i) / (i + j); T = np.where(oka & okb & (v > T), v, T)
    return T


def level_rim(T, mask, ring=4, drop=3.0):
    """a rim that hangs over the edge of what the sheet lies on stays level with the sheet beside it"""
    core = ndi.binary_erosion(mask, iterations=ring)
    near = T[tuple(ndi.distance_transform_edt(~core, return_distances=False, return_indices=True))]
    return np.where(mask & ~core & (T < near - drop), near, T)


def normals(T):
    """the outward normal of the surface radius = T(arc, height), per cell"""
    aa, bb = np.meshgrid(GA, GB); X = uncyl(np.stack([aa, bb, ndi.gaussian_filter(T, 3.0)], -1))
    n = unit(np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1))); th = aa / R0
    return n * np.sign((n * np.stack([-np.sin(th), np.zeros_like(th), -np.cos(th)], -1)).sum(-1, keepdims=True))


def vec_at(N, a, b):
    return unit(np.stack([at(N[..., k], a, b) for k in range(3)], 1))


# ---------------------------------------------------------------- the map in the unrolled plane
class Ribs:
    """the ribs' middle lines in the unrolled plane"""
    def __init__(self):
        self.B = CW.Bones(); self.kept = {}

    def rib(self, n):
        if n not in self.kept:
            Q, q, _, body = self.B.rib(n); cq = cyl(Q); tan = unit(np.gradient(cq[:, :2], axis=0)); nor = np.stack([-tan[:, 1], tan[:, 0]], 1); nor *= np.sign(nor[:, 1])[:, None]
            self.kept[n] = dict(q=q.astype(float), cq=cq, tan=tan, nor=nor, body=body, tree=cKDTree(cq[:, :2]))
        return self.kept[n]

    def to(self, n, ab):
        """(station, offset across the rib) of points"""
        f = self.rib(n); _, i = f['tree'].query(ab); d = ab - f['cq'][i, :2]; return f['q'][i] + (d * f['tan'][i]).sum(1), (d * f['nor'][i]).sum(1)

    def back(self, n, st, off):
        f = self.rib(n); val = lambda x: np.interp(st, f['q'], x)   # noqa: E731
        return np.stack([val(f['cq'][:, 0]) + off * val(f['nor'][:, 0]), val(f['cq'][:, 1]) + off * val(f['nor'][:, 1])], 1)


def notch(a):
    """a line between the atlas sheet's top slip and its second one, by arc"""
    a = np.asarray(a, float); return np.where(a < 48, 1426.5 - (a - 42) * 2.5 / 6, 1424 - 0.33 * (a - 48))


def along(poly, t):
    """points at the shares t of the way along a smooth line through poly"""
    p = np.asarray(poly, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s /= s[-1]
    return np.stack([CubicSpline(s, p[:, 0])(t), CubicSpline(s, p[:, 1])(t)], 1)


def border(F, Own, names):
    """the first rib's outer border as it is seen from outside, just above its lower edge, at four points along BORDER"""
    rib = names.index('rib_1_r'); pts = []
    for a in np.linspace(BORDER[0], BORDER[1], 4):
        col = np.where(Own[:, int(round((a - GA[0]) / STEP))] == rib)[0]
        if not len(col):
            raise SystemExit(f'the first rib is not seen from outside at arc {a:.1f}: the floor has changed, look at BORDER')
        pts.append((a, GB[col.min()] + 0.4))
    return pts


def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


class Map:
    """where a point of the atlas sheet goes in the unrolled plane: the origin edge stays, the ends of slips 2 to 4 go from their rib
    to the rib above (one thin plate spline), and the top slip is laid between its two new margins, its end along the first rib"""
    def __init__(self, c, v, f, F, Own, names, R):
        k = np.where(c[:, 0] <= 5)[0]; k = k[::max(1, len(k) // 60)]; src, dst = [c[k, :2]], [c[k, :2]]
        for n, (s0, s1, v0, v1) in ZONE.items():
            near, _ = cKDTree(R.rib(n)['body'].vertices).query(v); k = np.where(near < 3.0)[0]; k = k[::max(1, len(k) // 30)]
            st, off = R.to(n, c[k, :2]); m, z0, z1, w0, w1 = LAND[n]
            src.append(c[k, :2]); dst.append(R.back(m, z0 + (st - s0) / (s1 - s0) * (z1 - z0), w0 + (off - v0) / (v1 - v0) * (w1 - w0)))
        cells = outline(c[:, :2], f); self.A = np.arange(TOP_OLD[0], 78.01, 2.0); U, L = [], []
        for a in self.A:
            b = GB[np.where(cells[:, int(round((a - GA[0]) / STEP))])[0]]; b = b[b > notch(a)]; U.append(b.max()); L.append(b.min())
        self.U, self.L = np.array(U), np.array(L); edge = border(F, Own, names); self.up, self.low = TOP_UP + edge[-1:], TOP_LOW + edge
        for w in (0.0, 0.5, 1.0):
            src.append(np.stack([self.A, self.L + w * (self.U - self.L)], 1)); dst.append(self.top(src[-1])[0])
        self.spline = RBFInterpolator(np.concatenate(src), np.concatenate(dst), kernel='thin_plate_spline', smoothing=SMOOTH)

    def top(self, ab):
        """points of the top slip between its new margins, and how far along the slip they are (0 where it leaves the sheet, 1 at its tip)"""
        a, b = ab[:, 0], ab[:, 1]; u, l = np.interp(a, self.A, self.U), np.interp(a, self.A, self.L)
        t = np.interp(a, [TOP_OLD[0], FRAY[0], TOP_OLD[1]], [0, FRAY[1], 1])
        lo, hi = along(self.low, t), along(self.up, t); return lo + np.clip((b - l) / np.maximum(u - l, 0.5), 0, 1)[:, None] * (hi - lo), t

    def __call__(self, ab):
        """the new places, and for points of the top slip how far along it they are (0 elsewhere)"""
        out = self.spline(ab); a = ab[:, 0]; k = (a > TOP_OLD[0]) & (ab[:, 1] > notch(a)); share = np.zeros(len(ab))
        if k.any():
            laid, share[k] = self.top(ab[k]); g = smooth((a[k] - TOP_OLD[0]) / 8)[:, None]; out[k] = (1 - g) * out[k] + g * laid
        return out, share


# ---------------------------------------------------------------- the sheet
def spots(v, f, step=0.5):
    """points all over the faces, at most a step apart: places, the face of each"""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.clip(np.ceil(np.max([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1)], 0) / step), 1, 60).astype(int); P, K = [], []
    for m in np.unique(n):
        k = np.where(n == m)[0]; i, j = np.divmod(np.arange(m * m), m); keep = i + j < m; u, w = ((i[keep] + 1 / 3) / m)[None, :, None], ((j[keep] + 1 / 3) / m)[None, :, None]
        P.append((a[k][:, None] * (1 - u - w) + b[k][:, None] * u + c[k][:, None] * w).reshape(-1, 3)); K.append(np.repeat(k, keep.sum()))
    return np.concatenate(P), np.concatenate(K)


def parted(q, f, outer, gap):
    """a light model has few points and long flat faces: where its outer face would touch or cross the deep one, the points of the outer
    face move out until it stands a gap over it. The rim, where both meet, stays"""
    c = cyl(q); own = np.zeros(len(q), bool); own[f[~outer]] = True; mask = outline(c[:, :2], f)
    want = gap * np.clip(ndi.distance_transform_edt(mask) * STEP / 3, 0, 1)
    p, _ = spots(c, f[~outer]); D = np.full((len(GB), len(GA)), -np.inf); np.maximum.at(D, (np.clip(np.round((p[:, 1] - GB[0]) / STEP), 0, len(GB) - 1).astype(int), np.clip(np.round((p[:, 0] - GA[0]) / STEP), 0, len(GA) - 1).astype(int)), p[:, 2])
    for _ in range(6):
        p, k = spots(c, f[outer]); i, j = np.clip(np.round((p[:, 1] - GB[0]) / STEP), 0, len(GB) - 1).astype(int), np.clip(np.round((p[:, 0] - GA[0]) / STEP), 0, len(GA) - 1).astype(int)
        lack = np.where(want[i, j] > 0, D[i, j] + want[i, j] - p[:, 2], -np.inf); face = np.zeros(outer.sum()); np.maximum.at(face, k, lack)
        up = np.zeros(len(q)); np.maximum.at(up, f[outer].ravel(), np.repeat(face, 3)); up[own] = 0
        if up.max() < 0.05:
            break
        c[:, 2] += up
    return uncyl(c)


def surfaces(F, mask, rim=False):
    """the taut sheet inside its outline, three ways: as it is, with the floor outside the outline; the same, but outside level with the
    nearest point inside where the floor is lower (a rim over a hollow does not fall into it); and smoothed to the scale of the sheet,
    outside level with the nearest point inside (nothing beyond the rim pulls on it)"""
    T = taut(F, mask); T = level_rim(T, mask) if rim else T
    near = T[tuple(ndi.distance_transform_edt(~mask, return_distances=False, return_indices=True))]
    return np.where(mask, T, F), np.where(mask, T, np.maximum(near, F)), ndi.gaussian_filter(np.where(mask, T, near), SOFT / STEP)


def moved():
    """the new points of both sides at every level (m), and what was measured on the way"""
    S = {level: source(level) for level in LEVELS}; F, Own, names = floor(); R = Ribs()
    d = S['full']['r']; v = np.asarray(d['POSITION'], float) * 1000; f = np.asarray(d['indices']).reshape(-1, 3); c = cyl(v)
    M = Map(c, v, f, F, Own, names, R)
    _, _, S_old = surfaces(F, outline(c[:, :2], f, 1)); N_old = normals(S_old)
    new = outline(M(c[:, :2])[0], f)
    # under the first rib's border the wall of the first space begins: the top slip ends on the rib, not on that wall
    aa, bb = np.meshgrid(GA, GB); edge = np.array(border(F, Own, names)); eb = np.interp(aa, edge[:, 0], edge[:, 1])
    new &= ~((Own == names.index('muscle.external_intercostals_r')) & (aa >= BORDER[0] - 3) & (bb < eb) & (bb > eb - 5.5))
    T_new, T_rim, S_new = surfaces(F, new, True); N_new = normals(S_new)
    radial = lambda a: np.stack([-np.sin(a / R0), np.zeros_like(a), -np.cos(a / R0)], 1)   # noqa: E731

    def laid(p, nrm):
        """points of the atlas sheet (mm, right side) on the new floor, each at its old height over the smooth floor; the last part of
        the top slip in two clean layers that taper to its tip"""
        cc = cyl(p); ab, share = M(cc[:, :2]); n = vec_at(N_new, ab[:, 0], ab[:, 1])
        h = np.clip((cc[:, 2] - at(S_old, cc[:, 0], cc[:, 1])) * (vec_at(N_old, cc[:, 0], cc[:, 1]) * radial(cc[:, 0])).sum(1), *HEIGHTS)
        clean = CLEAR + (TIP[0] - (TIP[0] - TIP[1]) * smooth((share - 0.75) / 0.25)) * ((nrm * radial(cc[:, 0])).sum(1) + 1) / 2; g = smooth((share - 0.5) / 0.2)
        return uncyl(np.stack([ab[:, 0], ab[:, 1], at(S_new, ab[:, 0], ab[:, 1])], 1)) + ((1 - g) * h + g * clean)[:, None] * n, n
    # the deep face comes to lie on the taut floor: both faces move in or out, smoothly, by what the deep face has too much or too
    # little anywhere within 2.5 mm; a second, finer step lifts what is still under the floor
    facing = (np.asarray(d['NORMAL'], float) * radial(c[:, 0])).sum(1); deep = facing < -0.3

    def missing(q, width, soft):
        cq = cyl(q[deep]); return ndi.gaussian_filter(ndi.maximum_filter(spread(cq[:, :2], at(T_new, cq[:, 0], cq[:, 1]) + CLEAR - cq[:, 2]), size=int(width / STEP)), soft / STEP)

    def raised(q, n, by):
        cq = cyl(q); return q + (at(by, cq[:, 0], cq[:, 1]) / np.clip((n * radial(cq[:, 0])).sum(1), 0.5, 1))[:, None] * n
    q, n = laid(v, np.asarray(d['NORMAL'], float)); first = missing(q, 5.0, 2.0); second = np.clip(missing(raised(q, n, first), 2.0, 1.0), 0, None) * 1.3
    # where the muscles and the shoulder blade over the sheet leave it less room than it is thick, it is as thin as the room
    cq = cyl(raised(raised(q, n, first), n, second)[facing > 0.3]); thick = np.clip(spread(cq[:, :2], cq[:, 2] - at(T_rim, cq[:, 0], cq[:, 1])), 1.0, None)
    fits = np.clip((room(T_rim) - ROOM) / thick, 0, 1); thin = {k: ndi.gaussian_filter(ndi.minimum_filter(np.maximum(fits, x), size=int(10 / STEP)), 5 / STEP) for k, x in THIN.items()}      # smoothly: the outer face keeps no dents

    def lifted(p, nrm, level):
        q, n = laid(p, nrm); cq = cyl(raised(raised(q, n, first), n, second)); t = at(T_rim, cq[:, 0], cq[:, 1])
        cq[:, 2] = np.where(cq[:, 2] > t, t + (cq[:, 2] - t) * at(thin[level], cq[:, 0], cq[:, 1]), cq[:, 2]); return uncyl(cq)
    out = {}
    for level in LEVELS:
        for side in 'rl':
            flip = np.array([1, 1, 1] if side == 'r' else [-1, 1, 1]); x = S[level][side]
            p = np.asarray(x['POSITION'], float) * 1000 * flip; g = np.asarray(x['indices']).reshape(-1, 3); t = p[g]
            outer = (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * radial(cyl(t.mean(1))[:, 0])).sum(1) * flip[0] > 0
            q = lifted(p, np.asarray(x['NORMAL'], float) * flip, level); out[level, side] = (parted(q, g, outer, GAP[level]) if level in GAP else q) * flip / 1000
    q = out['full', 'r'] * 1000; cq = cyl(q[deep]); seen = {}
    seen['gap to rib'] = {n: round(float(cKDTree(R.rib(n)['body'].vertices).query(q)[0].min()), 2) for n in range(1, 6)}
    seen['moved most'] = round(float(np.linalg.norm(q - v, axis=1).max()), 1)
    seen['deep face over the floor'] = [round(float(x), 2) for x in np.percentile(cq[:, 2] - at(T_new, cq[:, 0], cq[:, 1]), [0, 1, 10, 50, 90])]
    return S, out, seen


def shade(B, P, put, level, behind=BONES_BEHIND, seed=7):
    """NORMAL, _SNORMAL, _AUX and the grey of COLOR_0 as tools/muscles/bake.py bakes them; the tendon mark in COLOR_0's alpha stays"""
    vs, fs, off = [], [], 0
    for d in P.values():
        vs.append(np.asarray(d['POSITION'], float)); fs.append(np.asarray(d['indices']).reshape(-1, 3) + off); off += len(vs[-1])
    for path in behind:
        v, fc = IX.load_scene_parts(os.path.join(ROOT, path.format(level=level))); vs.append(v); fs.append(fc + off); off += len(v)
    whole = B['make_scene'](np.concatenate(vs), np.concatenate(fs)); rng = np.random.default_rng(seed)
    for d in put.values():
        v = np.asarray(d['POSITION'], float); f = np.asarray(d['indices']).reshape(-1, 3); nv = len(v); n, va = B['vertex_normals'](v, f); rot = rng.uniform(0, 2 * np.pi, nv)
        own = B['make_scene'](v, f); fine = lambda sc, reach: B['smooth_on_mesh'](B['ao'](sc, v, n, reach, rot), f, nv)   # noqa: E731,B023
        w = fine(own, B['REACH_FINE']); x = np.minimum(fine(whole, B['REACH_FINE']), w); grey = np.round((0.2 + 0.8 * fine(own, B['REACH_COLOR']).clip(0, 1)) * 65535)
        d.update({'NORMAL': n, '_SNORMAL': B['shape_normals'](v, n, va), '_AUX': np.stack([x, np.ones(nv), np.ones(nv), w], 1).clip(0, 1),
                  'COLOR_0': np.stack([grey, grey, grey, np.asarray(d['COLOR_0'])[:, 3]], 1)})


def main():
    S, out, seen = moved()
    print('nearest point of the sheet to ribs 1 to 5, mm:', seen['gap to rib'], '| a point moves at most', seen['moved most'], 'mm | deep face over the floor, mm (least, 1 %, 10 %, half, 90 %):', seen['deep face over the floor'])
    if '--check' in sys.argv:
        bad = []
        for level in LEVELS:
            P = IX.parts_of(*IX.read_glb(os.path.join(ROOT, DIR, f'muscles_{level}.glb')))
            for s in 'rl':
                have = np.asarray(P[PART + s]['POSITION'], float)
                if have.shape != out[level, s].shape or np.abs(have - out[level, s]).max() > 2e-6:
                    bad.append(f'{level} {s}')
        print('SERRATUS POSTERIOR SUPERIOR ON RIBS 1 TO 4:', 'PASS' if not bad else 'FAIL (' + ', '.join(bad) + ': run the tool)'); sys.exit(1 if bad else 0)
    B = IX.bake_module(); box = {}
    for level in LEVELS:
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); put = {}
        for s in 'rl':
            pid = PART + s; P[pid] = put[pid] = {**S[level][s], 'POSITION': out[level, s]}
            if level == 'full':
                box[pid] = out[level, s].min(0), out[level, s].max(0)
        shade(B, P, put, level); IX.write_glb(path, j, b, put); print(level, 'written')
    mp = os.path.join(ROOT, DIR, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); r6 = lambda x: [round(float(y), 6) for y in x]   # noqa: E731
    for p in man['parts']:
        if p['id'] in box:
            lo, hi = box[p['id']]; p['bbox'] = {'min': r6(lo), 'max': r6(hi)}; p['center'] = r6((lo + hi) / 2)
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


if __name__ == '__main__':
    main()
