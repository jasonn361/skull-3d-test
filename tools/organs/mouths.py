"""The mouths of the four pulmonary veins, as wide as they are measured (given to tidy.py by outlets.py's `sharing`).

The source draws the wall of each vein's short stump 3 to 4 mm thick, which leaves mouths of 4 to 7 by 8 to 9 mm. Measured, the
veins are about twice as wide where they open into the left atrium:
  at their widest           14.3 mm the right superior, 13.7 the right inferior, 13.8 the left superior, 13.3 the left inferior
                            (130 hearts at autopsy; Klimek-Piotrowska and others 2016, PMC4715466)
  across their narrow side  11.4 to 12.4 mm the right superior, 12.3 to 13.1 the right inferior, 9.6 to 10.5 the left superior,
                            9.0 to 9.9 the left inferior (CT of 104 people; Kim and others 2005, Radiology 235: 43)
  all veins                 12.5 mm, from 9 to 22 (32 veins of 8 hearts, ultrasound from inside and histology; Cabrera and
                            others 2002, Circulation 106: 968)
The outside of the stumps is the source's, and the pericardium, the lungs and the heart's own vessels are fitted to it, so it
stays. Each mouth becomes an oval of the two measured widths, as far as the outside leaves room for it: at the stump's end the wall
never gets thinner than LEAST (the vein's own inner layer measures 1.2 to 1.4 mm at the mouth: Cabrera 2002; the sleeve of heart
muscle and the loose tissue round it are drawn only where the source's outside leaves room for them). Further in the wall grows
to the atrium's own thickness. The source's rounded, uneven rims are cut off flat along their own plane (END), as a vein cut across
looks.

How: the middle line of each stump is traced through the source's room, from the stump's end to where that room is as wide as the
oval, made one even curve and led on a little at both ends (OUT, ON). The oval goes along that line, its long side along the long side of the source's mouth. Of the wall
round it, what lies inside the oval and deep enough under every face that looks away from the line (the outside, the lining of a
neighbouring vein) is taken away. The field is a distance again afterwards (measured): tidy.py asks it how wide every gap is."""
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import sdf

# the middle of each stump's rim, the way that end faces (into the atrium), and the mouth's two widths (metres; the heart as
# room.py fitted it)
MOUTHS = {
    'right_superior': ((-0.0223, 1.3120, -0.0098), (0.983, -0.044, -0.180), (0.0143, 0.0119)),
    'right_inferior': ((-0.0225, 1.2948, -0.0241), (0.993, -0.008, -0.117), (0.0137, 0.0127)),
    'left_superior': ((0.0461, 1.3176, -0.0033), (-0.984, -0.169, 0.057), (0.0138, 0.01005)),
    'left_inferior': ((0.0464, 1.2932, -0.0185), (-0.999, 0.045, -0.023), (0.0133, 0.00945)),
}
LEAST, WITHIN = 0.0014, 0.0026                           # the thinnest wall at a stump's end, and where it runs into the atrium's own
END, EVEN = 0.0018, 0.0015                               # so much of each stump's rounded end is cut off flat, and over this much behind it the wall is as it is there
RIM, AWAY = 0.0050, 0.0060                               # (what lies further in along the line than RIM is no part of the rim; how steeply the flat cut leaves the wall beside it)
OUT, ON = 0.0075, 0.0040                                 # the oval goes on this far out of the rim, and past the place where the room is as wide
STEP, LONGEST = 0.0008, 0.0160                           # the steps of the middle line, and how far in it is traced at most
BEGIN = 0.0024                                           # (it is traced from this far inside the rim, where the room is closed all round)
SIDE = 0.35                                              # a face counts as the outside when it looks away from the middle line, or back along it, at least this much
FADE = 0.0030                                            # the change dies away over this length past the end of the line
MORE = 0.004                                             # (what it has lost there: more than is taken off anywhere)
AROUND = 0.0040                                          # how far outside the oval anything is looked at
ROUND = 0.0006                                           # (the edge where the oval meets the wall that must stay)


def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def unit(x):
    x = np.asarray(x, np.float64); return x / np.linalg.norm(x)


def measured(grid, o, changed):
    """the field `o` (flat, distances cut off at some value) as a distance again round the grid points that were changed"""
    far = float(np.abs(o).max()); p = grid.points(changed); every = np.flatnonzero(grid.box(p.min(0), p.max(0), pad=3 * far).ravel())
    ijk = np.stack(np.unravel_index(every, grid.n), 1); first, shape = ijk.min(0), tuple(np.ptp(ijk, axis=0) + 1); part = o[every].reshape(shape)
    own = sdf.Grid(grid.lo + first * grid.h, grid.lo + ijk.max(0) * grid.h, grid.h); own.n, own.size = np.array(shape), int(np.prod(shape)); v, f = sdf.mesh(part, own)
    flag = np.zeros(o.shape, bool); flag[changed] = True; near = ndimage.distance_transform_edt(~flag[every].reshape(shape), sampling=grid.h) <= far + grid.h
    d = np.minimum(own.eval(sdf.distance(v, f), where=near)[near], far); o[every[near.ravel()]] = np.where(part[near] < 0, -d, d)


class Section:
    """the room round the point c in the plane across the way n: its middle, its narrow and wide side, its area, the direction of its
    long side; .open: it runs out of the plane's piece that is looked at"""
    X, Y = np.meshgrid(np.arange(-0.0125, 0.01251, 0.0002), np.arange(-0.0125, 0.01251, 0.0002))

    def __init__(self, grid, field, c, n):
        a = np.cross(n, [0, 1.0, 0]); a /= np.linalg.norm(a); b = np.cross(a, n); p = c + self.X.reshape(-1, 1) * a + self.Y.reshape(-1, 1) * b
        air = (ndimage.map_coordinates(field, ((p - grid.lo) / grid.h).T, order=1, mode='nearest') > 0).reshape(self.X.shape); lab, _ = ndimage.label(air)
        at = np.unravel_index(np.argmin(np.where(air, np.hypot(self.X, self.Y), 9)), air.shape); own = lab == lab[at]; q = np.stack([self.X[own], self.Y[own]], 1); m = q.mean(0)
        way = np.linalg.svd(q - m, full_matrices=False)[2]; w = (q - m) @ way.T; self.open = bool(own[0].any() or own[-1].any() or own[:, 0].any() or own[:, -1].any())
        self.middle, self.widths, self.area, self.long = c + m[0] * a + m[1] * b, sorted(float(np.ptp(w[:, i])) + 0.0002 for i in range(2)), own.sum() * 4e-8, way[0][0] * a + way[0][1] * b


def middle_line(grid, field, rim, face, wide, narrow):
    """(points, ways, direction of the mouth's long side, how far along the points each lies) of a stump's middle line; 0 is where it
    leaves the rim's plane, the last point ON past the place where its room is as wide as the mouth"""
    rim, face = np.array(rim), unit(face); p, way, line, long = rim + BEGIN * face, face, [], None
    while len(line) * STEP < LONGEST:
        s = Section(grid, field, p, way)
        if s.open:
            break
        if line and np.linalg.norm(s.middle - line[-1]) > 1e-5:
            way = unit(0.6 * way + 0.4 * unit(s.middle - line[-1]))
        line.append(s.middle); long = s.long if long is None else long
        if s.area > np.pi / 4 * wide * narrow and s.widths[0] > narrow:
            break
        p = s.middle + STEP * way
    line = np.array(line); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); c = np.polyfit(t, line, 2 if len(line) > 5 else 1)      # one even curve
    at, way = (lambda x: sum(k * x ** (len(c) - 1 - i) for i, k in enumerate(c))), (lambda x: unit(sum(k * (len(c) - 1 - i) * x ** (len(c) - 2 - i) for i, k in enumerate(c[:-1]))))
    first = way(0.0); start = ((rim - at(0.0)) @ face) / (first @ face); along = np.arange(-OUT, t[-1] - start + ON + STEP / 2, STEP); q = along + start      # (outside the rim and past the end it goes on straight)
    pts = np.array([at(np.clip(x, 0, t[-1])) + (min(x, 0) * first if x < 0 else max(x - t[-1], 0) * way(t[-1])) for x in q]); ways = np.array([way(np.clip(x, 0, t[-1])) for x in q])
    return pts, ways, long, along


class Opened:
    """for tidy(): (grid, field) -> the field of the left atrium with its vein mouths opened; .report says how wide each is"""

    def __init__(self, v, f):
        self.v, self.f = np.asarray(v, np.float64), np.asarray(f, np.int64); self.report = {}
        t = self.v[self.f]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); self.mid, self.n = t.mean(1), n / np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]

    def __call__(self, grid, field):
        out = field.copy(); o = out.reshape(-1); mm = lambda x: [round(1000 * y, 1) for y in x]
        for name, (rim, face, (wide, narrow)) in MOUTHS.items():
            line, ways, long, at = middle_line(grid, out, rim, face, wide, narrow); reach = wide / 2 + AROUND; face, last = unit(face), at[-1]
            fine = np.arange(0, len(line) - 1 + 1e-9, 0.125); i = np.minimum(fine.astype(int), len(line) - 2); t = (fine - i)[:, None]; mix = lambda x: x[i] * (1 - t) + x[i + 1] * t
            pts, dirs, along = mix(line), mix(ways), mix(at[:, None])[:, 0]; dirs /= np.linalg.norm(dirs, axis=1)[:, None]; tree = cKDTree(pts)

            def beside(q):
                """of the points q: how far in along the line, the way across from it, how far inside the rim's plane"""
                k = tree.query(q)[1]; r = q - pts[k]; past = (r * dirs[k]).sum(1); return along[k] + np.where((k == 0) | (k == len(pts) - 1), past, 0), r - past[:, None] * dirs[k], (q - rim) @ face, k
            box = grid.box(pts.min(0) - reach, pts.max(0) + reach); every = np.flatnonzero(box.ravel()); shape = tuple(int(box.any(axis=tuple(x for x in range(3) if x != a)).sum()) for a in range(3))
            p = grid.points(every); s, r, e, k = beside(p); here = (s > -OUT) & (s < last + FADE) & (np.linalg.norm(r, axis=1) < reach)
            e1 = long - (dirs @ long)[:, None] * dirs; e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(dirs, e1); x, y = (r * e1[k]).sum(1), (r * e2[k]).sum(1); a, b = wide / 2, narrow / 2
            k0, k1 = np.hypot(x / a, y / b), np.hypot(x / a ** 2, y / b ** 2); oval = np.where(k0 < 1e-3, -b, k0 * (k0 - 1) / np.maximum(k1, 1e-9))      # (about how far outside it a point lies)
            # the faces a wall must be left under: those that look away from the line or, outside the oval, back along it (not the rounded rim), and every face beyond the piece that is looked at
            t, q, u, i = beside(self.mid); w = np.linalg.norm(q, axis=1); near = (t > -OUT) & (t < last + FADE) & (w < reach + 0.003); away, back = (self.n * q).sum(1) / np.maximum(w, 1e-9), -(self.n * dirs[i]).sum(1)
            outside = ((away > SIDE) | ((back > SIDE) & (np.hypot((q * e1[i]).sum(1) / a, (q * e2[i]).sum(1) / b) > 1.05))) & ~((u < END + EVEN / 2) & (t < RIM))
            keep = np.flatnonzero((~near | outside) & (tree.query(self.mid, distance_upper_bound=reach + 0.008)[0] < 1)); depth = np.zeros(len(p))
            behind = p + (np.maximum(END + EVEN - e, 0) / np.maximum(dirs @ face, 0.5)[k])[:, None] * dirs[k]; depth[here] = sdf.distance(self.v, self.f[keep])(behind[here])
            least = LEAST + (WITHIN - LEAST) * smooth((s - END - 0.001) / max(last - END - 0.001, 0.002)); cut = sdf.join(depth - least, -oval, ROUND, -1) - MORE * smooth((s - last) / FADE)
            solid = here & (o[every] < 0); ring = solid & (e < END) & (s < RIM); lab = ndimage.label(ring.reshape(shape))[0].reshape(-1); own = np.unique(lab[ring & (np.abs(oval) < 0.0015)]); ring = np.isin(lab, own[own > 0])
            flat = END - e - AWAY * (smooth((oval - 0.0018) / 0.0025) + smooth((s - RIM / 2) / (RIM / 2)))      # the rim: flat; what stands beside the stump stays
            cut = np.where(ring | (ndimage.binary_dilation(ring.reshape(shape), iterations=4).reshape(-1) & (flat <= 0)), np.maximum(cut, flat), cut)
            lab = ndimage.label(((here & (o[every] > 0) & (oval < 0)) | (solid & (cut > 0))).reshape(shape))[0].reshape(-1); own = np.unique(lab[here & (np.hypot(x, y) < 0.001) & (s > 0) & (s < last)])
            gone = solid & (cut > 0) & (np.isin(lab, own[own > 0]) | (ring & (flat > 0))); edge = ndimage.binary_dilation(gone.reshape(shape), iterations=3).reshape(-1) & solid & (gone | (cut <= 0))      # (the same field on both sides of the new lining)
            slant = float(ways[np.argmin(np.abs(at))] @ face); j = int(np.argmin(np.abs(along - (END + wide / 2 * np.sqrt(1 - slant ** 2)) / slant - 0.0005))); widths = lambda: mm(Section(grid, out, pts[j], dirs[j]).widths)      # (just behind the rim, right across the line)
            before = widths()
            o[every[edge]] = np.maximum(o[every[edge]], cut[edge]).astype(np.float32); measured(grid, o, every[edge])
            self.report[name] = {'line_mm': round(last * 1e3, 1), 'mouth_mm_before': before, 'mouth_mm': widths(), 'taken_mm3': round(float(gone.sum()) * grid.h ** 3 * 1e9, 1)}
        return out
