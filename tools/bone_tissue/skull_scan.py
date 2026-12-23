# What lies inside the bones of the skull, read from the scan of a real one for its cut views (skull_cut.py).
#
# The scan: Thomas Kirchner, "A micro-CT of a human skull" (2022), https://doi.org/10.5281/zenodo.6108435, CC BY 4.0: the dry
# skull of an adult without its lower jaw, in voxels of 0.125 mm. File halle_skull.nrrd (2.8 GB, md5 2b46ca394084ab84af20bc267114e75f).
#
# The app's bones are solid bodies: no spongy bone, no sinuses. So the scan is laid on them, bent until its surface follows theirs
# (thin-plate splines, closest near the cuts), and read where a view cuts: which places on the cut face are spaces of the spongy
# bone, and which rooms are hollow (the sinuses, the cells of the ethmoid bone). Its left half, whose sinuses are the simpler ones,
# gives the right half here and the other way round. The slit of the saw that once opened its vault is closed again.
#
# Run: python3 tools/bone_tissue/skull_scan.py DIR [view …]    DIR: holds the scan; about 3 GB more are written there. Needs scikit-image;
# a view takes about four minutes. Writes tools/bone_tissue/skull_scan.npz: all that skull_cut.py needs of the scan. Nothing else reads it.
import os
import sys
import zlib

os.environ.setdefault('OMP_NUM_THREADS', '4')
import numpy as np
from scipy import ndimage as ni
from scipy.interpolate import RectBivariateSpline
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from skimage.segmentation import watershed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skull_cut
from femur_cut import read_part

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'skull_scan.npz')
SIZE, VOXEL = (1400, 1700, 1150), 0.125           # its voxels: upward, forward, to the right; mm
BONE, FAINT = 115, 50                             # of 255 grey values from -1000 to 2000 HU: over the first a voxel is bone, over the second it may hold a thin strut
MM = 1000                                         # the models are in metres, everything here in mm
FACE, ROOM = 0.12, 0.3                            # how fine the cut faces and the rooms are stored
FAR = 4.5                                         # mm: so far before a cut and behind it the air round the bones is looked for
DEPTHS = 0.0, 0.15, 0.3, 0.45                     # where there is little bone the cut face is seen so far into its depth, as on a real one

# app (left and right exchanged) -> scan: turned, 0.968 times as large and moved, found by laying the surfaces on each other
START = np.array([[0.966917, 0.0061336, 0.0421184], [-0.0124715, 0.9565415, 0.1470120], [-0.0406945, -0.1474125, 0.9556952], [-82.24076, -1459.39196, 347.11806]])
# how thick the closed layer is, and where the slit runs in the lengthwise cut: (backward, up)
SLIT = 1.5, [(-94, 1642.7), (-85.4, 1645.3), (-79.4, 1647.3), (-72, 1650.7), (70, 1670.2), (79, 1670.2), (87, 1669.4), (92, 1668.8)]
VEIL = 1680, 1690, 100                            # over this height a grey veil lies round the vertex: from the second on, only what is brighter than so counts as bone


# ------------------------------------------------------------------ the scan
def values(folder):
    """The scan's grey values as bytes (unpacked once, to a file beside it)."""
    path = os.path.join(folder, 'values.npy')
    if not os.path.exists(path):
        out = np.lib.format.open_memmap(path + '.part', 'w+', np.uint8, SIZE)
        with open(os.path.join(folder, 'halle_skull.nrrd'), 'rb') as f:
            f.seek(f.read(4096).index(b'\n\n') + 2)
            stream, held, size = zlib.decompressobj(31), bytearray(), 2 * SIZE[1] * SIZE[2]
            for k in range(SIZE[0]):
                while len(held) < size:
                    held += stream.decompress(f.read(1 << 22))
                out[k] = np.clip((np.frombuffer(bytes(held[:size]), '<i2').reshape(SIZE[1:]).astype(np.int32) + 1000) * 255 // 3000, 0, 255)
                del held[:size]
        out.flush()
        os.rename(path + '.part', path)
    return np.load(path, mmap_mode='r')


def at(v, X, smooth=False):
    """The grey values at points of the scan (x to the left, y up, z forward): of the nearest voxel, or blended from the eight round it."""
    q = np.stack([X[..., 1], X[..., 2], -X[..., 0]], -1) / VOXEL - 0.5
    i = (np.floor(q) if smooth else np.round(q)).astype(np.int32)
    ok = ((i >= 0) & (i < np.array(SIZE) - 1)).all(-1)
    i, part = i[ok], (q[ok] - i[ok]).astype(np.float32)
    out = np.zeros(X.shape[:-1], np.float32 if smooth else np.uint8)
    out[ok] = sum(v[tuple((i + c).T)] * np.abs(1 - np.array(c) - part).prod(1) for c in np.ndindex(2, 2, 2)) if smooth else v[tuple(i.T)]
    return out


BLOCK = 4                                         # so many voxels along each side of a cell of the coarse picture


def coarse(v):
    """The whole scan in cells of BLOCK voxels a side: how much of each is bone, and how bright its brightest voxel is."""
    part, top = np.zeros([s // BLOCK for s in SIZE], np.float32), np.zeros([s // BLOCK for s in SIZE], np.uint8)
    for k in range(0, SIZE[0], BLOCK):
        q = np.asarray(v[k:k + BLOCK])[:, :, :SIZE[2] // BLOCK * BLOCK].reshape(BLOCK, SIZE[1] // BLOCK, BLOCK, SIZE[2] // BLOCK, BLOCK)
        part[k // BLOCK], top[k // BLOCK] = (q > BONE).mean((0, 2, 4)), q.max((0, 2, 4))
    return part, top


def filled(part):
    """The bones with what is inside them filled."""
    ball = ni.iterate_structure(ni.generate_binary_structure(3, 1), 3)
    return ni.binary_fill_holes(ni.binary_erosion(ni.binary_dilation(np.pad(part > 0.35, 6), ball), ball))[6:-6, 6:-6, 6:-6]


def around(top, wide=3.0):
    """The air round the bones: all that is reached from outside through gaps not narrower than this (mm)."""
    r = wide / 2 / (BLOCK * VOXEL)
    core, _ = ni.label(ni.distance_transform_edt(np.pad(top < FAINT, 1, constant_values=True))[1:-1, 1:-1, 1:-1] > r)
    return ni.distance_transform_edt(core != core[-1, 0, 0]) <= r + 0.5


def outside(m):
    """The surface of the filled bones: points and the directions out of them."""
    rim = m & ~ni.binary_erosion(m)
    n = -np.stack([g[rim] for g in np.gradient(ni.gaussian_filter(m.astype(np.float32), 1.2))], 1)
    size = np.linalg.norm(n, axis=1)
    ok = size > 0.05
    q, n = (np.argwhere(rim)[ok] + 0.5) * BLOCK * VOXEL, n[ok] / size[ok, None]
    return np.column_stack([-q[:, 2], q[:, 0], q[:, 1]]), np.column_stack([-n[:, 2], n[:, 0], n[:, 1]])


# ------------------------------------------------------------------ laid on the app's skull
FITTED = ('frontal', 'occipital', 'sphenoid', 'parietal', 'temporal', 'zygomatic', 'maxilla', 'nasal', 'palatine')


def strewn(P, I, step, rng):
    """Points on a surface, about so far from each other, and the directions out of it."""
    a, b, c = (P[I[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    k = np.repeat(np.arange(len(I)), np.floor(size / 2 / step ** 2 + rng.random(len(I))).astype(int))
    u, w = rng.random((2, len(k)))
    u, w = np.where(u + w > 1, 1 - u, u), np.where(u + w > 1, 1 - w, w)
    return a[k] + u[:, None] * (b - a)[k] + w[:, None] * (c - a)[k], (n / np.maximum(size, 1e-12)[:, None])[k]


def skin(rng):
    """Points on the app's bones, but not on the faces with which two of them meet, and the directions out of them."""
    bones = {k: read_part(skull_cut.SKULL, k) for k in skull_cut.bone_ids(FITTED)}
    bones = {k: (P * MM, I) for k, (P, I) in bones.items()}
    fine, X, N = {k: strewn(*b, 1.0, rng)[0] for k, b in bones.items()}, [], []
    for k, b in bones.items():
        x, n = strewn(*b, 1.6, rng)
        free = cKDTree(np.vstack([q for o, q in fine.items() if o != k])).query(x)[0] > 1.6
        X.append(x[free])
        N.append(n[free])
    return np.vstack(X), np.vstack(N)


class Bend:
    """Takes points of the app's skull (mm) to the scan. near(X): how far points are from the cuts of a view; there it fits closest."""

    def __init__(self, scan, app, near, rng):
        (Q, N), (X, M) = scan, app
        self.C, self.L, tree = np.zeros((0, 3)), None, cKDTree(Q)
        close = near(X) < 6
        flip, turn = [-1, 1, 1], START[:3] / np.cbrt(np.linalg.det(START[:3]))
        Y0, M0 = self.start(X), (M * flip) @ turn.T
        some = np.flatnonzero(close | (rng.random(len(X)) < 0.14))    # (all that lies near the cuts, some of the rest)
        for stiff, far, alike, many, rest, own in ((3000, 14, 0.75, 0, 2600, 1), (1000, 12, 0.75, 0, 2600, 1), (300, 10, 0.7, 0, 2600, 1), (100, 8, 0.7, 0, 2600, 1), (40, 6, 0.7, 0, 2600, 1),
                                                   (20, 5, 0.75, 3300, 2000, 6), (12, 4, 0.75, 4500, 1700, 6), (6, 3.5, 0.8, 5400, 1500, 6), (3, 3, 0.8, 6300, 1300, 6), (2, 2.5, 0.8, 6900, 1200, 6)):
            on = some if many else np.arange(len(X))
            for _ in range(1 if many else 4):
                y, m = self.bent(Y0[on]), self.bent(Y0[on] + 0.5 * M0[on])
                m = (m - y) / np.linalg.norm(m - y, axis=1, keepdims=True)
                d, j = tree.query(y, 32, distance_upper_bound=far, workers=4)
                d = np.where((N[np.minimum(j, len(Q) - 1)] * m[:, None]).sum(2) > alike, d, np.inf)      # (only a surface that faces the same way)
                k = d.argmin(1)
                d, j = d[np.arange(len(k)), k], j[np.arange(len(k)), k]
                ok = np.isfinite(d)
                if not many:
                    ok &= d <= np.quantile(d[ok], 0.93)
                here, there = (rng.permutation(np.flatnonzero(ok & w))[:n] for w, n in ((close[on], many), (~close[on] | (many == 0), rest)))
                i = np.concatenate([here, there])
                self.fit(Y0[on][i], Q[j[i]], np.where(close[on][i] | (many == 0), stiff, own * stiff))
            print(f'  stiffness {stiff}: distance near the cuts, median and 90 %: {np.quantile(d[ok & close[on]], [0.5, 0.9]).round(2)} mm', flush=True)

    def start(self, X):
        return X * [-1, 1, 1] @ START[:3].T + START[3]

    def fit(self, C, D, stiff):
        P = np.column_stack([np.ones(len(C)), C])
        G = np.block([[cdist(C, C) - np.diag(stiff), P], [P.T, np.zeros((4, 4))]])
        self.C, self.L = C, np.linalg.solve(G, np.vstack([D - C, np.zeros((4, 3))]))

    def bent(self, Y):
        if self.L is None:
            return Y
        out = np.empty_like(Y)
        for i in range(0, len(Y), 8000):
            y = Y[i:i + 8000]
            out[i:i + 8000] = y + cdist(y, self.C) @ self.L[:-4] + np.column_stack([np.ones(len(y)), y]) @ self.L[-4:]
        return out

    def __call__(self, X):
        return self.bent(self.start(X.reshape(-1, 3))).reshape(X.shape)


# ------------------------------------------------------------------ the cut faces
def points(bend, cut):
    """Where the scan is met on a cut: a function of the distance behind it (mm, below 0 in front of it) that gives the points over its window."""
    u, w = grid(cut)
    a, b = (np.linspace(q[0], q[-1], int((q[-1] - q[0]) / 1.5) + 2) for q in (u, w))        # (the bend is smooth: worked out here and there, and splined)
    lo, mid, hi = (bend(cut.back(np.stack(np.meshgrid(a, b, indexing='ij'), -1) / MM, d / MM) * MM) for d in (-FAR, 0, FAR))
    lo, mid, hi = (np.stack([RectBivariateSpline(a, b, Y[:, :, k])(u, w) for k in range(3)], 2) for Y in (lo, mid, hi))
    return lambda d, some=slice(None): (mid + d / FAR * (hi - lo) / 2 + (d / FAR) ** 2 * ((hi + lo) / 2 - mid))[some]


def grid(cut):
    x0, y0, x1, y1 = cut.window
    return np.arange(x0, x1, FACE), np.arange(y0, y1, FACE)


def healed(g, X):
    """The saw's slit closed: over it and under it the bone is taken from beside it. X: the points of the picture on the body."""
    wide, line = SLIT
    off, k = (X[..., 1] - np.interp(-X[..., 2], *np.transpose(line))) / FACE, int(round(wide / FACE))
    return np.where(np.abs(off) < k / 2, np.maximum(np.roll(g, k, 1), np.roll(g, -k, 1)), g)


def bone_on(g, least):
    """Where the cut face has bone (> 0): brighter than half of the brightest close by, in dense bone, whose pores are narrow, than two
    thirds of it, and brighter than least. g: the values at the depths."""
    s = [ni.gaussian_filter(q.astype(np.float32), 0.5) for q in g]
    on = lambda q, most, part=0.5: q / np.clip(part * ni.maximum_filter(q, 7), least, np.maximum(most, least)) - 1
    f = on(s[0], 120)
    thick = ni.gaussian_filter((f > 0).astype(np.float32), 1 / FACE)
    f = np.minimum(f, on(s[0], 160, 0.5 + 0.16 * np.clip((thick - 0.8) / 0.1, 0, 1)))
    for i, q in enumerate(s[1:], 1):
        w = np.clip((0.62 - 0.12 * i - thick) / 0.1, 0, 1)            # (into the depth only where there is little bone)
        f = np.where(w > 0, np.maximum(f, np.minimum(on(q, 80), 4 * w - 1)), f)
    return f


def grazed(v, air, Y):
    """Where a cut only grazes a hollow of the bones' surface, which looks closed on it: straight before it or behind it lies the air round
    the bones. air: that, Y: the points on the cut (see points)."""
    out, some = 0, (slice(None, None, 2), slice(None, None, 2))
    for way in (-1, 1):
        free = True
        for d in np.arange(0.3, FAR + 0.01, 0.3):
            X = Y(way * d)[some]
            free = free & (at(v, X) < FAINT)
            q = np.round(np.stack([X[..., 1], X[..., 2], -X[..., 0]]) / (BLOCK * VOXEL) - 0.5).astype(int)
            out = out | (free & air[tuple(np.clip(q, 0, np.array(air.shape)[:, None, None] - 1))])
    return ni.binary_dilation(np.repeat(np.repeat(out, 2, 0), 2, 1), iterations=2)


def spaces(v, air, bend, cut):
    """The spaces inside the bones on a cut face: neither bone, nor open to the outside through more than a narrow gap. air: that round the bones."""
    X, Y = cut.back(np.stack(np.meshgrid(*grid(cut), indexing='ij'), -1) / MM) * MM, points(bend, cut)
    g = [at(v, Y(d), True) for d in DEPTHS]
    free = bone_on([healed(q, X) for q in g] if cut.slit else g, np.interp(X[..., 1], VEIL[:2], (34, VEIL[2]))) <= 0
    r = 0.42 / FACE
    wide = ni.distance_transform_edt(np.pad(free, 1, constant_values=True))[1:-1, 1:-1] > r
    own, _ = ni.label(wide)
    big = np.flatnonzero(np.bincount(own.ravel()) > 400 / FACE ** 2)  # (the braincase too, which the bones may run round on the cut)
    out = np.unique(np.concatenate([own[0], own[-1], own[:, 0], own[:, -1], big]))
    out = np.isin(own, out[out > 0])
    return free & (ni.distance_transform_edt(~out) > r + 1) & ~grazed(v, air, Y)[:free.shape[0], :free.shape[1]]


# ------------------------------------------------------------------ the rooms
def cells(box, fine=1):
    """The middles of a box's cells along its three axes."""
    step = ROOM / fine
    return [np.arange(a, b, ROOM)[:, None] + step * (np.arange(fine) + 0.5) for a, b in zip(*box)]


def brightest(v, bend, box, fine=3):
    """The brightest value of the scan in every cell of a box (thin walls must not slip through)."""
    ax = [q.ravel() for q in cells(box, fine)]
    c = [np.arange(q[0] - 2, q[-1] + 4, 2.0) for q in ax]
    Y = bend(np.stack(np.meshgrid(*c, indexing='ij'), -1))
    out = np.zeros([len(q) // fine for q in ax], np.uint8)
    for k in range(out.shape[0]):
        X = np.stack(np.meshgrid(ax[0][k * fine:(k + 1) * fine], ax[1], ax[2], indexing='ij'))
        X = (X - np.array([q[0] for q in c])[:, None, None, None]) / 2
        g = at(v, np.stack([ni.map_coordinates(Y[..., i], X, order=1) for i in range(3)], -1))
        out[k] = g.reshape(fine, out.shape[1], fine, out.shape[2], fine).max((0, 2, 4))
    return out


def solid(P, I, box):
    """Which cells of a box lie inside a closed surface: along lines in three directions, by majority."""
    ax, votes = [q.ravel() for q in cells(box)], 0
    for d in range(3):
        u, v = [i for i in range(3) if i != d]
        turns = np.zeros([len(q) + (i == d) for i, q in enumerate(ax)], np.int32)
        for a, b, c in P[I]:
            i, j = (np.arange(*np.searchsorted(ax[k], [min(a[k], b[k], c[k]), max(a[k], b[k], c[k])])) for k in (u, v))
            area = (b[u] - a[u]) * (c[v] - a[v]) - (b[v] - a[v]) * (c[u] - a[u])
            if not len(i) or not len(j) or abs(area) < 1e-9:
                continue
            U, V = np.meshgrid(ax[u][i] - a[u], ax[v][j] - a[v], indexing='ij')
            s, t = (U * (c[v] - a[v]) - V * (c[u] - a[u])) / area, ((b[u] - a[u]) * V - (b[v] - a[v]) * U) / area
            m, n = np.nonzero((s >= 0) & (t >= 0) & (s + t <= 1))
            at_ = [0, 0, 0]
            at_[u], at_[v], at_[d] = i[m], j[n], np.searchsorted(ax[d], a[d] + s[m, n] * (b[d] - a[d]) + t[m, n] * (c[d] - a[d]))
            np.add.at(turns, tuple(at_), int(np.sign(area)))
        votes = votes + (np.take(np.cumsum(turns, d), range(len(ax[d])), d) != 0)
    return votes >= 2


def depth(m):
    """How far inside of a body its cells lie, below 0 how far outside of it (mm)."""
    return (ni.distance_transform_edt(m) - ni.distance_transform_edt(~m)) * ROOM - np.where(m, 0.5, -0.5) * ROOM


def rooms(v, bend, box, names):
    """The rooms (skull_cut.ROOMS) that lie in a box of the app's skull: {name: (field, its corner)}: how far inside of a room the cells lie,
    in 1/50 mm, and {name + '_bone': the same for its bone}. A room stays so far inside of its bone that a thin wall is left, but for the
    places where it opens."""
    g = ni.gaussian_filter(brightest(v, bend, box).astype(np.float32), 0.5)
    air = g <= np.clip(0.5 * ni.maximum_filter(g, 5), 32, 125)
    wide, seeds = ni.distance_transform_edt(air), np.zeros(air.shape, np.int32)
    X = np.stack(np.meshgrid(*(q.ravel() for q in cells(box)), indexing='ij'), -1)
    for n, name in enumerate(names, 1):
        for p in skull_cut.ROOMS[name].seeds:
            near = np.linalg.norm(X - p, axis=-1) < 0.7
            seeds[near & air] = n
    for p in skull_cut.OUTSIDE:
        seeds[(np.linalg.norm(X - p, axis=-1) < 0.7) & air] = len(names) + 1
    own = watershed(-wide, seeds, mask=air)                          # (two rooms part where the way between them is narrowest)
    out, bodies_ = {}, {}
    for n, name in enumerate(names, 1):
        room = skull_cut.ROOMS[name]
        if room.bone not in bodies_:
            P, I, lids = skull_cut.closed(*skull_cut.surface(skull_cut.SKULL, room.bone))
            bodies_[room.bone] = depth(solid(P * MM, I, box)), P[lids] * MM
        body, lids = bodies_[room.bone]
        open_ = np.any([((X > lo) & (X < hi)).all(-1) for lo, hi in room.opens], 0) & (body > -skull_cut.MOUTH) if room.opens else np.zeros(air.shape, bool)
        mine = (own == n) & ~np.any([((X > lo) & (X < hi)).all(-1) for lo, hi in room.shut], 0) if room.shut else own == n
        if open_.any() and len(lids):                                 # (the app's own opening is all of it the room's)
            on = np.einsum('tcx,wc->twx', lids, np.array([(a, b, 12 - a - b) for a in range(13) for b in range(13 - a)]) / 12)
            hub, lid = np.unique(lids[:, 2], axis=0, return_inverse=True)
            out_ = np.array([np.cross(lids[lid == k, 1] - lids[lid == k, 0], lids[lid == k, 2] - lids[lid == k, 0]).sum(0) for k in range(len(hub))])
            at_ = cKDTree(on.reshape(-1, 3)).query(X[open_])[1]
            off, up = X[open_] - on.reshape(-1, 3)[at_], (out_ / np.linalg.norm(out_, axis=1, keepdims=True))[lid[at_ // on.shape[1]]]
            high = (off * up).sum(1)
            mine[open_] |= (np.abs(high) < 1.0) & (np.linalg.norm(off - high[:, None] * up, axis=1) < 0.35)
        f = np.minimum(ni.gaussian_filter(depth(mine), 0.8), depth((body > 0) | open_) - skull_cut.LEAST)
        if not (f > 0).any():
            raise SystemExit(f'{name}: none of its seeds lies in a hollow of the scan')
        lab, _ = ni.label(f > 0)                                      # (one room: no crumbs beside it)
        sizes = np.bincount(lab.ravel())
        f = np.where((lab == 0) | (lab == 1 + sizes[1:].argmax()), f, -np.abs(f))
        lo, hi = (np.argwhere(f > 0).min(0) - 3).clip(0), np.argwhere(f > 0).max(0) + 4
        at_, corner = tuple(slice(a, b) for a, b in zip(lo, hi)), np.array(box[0]) + (lo + 0.5) * ROOM
        cut = f[at_]
        out[name] = np.clip(np.round(cut * 50), -127, 127).astype(np.int8), corner
        if room.opens:
            near = np.any([((X > lo - 2) & (X < hi + 2)).all(-1) for lo, hi in room.opens], 0)
            out[name + '_bone'] = np.clip(np.round(np.where(near, ni.gaussian_filter(body, 0.8), 9)[at_] * 50), -127, 127).astype(np.int8), corner
        print(f'  {name}: {(cut > 0).sum() * ROOM ** 3 / 1000:.2f} cm3', flush=True)
    return out


def main(folder, only):
    v, rng = values(folder), np.random.default_rng(3)
    held = dict(np.load(OUT)) if os.path.exists(OUT) else {}
    part, top = coarse(v)
    scan, app, air = outside(filled(part)), skin(rng), around(top)
    for name, view in skull_cut.SCANNED.items():
        if only and name not in only:
            continue
        print(name, flush=True)
        bend = Bend(scan, app, view.near, rng)
        for k, cut in view.cuts().items():
            face = spaces(v, air, bend, cut)
            held[k], held[k + '_size'] = np.packbits(face), np.array(face.shape)
        for box, names in view.boxes:
            for k, (f, corner) in rooms(v, bend, box, names).items():
                held[k], held[k + '_corner'] = f, corner
    np.savez_compressed(OUT, **held)
    print(os.path.getsize(OUT) // 1024, 'kB')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
