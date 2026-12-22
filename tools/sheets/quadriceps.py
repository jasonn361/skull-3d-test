"""The quadriceps tendon, and the lower ends of the four muscles that end in it (right side).

gân cơ tứ đầu đùi / quadriceps tendon (VTT p. 115, figure; p. 116, text: one common tendon to the kneecap that can be
divided into three layers). The sources of every line on its card are in sheet_parts.py; the measures used here:
    layers      superficial: rectus femoris; middle: vastus medialis and lateralis; deep: vastus intermedius (VTT p. 116; Grob
                2016; Waligora 2009)
    where       the superficial layer on the front edge of the base and on the upper part of the front surface; the middle one
                2.6 mm, the deep one 8.7 mm behind the front edge (Waligora 2009; Iriuchishima 2021, PMC8445542); vastus medialis
                along the medial border to the middle of the kneecap (46 % of it, 51 to 52 %, 17.6 mm: three series), vastus
                lateralis at the superolateral corner (Waligora 2009; Grob 2016)
    size        at the kneecap about as wide as its base, 35 mm wide at 20 mm above it, 25 at 40, 22 at 50; 7 to 8.5 mm thick

The source model has no such tendon: there the lower ends of all four muscles run on behind the kneecap, between it and the
femur, down to the tibia. Here each muscle is cut off where the common tendon begins (CUT) and its end is laid against the
tendon; what lay inside the joint capsule is brought out in front of it. The patellar ligament (a part of the ligament
layer) goes on from the kneecap to the tibia.

Places at the knee are told by the angle round a line through the lower femur (0 = front, + = medial), the height y and the
distance from that line."""
import os

import manifold3d
import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_dilation

from sheath_window import split
from wrap import MM, grid_normals, mesh, onto, ramp, shell, unit

KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quadriceps.npz')
TENDON = 'muscle.quadriceps_tendon_r'
RECTUS, LATERAL, MEDIAL, INTERMEDIUS = HEADS = tuple('muscle.%s_r' % n for n in ('rectus_femoris', 'vastus_lateralis', 'vastus_medialis', 'vastus_intermedius'))
KNEECAP, CAPSULE = 'patella_r', 'lig.knee_capsule_r'
JOINT = ('femur_r', CAPSULE, 'lig.medial_patellar_retinaculum_r', 'lig.lateral_patellar_retinaculum_r')
AXIS = np.array([-.087, -.010])                 # x, z of the line that the angles are counted round
ANGLES, HEIGHTS = np.radians(np.arange(-116, 97, 2.)), np.arange(.430, .5605, 1 * MM)

# the middle layer, strand by strand from the medial border over the base to the superolateral corner: where it meets the kneecap (x, y, z) and where it leaves its muscle (angle, y)
ENDS = np.array([[-63.2, 448.4, 10.5], [-64.0, 450.6, 10.8], [-65.8, 453.0, 11.0], [-68.8, 455.4, 11.6], [-74.0, 458.0, 12.0], [-80.0, 460.2, 12.0], [-87.0, 462.2, 12.0], [-93.0, 463.0, 12.0], [-97.3, 461.6, 11.8], [-100.8, 458.6, 11.5], [-103.6, 454.4, 11.0], [-105.3, 449.8, 10.2]]) * MM
TIP = np.array([[-61.9, 452.2, 6.6], [-62.4, 448.2, 10.6]]) * MM      # the lowest flesh of the vastus medialis: where the cut leaves it, and where it belongs, at the border of the kneecap
STARTS = np.array([[64, 456.5], [61, 460.0], [56, 464.5], [49, 470.0], [38, 479.0], [15, 497.0], [-1, 534.0], [-14, 525.0], [-31, 501.0], [-47, 481.0], [-64, 471.0], [-82, 469.5]]) * [np.pi / 180, MM]
# the deep layer's end on the back of the base, from medial to lateral
BACK = np.array([[-72.0, 456.6, 8.0], [-76.0, 459.4, 8.0], [-80.0, 462.0, 8.4], [-84.0, 463.8, 8.8], [-88.0, 464.3, 9.4], [-92.0, 463.6, 10.8], [-96.0, 461.8, 11.9], [-99.0, 459.2, 11.6]]) * MM
# both edges of the superficial layer: height, x of the medial and of the lateral one
EDGES = np.array([[450, -72, -101.8], [456, -72, -102], [460, -72.2, -102.6], [464, -72.6, -102.9], [468, -73.2, -102.8], [472, -74.2, -102.5], [478, -76.4, -101.8], [485, -78.3, -101.4], [495, -79.8, -101.6], [505, -80.6, -103.2], [512, -80.8, -104.0], [520, -81.0, -105.3], [528, -81.2, -106.5], [536, -82.0, -107.8], [548, -83.0, -110.0]])
# where the muscles are cut off: the vastus intermedius at a height, the rectus femoris along a tongue (top); the side ones
# along the edge of the superficial layer (SIDE: height, x) and below it along a line (CUT: angle, height)
CUT = {MEDIAL: np.array([[-60, 473], [22, 473], [28.5, 468.5], [38.5, 464.0], [47.5, 460.0], [56, 455.0], [61, 451.0], [70, 450.0], [96, 449.0]]),
       LATERAL: np.array([[-116, 484.0], [-97, 479.0], [-85, 472.5], [-74, 466.5], [-64, 462.5], [-55, 461.5], [-48, 464.0], [-42, 467.5], [-34, 473.0], [60, 473.0]]),
       INTERMEDIUS: 476.5}
TRACT, EDGE = 'muscle.iliotibial_tract_r', np.array([[390, -6.5], [393, -5.2], [396, -4.0], [400, -3.2], [407, -2.9], [411, -2.6], [414, 4.0]])      # the front lower corner of the iliotibial tract is torn in the source model (it lay hidden behind the false tendons): height, place across (seen from 35 degrees to the side)
FLESH = lambda d: (.3 + .65 * np.maximum(d / MM, 0)) * MM      # noqa: E731    how thick the flesh of the rectus femoris is, so far above its end
SIDE = {MEDIAL: np.array([[440, -72.6], [464, -72.9], [468, -73.5], [472, -74.5], [478, -76.7], [485, -78.6], [495, -80.2], [505, -81.8], [511, -85.0]]),
        LATERAL: np.array([[440, -102.8], [464, -102.6], [468, -102.5], [472, -102.2], [478, -101.5], [485, -101.1], [495, -101.4], [505, -102.0], [511, -98.0]])}


def polar(p):
    d = np.asarray(p, float)[..., [0, 2]] - AXIS; return np.arctan2(d[..., 0], d[..., 1]), np.hypot(d[..., 0], d[..., 1])


def cart(a, y, r):
    return np.stack([AXIS[0] + r * np.sin(a), np.broadcast_to(y, np.shape(a)), AXIS[1] + r * np.cos(a)], -1)


def smooth(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Map:
    """a height (distance from the axis, or z) over a grid of two coordinates"""

    def __init__(self, a, b, v):
        self.a, self.b, self.v = a, b, v; self.f = RegularGridInterpolator((b, a), v, bounds_error=False, fill_value=None)

    def __call__(self, a, b):
        a, b = np.broadcast_arrays(np.clip(a, self.a[0], self.a[-1]), np.clip(b, self.b[0], self.b[-1])); return self.f(np.stack([b, a], -1))

    def also(self, v):
        return Map(self.a, self.b, v)


def seen(P, names, o, d):
    """distance from o along d to the first of the parts, inf where there is none"""
    b = np.full(len(o), np.inf)
    for n in names:
        if n in P:
            l, r, _ = mesh(P[n]).ray.intersects_location(o, d, multiple_hits=False); b[r] = np.minimum(b[r], np.linalg.norm(l - o[r], axis=1))
    return b


def ground(P, names, far=75 * MM):
    """how far from the axis the outermost of these parts lies"""
    a, y = np.meshgrid(ANGLES, HEIGHTS); o, c = cart(a, y, far).reshape(-1, 3), cart(a, y, 0).reshape(-1, 3); r = far - seen(P, names, o, unit(c - o)).reshape(a.shape); return Map(ANGLES, HEIGHTS, np.where(np.isfinite(r), r, 5 * MM))


XS, YS = np.arange(-.114, -.0575, 1 * MM), np.arange(.440, .5605, 1 * MM)


def face(P, name, blur=(1.2, 1.2)):
    """z of a part's front over x and y; where it has none, that of the nearest place that has"""
    x, y = np.meshgrid(XS, YS); o = np.stack([x, y, np.full(x.shape, .08)], -1).reshape(-1, 3); z = (.08 - seen(P, [name], o, np.tile([0., 0, -1], (len(o), 1)))).reshape(x.shape)
    i = distance_transform_edt(~np.isfinite(z), return_distances=False, return_indices=True); return Map(XS, YS, gaussian_filter(z[tuple(i)], blur, mode='nearest'))


def to_z(m):
    """a map of distances from the axis, told as z over x and y"""
    x, y = np.meshgrid(XS, YS); z = np.full(x.shape, .012)
    for _ in range(12):
        a, _r = polar(np.stack([x, y, z], -1)); z = AXIS[1] + m(a, y) * np.cos(a)
    return Map(XS, YS, z)


def tips(x, height, n, seed):
    """0 to 1 across the tendon: an edge that runs out in n points, as flesh ends on a tendon and tendon on bone"""
    k = np.array([.7, 1.3, .9, 1.2, .8, 1.1, 1., .75, 1.25]); p = np.r_[0, np.cumsum(np.roll(k, seed)[:n])]; p /= p[-1]; return height * (1 - np.abs(2 * ((np.interp(x, p, np.arange(n + 1))) % 1) - 1))


def top(x):
    """where the flesh of the rectus femoris ends on the common tendon: a tongue, furthest down in the middle"""
    q = np.clip((x + 81.2 * MM) / (-106.5 + 81.2) / MM, 0, 1); return 522 * MM + 10 * MM * np.abs(2 * q - 1) ** 1.8 + tips(q, 1. * MM, 5, 2)


def whole(v):
    """is a muscle still as it is in the source model, with its end behind the kneecap"""
    return v[:, 1].min() < 430 * MM


def done(v, pid):
    """is this part already cut"""
    return beyond(v.astype(float), pid)[0].max() < .1 * MM if pid == TRACT else not whole(v)


def heads(P):
    """the front of the rectus femoris (z over x and y) and the outer face of the vastus intermedius (from the axis), where the
    tendon now lies: taken from the whole muscles and kept in quadriceps.npz (hundredths of a mm) for a second run"""
    if whole(P[RECTUS][0]) and whole(P[INTERMEDIUS][0]):
        np.savez_compressed(KEPT, rectus=np.round(face(P, RECTUS, (1.5, 2.)).v * 1e5).astype(np.int16), intermedius=np.round(ground(P, [INTERMEDIUS]).v * 1e5).astype(np.int16))
    k = np.load(KEPT); return Map(XS, YS, k['rectus'] / 1e5), Map(ANGLES, HEIGHTS, k['intermedius'] / 1e5)


at = lambda x, xs, vs: np.interp(x, np.asarray(xs) * MM, np.asarray(vs) * MM)      # noqa: E731    a measure by height, told in mm


def tight(m, across=.22, along=.45, reach=(24, 24)):
    """a map drawn tight like a cloth: it falls off no faster than so many mm for each degree across and each mm along"""
    step = np.degrees(m.a[1] - m.a[0]); i, j = np.meshgrid(np.arange(-int(reach[0]), int(reach[0]) + 1), np.arange(-int(reach[1] / step), int(reach[1] / step) + 1), indexing='ij')
    return m.also(grey_dilation(m.v, structure=-np.hypot(j * step * across, i * along) * MM, mode='nearest'))


def layers(P):
    """the three layers as sheets (finish.py), from back to front. The second one also tells the muscles where to lie: base =
    the under side of the deep layer"""
    front, inter = heads(P); c0 = np.array([AXIS[0], .470, AXIS[1]]); a, y = np.meshgrid(ANGLES, HEIGHTS); joint, capsule = ground(P, JOINT), ground(P, [CAPSULE])
    base = joint.also(gaussian_filter(np.maximum(tight(inter.also(np.maximum(inter.v, capsule.v))).v, joint.v), (2., 1.2)) + .3 * MM)      # over the edges of the vastus intermedius and the capsule like a tight cloth
    # deep: on the vastus intermedius and, below its end, on the capsule in front of the joint, to the back of the kneecap's base
    edge = lambda y: [np.radians(np.interp(y, [.455, .464, .472, .485, .508, .530], x)) for x in ([-31, -31, -36, -33, -26, -24], [36, 36, 28, 17, 9, 7])]; lo, hi = edge(y); w = np.radians(5)      # noqa: E731
    under = base.also(base.v + 2.4 * MM * smooth(a, lo - w / 2, lo + w) * (1 - smooth(a, hi - w, hi + w / 2)) * (1 - smooth(y, .512, .533)) - .1 * MM); crest = under.also(under.v + 2.2 * MM * (1 - .9 * smooth(y, .508, .538)))
    rows, cols = 26, 50; q = np.linspace(0, 1, rows)[:, None]; t = np.linspace(0, 1, cols)[None]; end = PchipInterpolator(np.linspace(0, 1, len(BACK)), BACK)(q[:, 0]); low = end[:, 1:2]; y = .533 * (1 - t) + low * t; lo, hi = edge(y); A = hi * (1 - q) + lo * q
    E = onto(P, [KNEECAP], end + [0, 40 * MM, 0], [0, -1, 0]); ea, er = polar(E); near = smooth(y, low + 7 * MM, low); S = cart(A * (1 - near) + ea[:, None] * near, y, base(A, y) * (1 - near) + er[:, None] * near); S[:, -1] = E - [0, .5 * MM, 0]
    deep = dict(S=S, T=2.4 * MM * ramp(rows, .16, .35)[:, None] * np.interp(t, [0, .35, 1], [.12, 1, 1]), free=smooth(y, low + .5 * MM, low + 4 * MM), c0=c0, under=[CAPSULE], size=dict(full=(12, 22), medium=(7, 11), low=(4, 6)), seed=42, relief=.08, top=False)
    # middle: strands from the two side muscles to the base and to both borders of the kneecap
    rows, cols = 64, 60; k = np.linspace(0, 1, len(ENDS)); u = np.linspace(0, 1, rows); mid = np.array([-86, 443, 6]) * MM; E = PchipInterpolator(k, onto(P, [KNEECAP], ENDS + unit(ENDS - mid) * 12 * MM, unit(mid - ENDS)))(u); B = PchipInterpolator(k, STARTS)(u); t = np.linspace(0, 1, cols)[None]
    ea, er = polar(E); A = B[:, :1] * (1 - t) + ea[:, None] * t; H = B[:, 1:] * (1 - t) + E[:, 1:2] * t; far = np.linalg.norm(cart(A, H, under(A, H)) - E[:, None], axis=2); q = 1 - smooth(far, .5 * MM, 8 * MM); S = cart(A, H, under(A, H) * (1 - q) + (er[:, None] - .5 * MM) * q)
    thick = np.interp(u, [0, .15, .3, .45, .6, .75, .9, 1], np.array([1.0, 1.2, 1.7, 2.3, 2.3, 1.9, 1.4, 1.1]) * MM)[:, None] * ramp(rows, .06, .4)[:, None] * np.interp(t, [0, .3, .93, 1], [.2, 1, 1, .7])
    middle = dict(S=S, T=thick, free=(1 - q) * smooth(t, 0, .1), c0=c0, under=[*JOINT, KNEECAP], size=dict(full=(38, 24), medium=(17, 12), low=(9, 6)), seed=41, relief=.10, base=base)
    N = grid_normals(S, c0, .7); on = lid(*shell(S, S + N * thick[..., None]))
    # superficial: from under the flesh of the rectus femoris down over the front edge of the base onto the front of the kneecap
    bone, over = face(P, KNEECAP, (.5, .5)), to_z(under.also(under.v + 2.2 * MM)); rows, cols = 40, 88; q = np.linspace(0, 1, rows)[:, None]; t = np.linspace(0, 1, cols)[None]; along = lambda v: np.interp(q, np.linspace(0, 1, len(v)), np.array(v) * MM)      # noqa: E731
    low = along([456.2, 453.6, 452.4, 452.0, 452.3, 453.4, 456.0]) + tips(q, .8 * MM, 7, 4); y = (top(at(q, [0, 1000], [-81.2, -106.5])) + 13 * MM) * (1 - t) + low * t; x1, x0 = at(y, *EDGES[:, [0, 1]].T), at(y, *EDGES[:, [0, 2]].T); high = 487 * MM
    x = x1 * (1 - q) + x0 * q; x = x + ((x1 + x0) / 2 - x) * .16 * smooth(y - top(x), 0, 10 * MM); deep_in = y - top(x)      # under the flesh it is a little narrower than the flesh
    lies = along([456.2, 456.1, 457.0, 457.5, 457.3, 456.0]); skin = lambda y: np.interp((y - low) / MM, [0, 2, 5], np.array([.2, .6, 1.1]) * MM)      # noqa: E731    below `lies` it is on the front of the kneecap
    x1, x0 = (np.take_along_axis(x, np.abs(y - h).argmin(1)[:, None], 1) for h in (high, lies)); s = np.clip((y - lies) / (high - lies), 0, 1); z1, z0 = front(x1, high), bone(x0, lies) + skin(lies)
    z = np.where(y > high, np.maximum(front(x, y) - (FLESH(deep_in) + .15 * MM) * smooth(deep_in, -1.2 * MM, .3 * MM), over(x, y) + .3 * MM), np.where(y < lies, bone(x, y) + skin(y), z0 + (z1 - z0) * s ** 1.6)); z = np.where(y > lies, z + smooth(y, lies + 1 * MM, lies + 8 * MM) * (1 - smooth(y, high, high + 10 * MM)) * np.maximum(over(x, y) + 2.7 * MM - z, 0), z); side = (1 - smooth(np.minimum(q, 1 - q), .02, .24)) * smooth(y, 492 * MM, 478 * MM) * (y > lies); below = np.maximum(on(x, y), bone(x, y))
    z = gaussian_filter(z * (1 - side) + (below + .55 * MM) * side, (2., 1.6), mode='nearest'); z = np.where(side > .5, np.maximum(z, below + .4 * MM), z)      # both side edges: a low step on the middle layer
    inner = np.where(y < lies, bone(x, y) - .4 * MM, np.maximum(over(x, y) - .15 * MM, bone(x, y) - .4 * MM)) * (1 - side) + (below - .7 * MM) * side; inner = np.minimum(gaussian_filter(inner, (1., 1.), mode='nearest'), z - .35 * MM); low_down = smooth(y, 492 * MM, 478 * MM)
    T = (z - inner) * (ramp(rows, .16, .12)[:, None] * (1 - low_down) + low_down)      # higher up it runs out at the front edges of the rectus femoris, between the flesh of the side muscles
    outer = dict(S=np.stack([x, y, z - T], -1), T=T, way=(0, 0, 1), gap=-.35 * MM, free=np.ones(x.shape), c0=c0, under=[KNEECAP], size=dict(full=(26, 54), medium=(13, 24), low=(7, 12)), seed=43, relief=.05)
    return [deep, middle, outer]


def out_of(r, lim, soft):
    """distances from the axis pushed out beyond `lim`: what lies deeper is pressed together just above it, in its order"""
    x = (r - lim - soft) / soft; return np.where(x > 0, r, lim + soft * np.exp(np.minimum(x, 0)))


def into(r, lim, soft):
    return -out_of(-r, -lim, soft)


def turn_of(p, pid):
    """angle and distance; the angles of a muscle are counted without a jump where it lies"""
    a, r = polar(p); return np.where(a < -np.pi * .6, a + 2 * np.pi, a) if pid == MEDIAL else np.where(a > np.pi * .6, a - 2 * np.pi, a), r


def beyond(p, pid):
    """how far a point lies past the place where the muscle is cut off (positive: goes), and its place on the cut face (two
    numbers), by which the end is closed"""
    if pid == TRACT:
        a = np.radians(-35); h = (p[:, 0] + 100 * MM) * np.cos(a) - (p[:, 2] - 12 * MM) * np.sin(a); return np.where(p[:, 1] < 420 * MM, h - np.interp(p[:, 1] / MM, *EDGE.T) * MM, -1), np.stack([p[:, 1], h * .2 + (p[:, 0] * np.sin(a) + p[:, 2] * np.cos(a))], 1)
    if pid not in SIDE:
        return (top(p[:, 0]) if pid == RECTUS else CUT[pid] * MM) - p[:, 1], p[:, [0, 2]]
    a, r = turn_of(p, pid); a = np.degrees(a); inner = 1 if pid == MEDIAL else -1; low = np.interp(a, *CUT[pid].T) * MM - p[:, 1]; side = inner * (np.interp(p[:, 1] / MM, *SIDE[pid].T) * MM - p[:, 0]); side = np.where(p[:, 1] < .511, side, -1)
    return np.maximum(low, side), np.stack([np.where(side > low, low, (inner * a - 20) * .5 * MM), r], 1)


def cut(d, pid, extra):
    """the lower end of a muscle taken off and the rest closed, with points of its own on the cut face, so that the muscle is
    shaded up to its edge as it was. Every array of d and of `extra` is cut along"""
    g, _ = beyond(d['POSITION'].astype(float), pid); nd, nx, n = split(d, g, extra); f = nd['indices'][:n]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); there = set(map(tuple, e.tolist())); g2 = np.concatenate([g, np.zeros(len(nd['POSITION']) - len(g))])
    rim = {}
    for a, b in e.tolist():
        if (b, a) not in there and abs(g2[a]) < 1e-7 and abs(g2[b]) < 1e-7:
            rim.setdefault(a, []).append(b)
    cap, own, uvs = [], [], beyond(nd['POSITION'], pid)[1]
    while rim:
        a = next(iter(rim)); ring = [a]
        while True:
            to = rim[ring[-1]].pop()
            if not rim[ring[-1]]:
                del rim[ring[-1]]
            if to == a:
                break
            ring.append(to)
            if to not in rim:
                raise SystemExit('the cut end is open')
        q = uvs[ring] * 1e3; x, y = q.T; left = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0; t = manifold3d.triangulate([q if left else q[::-1]]).astype(np.int64); t = t[:, ::-1] if left else len(ring) - 1 - t
        cap.append(t + len(nd['POSITION']) + len(own)); own += ring
    k = np.array(own, np.int64); out = {x: np.concatenate([v, v[k]]) for x, v in nd.items() if x != 'indices'}; f = np.concatenate([f, *cap]); ex = {x: np.concatenate([v, np.full(len(k), .005)]) for x, v in nx.items()}
    used = np.unique(f); to = np.full(len(out['POSITION']), -1); to[used] = np.arange(len(used)); return {**{x: v[used] for x, v in out.items()}, 'indices': to[f]}, {x: v[used] for x, v in ex.items()}, len(k)


def lid(v, f):
    """z of the front of the tendon as built, over x and y, and just beyond its edges; far back where there is none"""
    x, y = np.meshgrid(XS, YS); o = np.stack([x, y, np.full(x.shape, .08)], -1).reshape(-1, 3); z = (.08 - seen({'it': (v, f)}, ['it'], o, np.tile([0., 0, -1], (len(o), 1)))).reshape(x.shape)
    d, i = distance_transform_edt(~np.isfinite(z), return_indices=True); return Map(XS, YS, np.where(d < 2.5, z[tuple(i)], -1))


def fit(p, pid, q, near, wing, lid):
    """the muscle's points where they belong round the common tendon. q: the middle layer (layers), near: the outermost of the
    joint's own parts of that level, wing: the outer face of the middle layer there, lid: the front of the whole tendon"""
    if pid == MEDIAL:
        p = p + (TIP[1] - TIP[0]) * (1 - smooth(np.linalg.norm(p - TIP[0], axis=1), 0, 19 * MM))[:, None]
    a, r = turn_of(p, pid); y = p[:, 1]; b = r.copy()
    if pid == RECTUS:                                       # its flesh runs out on the front of the tendon, which goes on under it
        return np.stack([p[:, 0], y, out_of(p[:, 2], np.where(y > 510 * MM, lid(p[:, 0], y), -1) + .15 * MM, .6 * MM)], 1)
    if pid == INTERMEDIUS:
        b = out_of(into(b, q['base'](a, y) + .1 * MM, .6 * MM), near(a, y) + .2 * MM, .8 * MM); w = 1 - smooth(y, .500, .520)
    else:
        floor = np.maximum(near(a, y) + .2 * MM, wing(a, y) - .25 * MM); w = (1 - smooth(y, .505, .525)) * (1 - smooth(np.abs(a), np.radians(75), np.radians(95)))
        if pid == LATERAL:                                  # its flesh ends flat on the tendon
            b = into(b, q['base'](a, y) + 4.6 * MM + .55 * np.maximum(y - np.interp(np.degrees(a), *CUT[pid].T) * MM, 0), 2 * MM)
        b = out_of(b, floor, 1.5 * MM)
    return cart(a, y, r + (b - r) * w)
