"""The three flat muscles of the belly wall, drawn anew (person, 2026-12-22: "The thorax region muscles look too messy can we
clean that up and remove the sheath for the rectus abdominus"). The Z-Anatomy sheets have frayed rims, run through the
lower ribs, the iliac crest and each other, and the transversus climbs 8 cm up inside the rib cage, through the diaphragm.
Here each keeps its outline and its bulk where the textbook has them, and

  external oblique       lies on the outside of ribs 5 to 12, one slip from each, over the internal oblique, and ends on
                         the outer lip of the iliac crest and the inguinal ligament (VTT p. 61)
  internal oblique       ends at the lower borders of the lowest ribs and the costal margin, and in the middle of the iliac
                         crest (VTT p. 62)
  transversus abdominis  comes from the inside of cartilages 7 to 12, where the diaphragm begins, and from the inner lip of the
                         iliac crest; the innermost and thinnest of the three (VTT p. 62; Gray)

In front all three stop at the lateral edge of the rectus abdominis (the linea semilunaris): the aponeuroses that make the
rectus sheath are not drawn. The lowest fibres of the internal oblique and the transversus go down behind the spermatic cord to
the pubic crest and the pecten pubis, the conjoint tendon (VTT p. 62: "liềm bẹn hay gân kết hợp").

Method: everything is unrolled round the middle axis of the body, so that a sheet is an outline in a plane (u: the way round
from the front, y: the height) and the radius of its two faces there. It starts from the sheets of the source build (git
SOURCE), so it can run again at any time. The left side is the right one mirrored.

    /tmp/v/bin/python -I tools/trunk_muscles/belly_wall.py"""
import io, json, os, subprocess, sys, tempfile
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, maximum_filter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402
import chest_wall as CW     # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'tendons'))
import manual               # noqa: E402
import apply                # noqa: E402
from chest_wall import at, on_grid, unit  # noqa: E402

SOURCE = '8f24391'
R0, ZC = 115.0, -5.0                     # unrolled round x = 0, z = ZC (mm); u = the angle from the front (radians) x R0
LO, HI = np.array([0.0, 830.0]), np.array([330.0, 1330.0])
STEP, FINE = 3.0, 0.5                    # mm: the grids of the radii and of the outlines
US, YS = np.arange(LO[0], HI[0] + STEP, STEP), np.arange(LO[1], HI[1] + STEP, STEP)
FLAT = ('external_oblique', 'internal_oblique', 'transversus_abdominis')
CELL = {'full': 6.0, 'medium': 11.0, 'low': 20.0}            # mm between two points of a sheet
LIFT = {'full': 0.0, 'medium': 0.4, 'low': 1.2}              # mm more room to the bones, whose light models are coarser
HALF = {'external_oblique': 2.3, 'internal_oblique': 2.3, 'transversus_abdominis': 1.7}       # half the thickness of the flesh, mm
THIN = 0.7                                                   # and of the aponeurosis


# ---------------------------------------------------------------- round the body's axis
def unroll(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2] - ZC; return np.stack([np.arctan2(-x, z) * R0, y], -1), np.hypot(x, z)


def roll(q, r):
    a = q[..., 0] / R0; return np.stack([-r * np.sin(a), q[..., 1], ZC + r * np.cos(a)], -1)


def ways(q):
    a = q[..., 0] / R0; return np.stack([-np.sin(a), np.zeros_like(a), np.cos(a)], -1)


def picture():
    size = tuple(int(round((b - a) / FINE)) + 1 for a, b in zip(LO, HI)); im = Image.new('1', size); return im, ImageDraw.Draw(im)


def signed(im):
    """signed distance (mm, inside < 0) to the rim of what is drawn in a picture"""
    m = np.array(im).T; return (distance_transform_edt(~m) - distance_transform_edt(m)) * FINE


def drawn(*shapes):
    """signed distance to the union of unrolled parts (V, F) and polygons (n, 2) of the plane"""
    im, d = picture(); px = lambda t: [tuple(p) for p in (np.asarray(t) - LO) / FINE]   # noqa: E731
    for s in shapes:
        if isinstance(s, tuple):
            t = unroll(s[0])[0][s[1]]
            for a in t[np.ptp(t[:, :, 0], axis=1) < 200]:
                d.polygon(px(a), fill=1, outline=1)
        else:
            d.polygon(px(s), fill=1, outline=1)
    return signed(im)


def radii(V, F):
    """the radius of the outer and of the inner face of a part at every point of the grid (nan: not there)"""
    T = V[F]; lo, hi = T[:, :, 1].min(1), T[:, :, 1].max(1); out, inn = np.full((2, len(US), len(YS)), np.nan)
    for j, y in enumerate(YS):
        S = T[(lo <= y) & (hi >= y)] - np.array([0, y, ZC])
        if not len(S):
            continue
        A, e1, e2 = S[:, 0], S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]; n = np.cross(e1, e2)
        for i, d in enumerate(ways(np.stack([US, np.full(len(US), y)], 1))):
            h = np.cross(d, e2); D = np.einsum('ij,ij->i', e1, h); ok = np.abs(D) > 1e-9; f = np.where(ok, 1 / np.where(ok, D, 1), 0); u = -f * np.einsum('ij,ij->i', A, h); c = np.cross(-A, e1)
            v = f * (c @ d); t = f * np.einsum('ij,ij->i', e2, c); k = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)
            if k.any():
                out[i, j], inn[i, j] = t[k].max(), t[k].min()
    return out, inn


# ---------------------------------------------------------------- what the sheets are measured on
def read(path):
    return IX.parts_of(*IX.read_glb(os.path.join(ROOT, path)))


def source(level='full'):
    """the parts of the trunk's muscles as the source build left them"""
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:models/thorax_muscles/muscles_{level}.glb'], check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(raw); f.flush(); return IX.parts_of(*IX.read_glb(f.name))


def solid(*parts):
    """(points in mm, triangles) of one or several parts together"""
    V, F, n = [], [], 0
    for d in parts:
        V.append(np.asarray(d['POSITION'], float) * 1000); F.append(np.asarray(d['indices']).reshape(-1, 3) + n); n += len(V[-1])
    return np.concatenate(V), np.concatenate(F)


class Body:
    """the parts round the sheets, on the grids: outlines (signed distance) and radii"""
    def __init__(self):
        P = self.muscles = source(); T = read('models/thorax/thorax_full.glb'); hip = read('models/pelvis/pelvis_full.glb')['hip_bone_r']
        ribs = solid(*[T[k] for n in range(5, 13) for k in (f'rib_{n}_r', f'cartilage.costal_{n}_r') if k in T]); hip = solid(hip)
        soften = lambda d: gaussian_filter(d, 1.5 / FINE)   # noqa: E731
        self.ribs, self.hip = soften(drawn(ribs)), soften(drawn(hip)); (self.rib_out, self.rib_in), (self.hip_out, self.hip_in) = radii(*ribs), radii(*hip)
        self.cord = radii(*solid(P['muscle.cremaster_r'])); self.sheet = {n: solid(P[f'muscle.{n}_r']) for n in FLAT}
        v = solid(P['muscle.rectus_abdominis_r'])[0]; ys = np.arange(v[:, 1].min(), v[:, 1].max(), 2.0)
        self.rectus = ys, gaussian_filter1d(np.array([np.abs(v[np.abs(v[:, 1] - y) < 3, 0]).max() for y in ys]), 4, mode='nearest')     # |x| of its lateral edge
        # the radius of its front, its middle and its back beside that edge, where the three sheets end
        o, i = radii(*solid(P['muscle.rectus_abdominis_r'])); lat = np.interp(YS, *self.rectus) - 3; f, b = (np.array([a[int(np.nanargmin(np.abs(a[:, j] * np.sin(US / R0) - lat[j]))), j] if np.isfinite(a[:, j]).any() else np.nan for j in range(len(YS))]) for a in (o, i))
        ok = np.isfinite(f); f, b = (gaussian_filter1d(np.interp(YS, YS[ok], a[ok]), 3, mode='nearest') for a in (f, b)); self.edge = f + THIN + 0.3, (f + b) / 2, b - THIN - 0.3


# ---------------------------------------------------------------- the outlines
def outlines(B):
    """signed distance to the rim of each sheet (u, y), without its front end beside the rectus"""
    src = {n: B.sheet[n] for n in FLAT}; round_off = lambda d, mm: gaussian_filter(d, mm / FINE)   # noqa: E731
    crest = [(124, 941), (131, 958), (143, 975), (160, 992), (180, 1006), (200, 1013), (219, 1014)]; below = [(219, 1000), (200, 1000), (180, 994), (160, 980), (146, 963), (133, 949)]
    over = np.where(np.indices(B.hip.shape)[0] * FINE > 72, 1.0 - drawn(solid(B.muscles['muscle.cremaster_r'])), -99.0)       # (> 0 at the spermatic cord: the lowest fibres arch over it)
    out = {}
    # external oblique: the source's slips, and one for rib 11 and the end of the one for rib 5, which fell short of their ribs
    d = round_off(drawn(src['external_oblique'], crest + below, [(112, 1255), (128, 1271), (161, 1289), (150, 1262)], [(214, 1112), (236, 1115), (228, 1086)]), 2.5)
    out['external_oblique'] = round_off(np.maximum(d, -3.5 - B.hip), 2.5)
    # internal oblique: up to the costal margin and the lower borders of the lowest ribs, down to the middle of the crest
    margin = [(60, 1148), (78, 1125), (92, 1106), (112, 1086), (138, 1072), (160, 1080), (170, 1076), (180, 1066), (203, 1086), (226, 1063), (241, 1080)]
    d = drawn(src['internal_oblique'], margin + [(241, 1050), (160, 1040), (80, 1060)], crest + [(241, 1008), (241, 995)] + below[1:], [(50, 884), (73, 884), (70, 870), (68, 858), (67, 850), (52, 848)])
    d = round_off(np.maximum(d, drawn(margin + [(241, 990), (241, 830), (0, 830), (0, 1148)])), 4)
    out['internal_oblique'] = round_off(np.max([d, -1.5 - B.ribs, -1.5 - B.hip, over], axis=0), 1.5)
    # transversus: from the inside of the costal margin; behind it reaches the lumbar fascia beside quadratus lumborum
    margin = [(60, 1156), (75, 1142), (89, 1108), (110, 1084), (136, 1072), (158, 1080), (170, 1068), (181, 1071), (206, 1062), (231, 1066), (246, 1081), (258, 1092)]
    d = drawn(src['transversus_abdominis'], crest + [(241, 1008), (262, 992), (262, 982), (241, 992)] + below[1:], [(50, 886), (73, 886), (71, 873), (74, 864), (88, 860), (92, 850), (52, 846)])
    d = round_off(np.maximum(d, drawn(margin + [(262, 990), (262, 830), (0, 830), (0, 1156)])), 4)
    out['transversus_abdominis'] = round_off(np.max([d, np.where(np.indices(B.hip.shape)[0] * FINE < 110, -1.5, -4.0) - B.hip, over], axis=0), 1.5)
    return out


# ---------------------------------------------------------------- the radii
def spread(A, ok, sigma=1.5):
    """a map that is known where ok: smoothed there, and carried on evenly to everywhere else"""
    out = np.full(A.shape, np.nan)
    for s in (sigma, 3, 6, 12, 25, 60):
        w, v = (gaussian_filter(x, s, mode='nearest') for x in (ok.astype(float), np.where(ok, A, 0.0))); k = np.isnan(out) & (w > (0.25 if s == sigma else 0.02)); out[k] = v[k] / w[k]
    return gaussian_filter(out, 0.8, mode='nearest')


def taut(base, floor, pull=0.03, rounds=500):
    """a smooth skin that follows `base` and is nowhere below `floor` (nan: no floor there)"""
    floor = np.where(np.isfinite(floor), floor, -1e6); h = np.maximum(base, floor)
    for _ in range(rounds):
        a = np.pad(h, 1, mode='edge'); h = np.maximum((1 - pull) * (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 4 + pull * base, floor)
    return h


def fleshy(P):
    """0 on the aponeurosis, 1 on the flesh (tools/tendons/manual.py draws the same border: the midclavicular line, and all of it
    below the anterior superior iliac spine)"""
    ax, y = np.abs(P[..., 0]), P[..., 1]; X = 90 + 34 * np.clip((1030 - y) / 80, 0, 1) ** 2; return np.clip(0.5 + np.minimum(ax - X, y - 950) / 40, 0, 1)


class Sheets:
    """the three sheets for one level of detail: outline and the radius of the inner and the outer face"""
    def __init__(self, B, rims, lift, cell):
        g = self.g = np.stack(np.meshgrid(US, YS, indexing='ij'), -1); q = g.reshape(-1, 2); on = lambda d: on_grid(d, LO, FINE, q).reshape(g.shape[:2])   # noqa: E731
        self.B, self.rims = B, rims; rim = {n: on(rims[n]) for n in FLAT}; mid = {}
        for n in FLAT:
            o, i = radii(*B.sheet[n]); mid[n] = spread((o + i) / 2, np.isfinite(o) & (on(drawn(B.sheet[n])) < -1.0))
        for n, more in (('transversus_abdominis', 0.0), ('internal_oblique', 1.6)):
            mid[n] = self.groin(mid[n], more)
        for n, k in ((FLAT[0], 0), (FLAT[1], 1), (FLAT[2], 2)):
            mid[n] = self.beside(mid[n], B.edge[k])
        wide = lambda a: maximum_filter(np.where(np.isfinite(a), a, -1e6), 2 * int(round(cell / 2.5 / STEP)) + 1)        # noqa: E731  (a bone as wide as the triangles over it)
        cord = np.where((US[:, None] < 78) & (YS[None] < 882), B.cord[1], np.nan)          # (the conjoint tendon lies behind the spermatic cord)
        for n, room in ((FLAT[1], 0.4 + THIN), (FLAT[2], 0.8 + 3 * THIN)):
            mid[n] = -taut(-mid[n], room - cord, 0.2)
        self.inn, self.out = {}, {}; half = {n: THIN + (HALF[n] - THIN) * fleshy(roll(g, mid[n])) for n in FLAT}; self.half = half
        t, i, e = 'transversus_abdominis', 'internal_oblique', 'external_oblique'; near = lambda n, a: np.where(rim[n] < 4, a, np.nan)   # noqa: E731
        self.out[t] = -taut(-(mid[t] + half[t]), wide(-np.fmin(B.rib_in, np.where(US[:, None] > 118, B.hip_in, np.nan))) + 0.3 + lift); self.inn[t] = self.out[t] - 2 * half[t]
        self.inn[i] = taut(mid[i] - half[i], near(t, self.out[t] + 0.4)); self.out[i] = self.inn[i] + 2 * half[i]
        self.inn[e] = taut(mid[e] - half[e], np.fmax(wide(np.fmax(B.rib_out, B.hip_out)) + 0.25 + lift, near(i, self.out[i] + 0.5))); self.out[e] = self.inn[e] + 2 * half[e]

    def groin(self, mid, more):
        """near the pubic bone the sheet turns in, behind the spermatic cord, onto the pubic crest and the pecten"""
        B, y, rows = self.B, self.g[..., 1], []
        for i in np.where((US >= 45) & (US <= 110))[0]:         # (the top of the bone at every u, and its middle there)
            j = np.where(np.isfinite(B.hip_out[i]))[0].max(); rows.append((US[i], YS[j], (B.hip_out[i, j] + B.hip_in[i, j]) / 2))
        u, top, r = np.array(rows).T; top, r = np.interp(US, u, top)[:, None], np.interp(US, u, r)[:, None]
        w = np.clip((y - top) / 26.0, 0, 1); w = np.maximum(w * w * (3 - 2 * w), np.clip((US - 100) / 15, 0, 1)[:, None])
        return gaussian_filter((r + more) * (1 - w) + mid * w, 0.7, mode='nearest')

    def beside(self, mid, edge):
        """the last 26 mm in front turn to the side of the rectus (edge: the radius there at every height), into the groove beside it"""
        ys, lat = self.B.rectus; ax = mid * np.sin(self.g[..., 0] / R0); d = np.where(self.g[..., 0] < 150, ax - np.interp(YS, ys, lat)[None], 99.0); k = np.argmin(np.abs(d), 0); now = mid[k, np.arange(len(YS))]
        w = 1 - np.clip(d / 26.0, 0, 1); w = w * w * (3 - 2 * w) * np.clip((YS - 885) / 25, 0, 1)[None]; return mid + (gaussian_filter1d(edge - now, 3, mode='nearest')[None]) * w

    def phi(self, n, q):
        """< 0 on the sheet"""
        a, r = on_grid(self.rims[n], LO, FINE, q), on_grid(self.inn[n], LO, STEP, q) + 1; ys, lat = self.B.rectus; return -CW.merged([-a, r * np.sin(q[:, 0] / R0) - np.interp(q[:, 1], ys, lat) + 0.8], 2.0)

    def mesh(self, n, cell):
        q, T, rim = CW.cut_out(lambda p: self.phi(n, p), LO + [40, 0], HI, cell); T = T[~rim[T].all(1)]        # (a corner with no point inside has no thickness)
        inn, out = (on_grid(a, LO, STEP, q) for a in (self.inn[n], self.out[n]))
        half = (out - inn) / 2 * np.sqrt(np.clip(-self.phi(n, q) / 5.0, 0, 1)); half[rim] = 0; return CW.pillow(roll(q, inn + half), ways(q), T, rim, half)


# ---------------------------------------------------------------- the rectus: its slips to the ribs and its pale bands
def split(d, g, near):
    """a part with its triangles split along g = 0 (g: mm, one value per point; a point within `near` of the line counts as on it):
    the part, and g at each of its points"""
    g = np.where(np.abs(g) < near, 0.0, g); s = np.sign(g).astype(int); n = len(g); made, share, out = {}, [], []

    def between(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            made[key] = n + len(made); share.append(g[key[0]] / (g[key[0]] - g[key[1]]))
        return made[key]
    for t in np.asarray(d['indices']).reshape(-1, 3).tolist():
        if min(s[k] for k in t) * max(s[k] for k in t) >= 0:
            out.append(t); continue
        over, under = [], []
        for a, b in zip(t, t[1:] + t[:1]):
            over += [a] if s[a] >= 0 else []; under += [a] if s[a] <= 0 else []
            if s[a] * s[b] < 0:
                m = between(a, b); over.append(m); under.append(m)
        out += [[q[0], q[i], q[i + 1]] for q in (over, under) for i in range(1, len(q) - 1)]
    pair, w = np.array(list(made) or np.zeros((0, 2)), int), np.array(share); new = {'indices': np.array(out)}
    for k, v in d.items():
        if k != 'indices':
            v = np.asarray(v, float); u = w[:, None]; v = np.concatenate([v, v[pair[:, 0]] * (1 - u) + v[pair[:, 1]] * u]) if len(pair) else v
            new[k] = unit(v) if 'NORMAL' in k else v
    return new, np.concatenate([g, np.zeros(len(pair))])


def finer(d, zone, length):
    """a part whose edges inside the zone (a test of points, mm) are halved until none is longer than length; no cracks"""
    d = dict(d)
    while True:
        P, F = d['POSITION'], d['indices']; e = np.sort(np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2), 1); E, at_ = np.unique(e, axis=0, return_inverse=True); at_ = at_.reshape(-1, 3)
        long = (np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) > length) & zone((P[E[:, 0]] + P[E[:, 1]]) / 2)
        if not long.any():
            return d
        new = np.where(long, len(P) + np.cumsum(long) - 1, -1)[at_]; out = []
        for t, m in zip(F.tolist(), new.tolist()):
            n = sum(k >= 0 for k in m)
            while n and (m[0] < 0 or (n == 2 and m[1] < 0)):          # (turned until its halved edges come first)
                t, m = t[1:] + t[:1], m[1:] + m[:1]
            (a, b, c), (ab, bc, ca) = t, m
            out += [[t], [[a, ab, c], [ab, b, c]], [[ab, b, bc], [a, ab, bc], [a, bc, c]], [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]][n]
        half = E[long]; d = {k: (np.array(out) if k == 'indices' else np.concatenate([v, (v[half[:, 0]] + v[half[:, 1]]) / 2])) for k, v in d.items()}
        d['NORMAL'] = unit(d['NORMAL'])


def used_only(d):
    """points, triangles and normals without the points that nothing uses"""
    used = np.unique(d['indices']); to = np.full(len(d['POSITION']), -1); to[used] = np.arange(len(used)); return d['POSITION'][used], to[d['indices']], d['NORMAL'][used]


def part_of(level, pid):
    """a part of the source build: points in mm, shape normals, triangles"""
    d = source(level)[pid]; return {'POSITION': np.asarray(d['POSITION'], float) * 1000, 'NORMAL': np.asarray(d['_SNORMAL'], float), 'indices': np.asarray(d['indices']).reshape(-1, 3)}


class Rectus:
    """the rectus of the source build with its three slips to cartilages 5 to 7 rounded off and laid flat onto them, and the edges of
    its mesh along its tendinous intersections (tools/tendons/manual.py)"""
    TOP = 1200.0
    NEAR = {'full': 0.6, 'medium': 1.0, 'low': 1.6}

    def __init__(self, B, W):
        # the outline of the three slips (x to the right of the body), 2 to 3 mm inside the blunt ends of the source's
        slips = [(81.5, 1236), (79, 1244), (73, 1248.5), (62, 1250.5), (52, 1254), (47, 1251.5), (44.8, 1242), (43, 1228), (41.2, 1221), (39.4, 1227), (37, 1233), (32, 1237.5), (25, 1242.5),
                 (21, 1241), (19.2, 1235.5), (17.7, 1230.5), (15.8, 1233), (12, 1235), (8.5, 1233.5), (6.8, 1228)]
        self.rim = gaussian_filter(drawn(np.array([(81.5, 1100)] + slips + [(6.5, 1100)])), 1.5 / FINE)
        x, y = np.arange(0, 94, 2.0), np.arange(1190, 1280, 2.0); self.lo = np.array([0.0, 1190.0]); P = np.stack([*np.meshgrid(-x, y, indexing='ij'), np.zeros((len(x), len(y)))], -1)
        things = [W.bones.mesh(k) for k in ('sternum_body', 'xiphoid_process')] + [W.bones.rib(n)[3] for n in range(4, 9)]
        self.floor = CW.membrane(CW.seen_from(things, P, np.array([0, 0, 1.0]), 160.0), 0.0)

    def part(self, level):
        """points (mm), triangles and shape normals of the right one on one level; it is not closed at its three upper ends, which lie on
        the cartilages"""
        d = finer(part_of(level, 'muscle.rectus_abdominis_r'), lambda p: p[:, 1] > self.TOP - 5, {'full': 5.0, 'medium': 7.0, 'low': 13.0}[level])
        flat = lambda: d['POSITION'][:, :2] * [-1, 1]; rim = lambda: on_grid(self.rim, LO, FINE, flat())   # noqa: E731
        d, g = split(d, np.minimum(rim(), d['POSITION'][:, 1] - self.TOP), 0.2); d['indices'] = d['indices'][g[d['indices']].mean(1) < 0]
        P = d['POSITION']; depth = -rim(); w = np.clip(np.maximum((depth - 2) / 16, (self.TOP + 12 - P[:, 1]) / 12), 0, 1); w = w * w * (3 - 2 * w)      # (0 at the rim of a slip, 1 where nothing changes)
        floor = on_grid(self.floor, self.lo, 2.0, flat()); front = floor + 0.3 + 1.3 * LIFT[level] + 4.2 * np.sqrt(np.clip(depth / 16, 0, 1))
        fore = d['NORMAL'][:, 2] > 0; z = np.where(fore, front * (1 - w) + np.maximum(P[:, 2], front) * w, np.minimum(P[:, 2], floor - 0.3)); P[:, 2] = np.where(w < 1, z, P[:, 2])
        F = d['indices']; F = F[fore[F].all(1)]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); n = np.maximum(np.bincount(e[:, 0], minlength=len(P)), 1); even = np.clip((P[:, 1] - 1176) / 20, 0, 1) * np.clip(depth / 6, 0, 1) * 0.6
        for _ in range({'full': 14, 'medium': 5, 'low': 2}[level]):       # (the dents that the ribs leave in its front go)
            P[:, 2] += even * (np.bincount(e[:, 0], P[e[:, 1], 2], len(P)) / n - P[:, 2]) * (n > 1)
        n = trimesh.Trimesh(P, d['indices'], process=False).vertex_normals; own = np.maximum(1 - w, np.clip((P[:, 1] - 1176) / 20, 0, 1))[:, None]; d['NORMAL'] = unit(d['NORMAL'] * (1 - own) + n * own)
        band = lambda k: manual.rectus_band(d['POSITION'] / 1000, k)   # noqa: E731
        for k in range(3):
            for edge in (0.0, 1.0, -1.0):
                d, _ = split(d, band(k) - edge * manual.RECTUS_HALF, self.NEAR[level])
        d, _ = split(d, manual.rectus_low(d['POSITION'] / 1000), self.NEAR[level])
        for k in (0, 1):                       # (a line between two bands: no triangle reaches from one to the other)
            d, _ = split(d, band(k) + band(k + 1), 3.0)
        return used_only(d)


# ---------------------------------------------------------------- small parts of the same wall
def pyramidalis(abs_, level):
    """a flat triangle on the front of the rectus, from the front of the pubis to the linea alba (the outline and the bulk of the
    source's, whose lower end was frayed and full of holes)"""
    if not hasattr(abs_, 'groin'):
        x, y = np.arange(-40, 2.0, 1.5), np.arange(836, 940, 1.5); V, F, _ = abs_.part('full'); hip = trimesh.Trimesh(*solid(read('models/pelvis/pelvis_full.glb')['hip_bone_r']), process=False)
        P = np.stack([*np.meshgrid(x, y, indexing='ij'), np.zeros((len(x), len(y)))], -1); abs_.groin = CW.membrane(CW.seen_from([trimesh.Trimesh(V, F, process=False), hip], P, np.array([0, 0, 1.0]), 120.0), 0.2)
        abs_.leaf = gaussian_filter(drawn(np.array([(3.2, 926), (8, 917), (13, 906), (19, 892), (24.5, 877), (29, 862), (31, 851), (24, 849.5), (5, 849.5), (3.2, 853)])), 1.6 / FINE)
    lo = np.array([-40, 836.0]); z = lambda q: on_grid(abs_.groin, lo, 1.5, q) + LIFT[level]; phi = lambda q: on_grid(abs_.leaf, LO, FINE, np.stack([-q[:, 0], q[:, 1]], 1)); e = 1.0   # noqa: E731
    q, T, rim = CW.cut_out(phi, np.array([-36.0, 845.0]), np.array([0.0, 930.0]), {'full': 3.0, 'medium': 5.0, 'low': 8.0}[level]); T = T[~rim[T].all(1)]; half = 2.4 * np.sqrt(np.clip(-phi(q) / 9, 0, 1)); half[rim] = 0
    way = unit(np.stack([(z(q - [e, 0]) - z(q + [e, 0])) / (2 * e), (z(q - [0, e]) - z(q + [0, e])) / (2 * e), np.ones(len(q))], 1)); return CW.pillow(np.concatenate([q, z(q)[:, None]], 1) + way * half[:, None], way, T, rim, half)


def inguinal_ligament(B, level):
    """a smooth cord from the anterior superior iliac spine to the pubic tubercle along the middle of the source's, whose upper end
    was frayed"""
    V, F = solid(B.muscles['muscle.inguinal_ligament_r']); a, b = np.array([-121.0, 945, 54]), np.array([-22.0, 843, 50]); e = unit(b - a); s = (V - a) @ e; T = V[F]; mid = []
    for c in np.arange(-3.0, 144.0, 1.0):                  # (the middle of its cut at every mm)
        h = s[F] - c; k = np.ptp(np.sign(h), axis=1) > 1; t, h = T[k], h[k]; on = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            m = h[:, i] * h[:, j] < 0; w = (h[m, i] / (h[m, i] - h[m, j]))[:, None]; on.append(t[m, i] * (1 - w) + t[m, j] * w)
        mid.append(np.concatenate(on).mean(0))
    mid = CW.soft(np.array(mid), 8); n, k = {'full': (30, 12), 'medium': (16, 8), 'low': (8, 6)}[level]; x = np.linspace(0, len(mid) - 1, n + 1); P = at(mid, np.arange(len(mid)), x); t = unit(np.gradient(P, axis=0))
    u = np.array([0.71, 0.69, -0.1]); u = unit(u - t * (t @ u)[:, None]); v = np.cross(t, u); g = np.linspace(0, 2 * np.pi, k, endpoint=False); thin = np.sqrt(np.clip(np.minimum(x / 14 + 0.12, (len(mid) - 1 - x) / 5 + 0.2), 0, 1))[:, None, None]
    R = P[:, None] + thin * (3.7 * np.cos(g)[None, :, None] * u[:, None] + 2.8 * np.sin(g)[None, :, None] * v[:, None]); N = unit(np.cos(g)[None, :, None] / 3.7 * u[:, None] + np.sin(g)[None, :, None] / 2.8 * v[:, None])
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing='ij'); q = i * k + j; r = i * k + (j + 1) % k; F = np.concatenate([np.stack([q, r, r + k], -1).reshape(-1, 3), np.stack([q, r + k, q + k], -1).reshape(-1, 3)])
    cap = np.array([[0, c + 1, c] for c in range(1, k - 1)]); F = np.concatenate([F, cap, cap[:, ::-1] + n * k]); V = R.reshape(-1, 3)
    return V, F if trimesh.Trimesh(V, F, process=False).volume > 0 else F[:, ::-1], N.reshape(-1, 3)


def along_the_tendon(pid, inside, level):
    """a part of the source build with the edges of its mesh along the border of its tendon; inside: how deep in it points lie, mm"""
    d = part_of(level, pid); d, _ = split(d, inside(d['POSITION'] / 1000), {'full': 0.5, 'medium': 0.8, 'low': 1.2}[level]); return used_only(d)


class Wall:
    """the inside of the chest wall and of the transversus, which the diaphragm lines: the radius of its inner face (nan: nothing there)"""
    def __init__(self, W, S):
        sheets = [CW.sheet(W.space(n), layer, 'full')[:2] for n in range(6, 12) for layer in ('external', 'internal', 'innermost') if n in CW.SPACES[layer]] + [CW.sheet(W.space(5), 'internal', 'full')[:2]]
        n = np.cumsum([0] + [len(v) for v, _ in sheets]); a = radii(np.concatenate([v for v, _ in sheets]), np.concatenate([f + k for (_, f), k in zip(sheets, n)]))[1]; t = 'transversus_abdominis'
        rim = on_grid(S.rims[t], LO, FINE, S.g.reshape(-1, 2)).reshape(a.shape); a = np.fmin(np.fmin(a, S.B.rib_in), np.where(rim < 1, S.inn[t], np.nan)); self.inn = -maximum_filter(np.where(np.isfinite(a), -a, -1e6), 3)

    def lined(self, V, F, room):
        """the diaphragm drawn in wherever it runs into that wall, evenly, both its faces by the same way; each side by itself"""
        V = V.copy()
        for side in (1, -1):
            P = V * [side, 1, 1]; out = radii(P, F)[0]; need = out - (self.inn - 0.4 - room); need = np.where(np.isfinite(need) & (need > 0) & (need < 15) & (YS[None] < 1240), need, 0.0); way = taut(np.zeros_like(need), need, 0.02) * np.clip(US / 15, 0, 1)[:, None] * np.clip((315 - US) / 15, 0, 1)[:, None]
            q, r = unroll(P); k = P[:, 0] < 0; o = on_grid(np.where(np.isfinite(out), out, 0.0), LO, STEP, q); near = np.where(o > 60, np.clip((r - o + 22) / 10, 0, 1), 1.0); w = on_grid(way, LO, STEP, q) * near * k
            V = V - ways(q) * [side, 1, 1] * w[:, None]
        return V


# ---------------------------------------------------------------- into the model files
def main():
    B = Body(); rims = outlines(B); S = {level: Sheets(B, rims, LIFT[level], CELL[level]) for level in CW.LEVELS}; W = CW.Wall(); abs_ = Rectus(B, W); border = apply.even('muscle.diaphragm', manual.EVEN['muscle.diaphragm']); wall = Wall(W, S['full'])

    def diaphragm(level):
        V, F, N = along_the_tendon('muscle.diaphragm', lambda p: border(p) * 1000, level); return wall.lined(V, F, LIFT[level]), F, N
    make = {**{n: (lambda level, n=n: S[level].mesh(n, CELL[level])) for n in FLAT}, 'rectus_abdominis': abs_.part, 'pyramidalis': lambda level: pyramidalis(abs_, level), 'inguinal_ligament': lambda level: inguinal_ligament(B, level),
            'quadratus_lumborum': lambda level: along_the_tendon('muscle.quadratus_lumborum_r', manual.quadratus_distance, level), 'diaphragm': diaphragm}
    by = {**{n: 'Z-Anatomy sheet with a clean rim, laid over the app\'s bones' for n in FLAT}, **{n: 'drawn anew on the outline of the Z-Anatomy part' for n in ('pyramidalis', 'inguinal_ligament')}}
    CW.write(lambda name, level: [make[name](level)], [n for n in make if len(sys.argv) < 2 or n in sys.argv[1:]], lambda name: by.get(name) and by[name] + ' (tools/trunk_muscles/belly_wall.py)')


if __name__ == '__main__':
    main()
