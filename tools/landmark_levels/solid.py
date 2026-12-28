"""A part of the app's detailed model as the rules of shapes.py ask it: points spread evenly over it, cuts through it, rays
at it. A rule says which of the points belong to a landmark; outline() turns that into an area with a smooth border, which
tools/cartilage/repaint.py then lays on the triangles of every level of detail."""
import json, os, sys
from functools import cached_property
import numpy as np
import shapely
import trimesh
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, grey_closing
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cartilage'))
import repaint as P  # noqa: E402
from articular import Scene  # noqa: E402
from repaint import B  # noqa: E402

STEP = 0.0005       # m: the points lie about this far apart
FACE = 0.003        # m: points that face opposite ways count as this far apart to either side
RING = 24           # the points round a point that are asked with it
FAR = 0.05          # m: an area's border is not looked for further off than this
MADE = {}
VIEWS = {'outside': ((-1, 0, 0), (2, 1)), 'inside': ((1, 0, 0), (2, 1)), 'below': ((0, -1, 0), (0, 2)), 'above': ((0, 1, 0), (0, 2)),
         'front': ((0, 0, 1), (0, 1)), 'behind': ((0, 0, -1), (0, 1))}    # (of a part of the right side: where the eye is, the two axes it reads)


def rewrite(d, p):
    """Lists and dictionaries of a shared file in the layout it has: one line or indented, its separators, its last newline."""
    old = open(os.path.join(B.ROOT, p), encoding='utf-8').read()
    how = {'indent': len(old.split('\n', 2)[1]) - len(old.split('\n', 2)[1].lstrip())} if old.count('\n') > 1 else {'separators': (',', ':')} if ' ' not in old[:14] else {}
    with open(os.path.join(B.ROOT, p), 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, **how) + ('\n' if old.endswith('\n') else ''))


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-30)


def along(line, step):
    """Points a step apart along a line of places."""
    k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; x = np.linspace(0, k[-1], max(2, round(k[-1] / step) + 1))
    return np.column_stack([np.interp(x, k, line[:, i]) for i in range(3)])


def calmed(line, over):
    """A line of places without its jitter (over about so many of them); its ends stay on their course."""
    n = min(3 * over, len(line) - 1); q = np.vstack([2 * line[0] - line[1:n + 1][::-1], line, 2 * line[-1] - line[-n - 1:-1][::-1]])
    return gaussian_filter1d(q, over, axis=0)[n:n + len(line)]


def soft(page, name, step=0.0007):
    """Points all over a muscle, a ligament or a nerve of a page's right side."""
    kind = {'muscle': '_muscles', 'lig': '_ligaments', 'nerve': '_nerves'}[name.split('.')[0]]; return Solid(B.meshes(page + kind, 'full')[name + '_r'], step).p


class Solid:
    """One part of a model: p its points, n the way it faces there, a the surface (m2) each stands for."""

    def __init__(self, bone, step=STEP):
        self.v, self.f, self.mesh, self.step = bone['v'], bone['f'], bone['mesh'], step
        self.tri, self.w, self.a = P.points_on(self.v, self.f, step); T = self.v[self.f]
        self.p = np.einsum('ij,ijk->ik', self.w, T[self.tri]); self.n = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))[self.tri]
        self.tree = cKDTree(np.column_stack([self.p, self.n * FACE])); self._ring = self._scene = None

    @classmethod
    def of(cls, page, part, step=STEP):
        """A part of a page's detailed model (made once for each distance between its points)."""
        if (page, part, step) not in MADE:
            MADE[page, part, step] = cls(B.meshes(page, 'full')[part], step)
        return MADE[page, part, step]

    @cached_property
    def tree_of_places(self):
        return cKDTree(self.p)

    @property
    def ring(self):
        """For each point the points round it that face nearly the same way, itself first: how far, which."""
        if self._ring is None:
            self._ring = self.tree.query(self.tree.data, k=RING)
        return self._ring

    def painted(self, mark):
        """Which points lie in an area as it is stored for this model."""
        return (self.w * P.stored(mark, self.f)[self.tri]).sum(1) < 0

    def cast(self, o, d):
        """Rays from the points o along d: how far to the first surface (inf: none), the triangle hit."""
        if self._scene is None:
            self._scene = Scene([('it', self.v, self.f)])
        o, d = np.broadcast_arrays(np.atleast_2d(o).astype(float), np.atleast_2d(d).astype(float)); t, k = self._scene.cast(o.copy(), d.copy())
        return np.where(k >= 0, t, np.inf), k

    def cuts(self, o, n):
        """The pieces of a cut through the part: for each its size (m2), its middle, its outline (a flat shape), and what
        takes points into that shape's plane."""
        s = self.mesh.section(plane_origin=o, plane_normal=n)
        if s is None:
            return []
        flat, back = s.to_2D(); back = np.asarray(back)
        return [(g.area, (back @ [g.centroid.x, g.centroid.y, 0, 1])[:3], g, np.linalg.inv(back)) for g in flat.polygons_full if g is not None]

    def course(self, start, way, step=0.003):
        """The line through the middles of a long part's cuts, from a place at one end on: each cut stands square to the way the
        line has gone so far."""
        c, d, out = np.asarray(start), unit(np.asarray(way)), [np.asarray(start)]
        while True:
            to = c + d * step; middles = [mid for _, mid, _, _ in self.cuts(to, d)]; new = min(middles, key=lambda x: np.linalg.norm(x - to), default=None)
            if new is None or np.linalg.norm(new - to) > 4 * step or (new - c) @ d < step / 4:
                return np.array(out)
            d = unit(0.4 * d + 0.6 * unit(new - c)); c = new; out.append(c)

    def ridge(self, line, side=0.010, reach=0.008, step=0.0025, rounds=5, start=None):
        """The edge between two faces of the part, found from a line of places somewhere near it: on every cut across the
        line the place, no further off than reach, where the outline has turned half the way it turns from this far before
        to this far behind (side). start: a place the edge begins at."""
        line = along(line, step); d = 0.0004; w = round(side / d); r = round(reach / d)
        for _ in range(rounds):
            u = unit(np.gradient(line, axis=0)); new = line.copy()
            for j, (o, way) in enumerate(zip(line, u)):
                best = None
                for _, _, shape, to in self.cuts(o, way):
                    c = np.asarray(shape.exterior.coords); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; x = np.arange(0, k[-1], d)
                    if len(x) > 2 * w + 40:
                        z = np.column_stack([gaussian_filter1d(np.interp(x, k, c[:, i]), 0.0015 / d, mode='wrap') for i in (0, 1)]); off = np.linalg.norm(z - (to @ np.append(o, 1))[:2], axis=1)
                        if best is None or off.min() < best[0]:
                            best = off.min(), np.roll(z, len(z) // 2 - off.argmin(), axis=0), to
                if best:
                    _, z, to = best; n = len(z) // 2; v = np.roll(z, -1, 0) - np.roll(z, 1, 0); turn = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
                    half = (turn[n - w - 10:n - w + 11].mean() + turn[n + w - 10:n + w + 11].mean()) / 2; k = n - r + np.abs(turn[n - r:n + r] - half).argmin()
                    new[j] = (np.linalg.inv(to) @ [*z[k], 0, 1])[:3]
            if start is not None:
                new[0] = start
            line = along(calmed(new, 2), step)
        return line

    def side(self, line):
        """How far each point lies to the left of a line on the part, seen from outside with the line running up (m; right:
        below nought)."""
        line = along(line, 0.001); u = unit(np.gradient(line, axis=0)); n = self.n[self.tree_of_places.query(line)[1]]; left = unit(np.cross(gaussian_filter1d(n, 4, axis=0), u))
        i = cKDTree(line).query(self.p)[1]; return ((self.p - line[i]) * left[i]).sum(1)

    def seen(self, o):
        """Which points a place outside the part sees: they face it and nothing lies between."""
        d = np.asarray(o) - self.p; far = np.linalg.norm(d, axis=1); d /= far[:, None]; on = np.where((d * self.n).sum(1) > 0.02)[0]
        out = np.zeros(len(self.p), bool); out[on] = self.cast(self.p[on] + self.n[on] * 1e-5, d[on])[0] > far[on]; return out

    def strip(self, line, wide):
        """The points no further than this from a line of places."""
        return self.near(along(line, 0.0003), wide)

    def near(self, q, gap):
        """Which points lie within a gap of these places."""
        return cKDTree(q).query(self.p, distance_upper_bound=gap)[0] < gap

    def onto(self, line):
        """The places of the part nearest to these."""
        return trimesh.proximity.closest_point(self.mesh, np.asarray(line, float))[0]

    def framed(self, view, outline, turn=0.0, seen=True):
        """The points inside an outline (mm) drawn on a view of the part ('outside', 'inside': z and y; 'below', 'above': x and
        z; 'front', 'behind': x and y), as far as they face the eye by more than this cosine (None: any way) and are seen."""
        d, axes = VIEWS[view]; q = self.p[:, axes] * 1000; on = shapely.contains_xy(shapely.Polygon(outline), q[:, 0], q[:, 1])
        if turn is not None:
            on &= self.n @ np.array(d, float) > turn
        if seen and on.any():
            i = np.where(on)[0]; on[i] = np.isinf(self.cast(self.p[i] + self.n[i] * 1e-5, np.array(d, float))[0])
        return on

    def traced(self, view, line, step=0.0004, eye=None):
        """A line (mm) drawn on such a view, laid on what is seen there. eye: where the view starts (m, on its own axis; far
        outside the part, if not given)."""
        d, axes = VIEWS[view]; d = np.array(d, float); q = np.zeros((len(line), 3)); q[:, axes] = np.array(line, float) / 1000; q = along(q, step)
        free = np.abs(d) > 0.5; q[:, free] = (self.v.mean(0) + 0.3 * d)[free] if eye is None else eye; t = self.cast(q, -d)[0]; on = np.isfinite(t); q = q[on] - d * t[on, None]
        return self.joined(*np.split(q, np.where(np.linalg.norm(np.diff(q, axis=0), axis=1) > 3 * step)[0] + 1))

    def joined(self, *lines):
        """Lines on the part made one: each is led on over the part to where the next one begins."""
        out = [lines[0]]
        for a, b in zip(lines, lines[1:]):
            out += [self.onto(along(np.array([a[-1], b[0]]), 0.0003)), b]
        return np.vstack(out)

    def grown(self, mask, by, over=False):
        """A set of points with all that lies no further than this from it along the surface, not through a thin part; over:
        round its sharp edges too."""
        if not mask.any():
            return mask
        r, k = self.ring; on = np.where(cKDTree(self.p[mask]).query(self.p, distance_upper_bound=by * 1.2)[0] < np.inf)[0]; at = np.full(len(self.p), -1); at[on] = np.arange(len(on))
        a = np.repeat(np.arange(len(on)), 9); b = at[k[on, :9]].ravel(); ok = (b >= 0) & (a != b); a, b = a[ok], b[ok]
        if over:
            pair = cKDTree(self.p[on]).query_pairs(1.2 * self.step, output_type='ndarray'); a, b = np.r_[a, pair[:, 0]], np.r_[b, pair[:, 1]]
        a, b = np.divmod(np.unique(np.minimum(a, b) * len(on) + np.maximum(a, b)), len(on)); d = np.linalg.norm(self.p[on[a]] - self.p[on[b]], axis=1); ok = d < 4 * self.step
        s = np.where(mask[on])[0]; n = len(on)          # (one place more, joined to all of the set)
        way = coo_matrix((np.r_[np.maximum(d[ok], 1e-7), np.full(len(s), 1e-9)], (np.r_[a[ok], np.full(len(s), n)], np.r_[b[ok], s])), shape=(n + 1,) * 2).tocsr()
        out = mask.copy(); out[on[dijkstra(way, indices=n, directed=False, limit=by)[:n] <= by]] = True; return out

    def closed(self, mask, by, over=True):
        """A set of points with the bays and slits narrower than twice this filled."""
        return ~self.grown(~self.grown(mask, by, over), by, over)

    def trough(self, line, side=0.010, size=0.007, step=0.002, calm=3):
        """The deepest course of a groove near a line of places: on every cut across the line the middle of what lies deepest
        below the surface round it (size), no further off than side."""
        line = along(self.onto(along(np.asarray(line, float), step)), step); u = unit(np.gradient(line, axis=0)); near = np.where(self.near(line, side * 1.2))[0]; deep, out = np.full(len(self.p), -1.0), []
        for a, j in zip(near, self.tree_of_places.query_ball_point(self.p[near], size)):
            j = np.array(j); j = j[self.n[j] @ self.n[a] > 0.3]; deep[a] = (self.p[j].mean(0) - self.p[a]) @ self.n[a]
        for o, way in zip(line, u):
            d = self.p[near] - o; on = near[(np.abs(d @ way) < step) & (np.linalg.norm(d, axis=1) < side)]
            if len(on):
                w = np.clip(deep[on] - deep[on].max() + 0.00015, 0, None); out.append((self.p[on] * w[:, None]).sum(0) / w.sum())
        return calmed(np.array(out), calm)

    def shared(self, walls, seeds, wide=0.001):
        """The part divided along lines on it: for each name the ground round its places (seeds) up to the lines."""
        bar = self.near(np.vstack(walls), wide); at = self.pieces(~bar); own = np.full(len(self.p), -1); free = np.where(~bar)[0]; t = cKDTree(self.p[free])
        for j, places in enumerate(seeds.values()):
            for i in t.query(np.array(places) / 1000)[1]:
                if own[free[i]] not in (-1, j):
                    sys.exit(f'no closed line between {list(seeds)[own[free[i]]]} and {list(seeds)[j]}')
                own[at == at[free[i]]] = j
        left = own < 0; q = self.tree.data; own[left] = own[~left][cKDTree(q[~left]).query(q[left])[1]]
        return {name: own == j for j, name in enumerate(seeds)}

    def looks_at(self, q, gap, turn=0.3, touch=0):
        """Which points have one of these places in front of them, no further off than a gap: the way to the nearest one and
        the way the part faces there differ by less than this cosine says. Where the two (nearly) touch, no way is asked for."""
        d, i = cKDTree(q).query(self.p); return (d < gap) & (((q[i] - self.p) * self.n).sum(1) > turn * d) | (d < touch)

    def beyond(self, place, way, start, among=True):
        """The piece of the part (or of these points of it) that lies beyond a plane through this place, square to this way,
        and holds the start."""
        m = ((self.p - place) @ way > 0) & among; at = self.pieces(m); i = np.where(m)[0]; return at == at[i[np.linalg.norm(self.p[i] - start, axis=1).argmin()]]

    def pit(self, view, wide, deep, among):
        """Which of these points lie, on a view of the part, in a hollow no wider than this and deeper than that below the rims
        round it (m)."""
        d, axes = VIEWS[view]; d = np.array(d, float); on = np.where(among & (self.n @ d > 0.05))[0]; on = on[np.isinf(self.cast(self.p[on] + self.n[on] * 1e-5, d)[0])]
        s = 1.2 * self.step; q = self.p[on][:, axes]; ij = tuple(np.round((q - q.min(0) + wide) / s).astype(int).T); r = round(wide / s); high = np.full([x.max() + r + 1 for x in ij], -np.inf)
        np.maximum.at(high, ij, self.p[on] @ d); bare = np.isinf(high); high = high[tuple(distance_transform_edt(bare, return_indices=True)[1])]
        x = np.arange(-(r // 2), r // 2 + 1); out = np.zeros(len(self.p), bool); out[on] = (grey_closing(high, footprint=np.hypot(*np.meshgrid(x, x)) <= r / 2) - high)[ij] > deep; return out

    def hollow(self, i, size=0.004):
        """How deep these points lie below the surface round them (m, the mean over this distance; below nought: they stand out)."""
        return np.array([(self.p[j].mean(0) - self.p[a]) @ self.n[a] for a, j in zip(i, self.tree_of_places.query_ball_point(self.p[i], size))])

    def on_ray(self, o, d):
        """Where rays from inside the part leave it."""
        t = self.cast(o, d)[0]; return np.asarray(o) + np.asarray(d) * t[:, None]

    def pieces(self, mask):
        """The separate pieces of a set of points: a number for each point (-1 outside)."""
        i = np.where(mask)[0]; at = np.full(len(mask), -1); at[i] = np.arange(len(i)); r, k = self.ring
        k = np.where(r[i, :9] < 4 * self.step, k[i, :9], i[:, None]); a, b = np.repeat(np.arange(len(i)), k.shape[1]), at[k].ravel(); on = b >= 0
        out = np.full(len(mask), -1)
        out[i] = connected_components(coo_matrix((np.ones(on.sum()), (a[on], b[on])), shape=(len(i),) * 2), directed=False)[1]
        return out

    def tidy(self, mask, piece=0.0, hole=0.0, largest=False, inside=False):
        """A set of points without its pieces smaller than a size and without holes smaller than another (m2); largest: only
        its largest piece. inside: what goes on round an edge of the part is no hole (the narrow side of a thin band, which
        is a piece of its own because it faces another way)."""
        for on, least in ((mask, piece), (None, hole)):
            s = on if on is not None else ~mask; at = self.pieces(s)
            if not s.any():
                continue
            size = np.bincount(at[s], self.a[s]); drop = size < least
            if on is None:                              # (a hole lies in the area: a loose tip of the part is none)
                r, k = self.ring; edge = s & ((r < 3 * self.step) & mask[k]).any(1); drop &= np.isin(np.arange(len(size)), at[edge])
                if inside and drop.any():
                    i = np.where(s & drop[at])[0]; near = self.tree_of_places.query_ball_point(self.p[i], 1.6 * self.step)
                    drop[[at[j] for j, x in zip(i, near) if (s[x] & (at[x] != at[j])).any()]] = False
            elif largest:
                drop = np.arange(len(size)) != size.argmax()
            gone = s & drop[at]; mask = mask & ~gone if on is not None else mask | gone
        return mask

    def evened(self, mask, soft):
        """How much of the surface round each point (over about this distance, m) lies in a set of points: 1 all, 0 none; and
        the points close to the set's border, where it was asked."""
        r, k = self.ring; at = np.where((mask[k] != mask[:, None]).any(1))[0]; s = mask.astype(float)
        if not len(at):
            sys.exit('an area without a border: nothing or all of the part')
        i = np.where(cKDTree(self.p[at]).query(self.p, distance_upper_bound=3 * soft + 4 * self.step)[0] < np.inf)[0]
        wide = 1.6 * self.step; w = np.exp(-r[i] ** 2 / (2 * wide ** 2)) * self.a[k[i]]; w /= w.sum(1)[:, None]
        for _ in range(max(1, round((soft / wide) ** 2))):
            t = s.copy(); t[i] = (w * s[k[i]]).sum(1); s = t
        return s, i

    def even(self, mask, soft):
        """The same set without tongues and bays narrower than about this (m)."""
        return self.evened(mask, soft)[0] > 0.5 if mask.any() else mask

    def opposite(self, mask, thick, gap=0.0015):
        """Which points have one of these on the other side of the bone, straight through and no further off than thick."""
        t = self.cast(self.p - self.n * 1e-5, -self.n)[0]; i = np.where(t < thick)[0]; out = np.zeros(len(self.p), bool)
        out[i] = cKDTree(self.p[mask]).query(self.p[i] - self.n[i] * t[i, None], distance_upper_bound=gap)[0] < gap
        return out

    def only(self, i):
        """The same part with some of its points alone, as if the rest of it were not there."""
        out = object.__new__(type(self)); out.v, out.f, out.mesh, out.step = self.v, self.f, self.mesh, self.step
        out.tri, out.w, out.a, out.p, out.n = (x[i] for x in (self.tri, self.w, self.a, self.p, self.n))
        out.tree = cKDTree(np.column_stack([out.p, out.n * FACE])); out._ring = out._scene = None; return out

    def outline(self, mask, soft=0.001):
        """The area of these points as repaint.fit() asks for it: the box it lies in, and a function of places and the way
        the part faces there: how far they are from its border (below nought inside). soft: the border is evened out over
        about this much (m)."""
        s, i = self.evened(mask, soft); return self.outlined(s - 0.5, i)

    def outlined(self, s, i):
        """The same for the points whose number lies above nought. i: the points close to that border."""
        r, k = self.ring; a = np.repeat(i, RING); b = k[i].ravel(); on = (s[a] < 0) != (s[b] < 0); a, b = a[on], b[on]; x = (-s[a] / (s[b] - s[a]))[:, None]
        line = cKDTree(np.column_stack([self.p[a] + (self.p[b] - self.p[a]) * x, unit(self.n[a] * (1 - x) + self.n[b] * x) * FACE]))
        inside = s > 0; box = (self.p[inside].min(0), self.p[inside].max(0))

        def far(x, n):
            y = np.column_stack([x, n * FACE]); d, j = self.tree.query(y, k=6); w = 1 / (d ** 2 + self.step ** 2)
            return np.where((w * s[j]).sum(1) / w.sum(1) > 0, -1, 1) * np.minimum(line.query(y, distance_upper_bound=FAR)[0], FAR)
        return [box], far


def polygon_near(shape, back, x, gap):
    """Which places (m) lie within a gap of the outline of a cut."""
    q = np.column_stack([x, np.ones(len(x))]) @ back.T
    return shapely.distance(shape.boundary, shapely.points(q[:, 0], q[:, 1])) < gap
