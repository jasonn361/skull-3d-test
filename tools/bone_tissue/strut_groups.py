# Spongy bone whose struts run in groups along the lines of load (the femur's upper end). A group is given by a few curves
# traced from published sections; the struts between them, and the short ones that tie neighbours together, are worked out here.
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring

FINE = 6                          # points of a strut per least gap


def _through(pts, u):
    """Places u (0 to 1) of a smooth curve through pts. pts: points, or whole curves with the same number of points."""
    p = np.asarray(pts, float)
    p = np.concatenate([[p[0] * 2 - p[1]], p, [p[-1] * 2 - p[-2]]])
    x = np.clip(np.asarray(u, float), 0, 1) * (len(p) - 3)
    k = np.minimum(x.astype(int), len(p) - 4)
    t = (x - k).reshape((-1,) + (1,) * (p.ndim - 1))
    a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def _even(c, step):
    line = LineString(c)
    n = max(3, int(round(line.length / step)) + 1)
    return shapely.get_coordinates(shapely.line_interpolate_point(line, np.linspace(0, 1, n), normalized=True))


def _onto(line, pts):
    return shapely.get_coordinates(shapely.line_interpolate_point(line, shapely.line_locate_point(line, shapely.points(pts))))


def _runs(free):
    """The stretches of trues: [(first, last)]."""
    at = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(free).astype(int), [0]])))
    return list(zip(at[::2], at[1::2] - 1))


def group(guides, spacing, closest, beside=(), past=0.004, join=4.0, inside=None):
    """The struts of one group: they run side by side and never cross. guides: curves of the group from its one edge to the
    other, each with the same number of points. The struts lie `spacing` apart where the group is widest; the rest as in
    joined()."""
    G = np.array([_through(g, np.linspace(0, 1, 60)) for g in guides])
    fine = _through(G, np.linspace(0, 1, 12 * len(guides) + 1))
    width = np.cumsum([0.0] + [shapely.distance(shapely.points(b), LineString(a)).max() for a, b in zip(fine, fine[1:])])
    n = max(2, int(round(width[-1] / spacing)) + 1)
    return joined(_through(G, np.interp(np.linspace(0, width[-1], n), width, np.linspace(0, 1, len(fine)))), closest, beside, past, join, inside)


def joined(curves, closest, beside=(), past=0.004, join=4.0, inside=None, walls=(), first=()):
    """Curves that lie side by side, as struts: where two would lie nearer than `closest`, one of them runs into the other,
    over a length of `join` such gaps. closest: one distance, or two for the struts' first and last points (so that they start
    wide apart and more and more join in on the way), or a function that gives it for every point of a curve. beside: struts
    already drawn that these must not cross either, or the walls (inside: the bone between these). walls: a bone's walls along
    which they run, half as near. first: the curves (their places in the list) that are drawn before the others, whole. past:
    how far they run on beyond their ends (into the wall)."""
    if not callable(closest):
        c0, c1 = np.broadcast_to(closest, 2)
        closest = lambda c: np.interp(np.linspace(0, 1, len(c)), [0.0, 0.75], [c0, c1])
    step, n = min(closest(np.asarray(c)).min() for c in curves) / FINE, len(curves)
    order, parts = [0, n - 1][:n], [(0, n - 1)]                  # the two at the edges first, then always the middle of the widest gap
    while parts:
        a, b = parts.pop(0)
        if b - a > 1:
            order.append((a + b) // 2)
            parts += [(a, (a + b) // 2), ((a + b) // 2, b)]
    order = list(first) + [i for i in order if i not in first]
    drawn, out = [LineString(c) for c in beside], []
    walls = [LineString(c) for c in walls]
    for i in order:
        c = np.asarray(curves[i])
        d0, d1 = c[0] - c[1], c[-1] - c[-2]
        c = _even(np.vstack([c[0] + d0 / np.linalg.norm(d0) * past, c, c[-1] + d1 / np.linalg.norm(d1) * past]), step)
        if i in first:
            drawn.append(LineString(c))
            out.append((i, 0, c))
            continue
        gap = closest(c)
        room = np.full(len(c), 9.0) if inside is None else np.where(shapely.contains_xy(inside, c), 9.0, 0.0)       # (its distance as a share of the gap)
        for others, share in ((drawn, 1.0), (walls, 0.5)):
            if others:
                room = np.minimum(room, shapely.distance(shapely.points(c), shapely.multilinestrings(others)) / gap / share)
        long_ = (join * gap / step).astype(int)                   # (the way on which it runs into a neighbour)
        runs = []
        for a, b in _runs(room >= 1):
            if runs and a - runs[-1][1] < 2 * long_[a]:           # only a short stretch is too narrow for it: it runs on through it,
                if room[runs[-1][1]:a].min() > 0.4:
                    runs[-1] = (runs[-1][0], b)
                    continue
                if b - a < runs[-1][1] - runs[-1][0]:             # or only the longer part is drawn
                    continue
                runs.pop()
            runs.append((a, b))
        new = []
        for a, b in runs:
            if b - a < 3 * FINE:
                continue
            pieces = [c[a:b + 1]]
            for end, own in ((a, c[:a][::-1]), (b, c[b + 1:])):
                m = long_[end]
                own = own[:m]
                if len(own):                                      # it runs into its neighbour
                    other = min(drawn + walls, key=lambda q: q.distance(Point(c[end])))
                    w = np.linspace(0, 1, m + 1)[1:len(own) + 1, None]
                    w = w * w * (3 - 2 * w)
                    own = own * (1 - w) + _onto(other, own) * w
                    pieces = [own[::-1]] + pieces if end == a else pieces + [own]
            new.append(np.vstack(pieces))
        drawn += [LineString(q) for q in new]
        out += [(i, k, q) for k, q in enumerate(new)]
    return [q for _, _, q in sorted(out, key=lambda t: t[:2])]


def between(curves):
    """The area a group fills: from its first strut to its last."""
    return shapely.make_valid(Polygon(np.vstack([curves[0], curves[-1][::-1]])))


def stop_at(curves, strut):
    """The curves up to where they meet a strut of another group, so that none of them ends free."""
    out = []
    for c in map(LineString, curves):
        hit = c.intersection(LineString(strut))
        d = c.length if hit.is_empty else max(c.project(p) for p in getattr(hit, 'geoms', [hit]))
        out.append(np.array(substring(c, 0, d).coords))
    return out


def rungs(curves, others, room, every, longest, rng):
    """Short struts between neighbours, about `every` apart and each fastened at both ends: from the curves across to the next
    strut or to the wall. others: the struts of the other groups; where one of them ties the two already, no rung is drawn."""
    wall = shapely.boundary(room)
    lines = [LineString(c) for c in list(curves) + list(others)] + [wall]
    tree = shapely.STRtree(lines)
    shapely.prepare(room)
    out, mids = [], []
    for i in range(len(curves)):
        line = lines[i]
        at = rng.uniform(0.2, 0.8) * every
        while at < line.length:
            p, a, b = shapely.get_coordinates([line.interpolate(at + h) for h in (0, -2e-4, 2e-4)])
            t = (b - a) / (np.linalg.norm(b - a) + 1e-15)
            for side in (1, -1):
                v = side * np.array([-t[1], t[0]]) + rng.uniform(-0.35, 0.35) * t
                v /= np.linalg.norm(v)
                ray = LineString([p + v * 3e-4, p + v * longest])
                hits = [(ray.intersection(lines[k]).distance(Point(p)), k) for k in tree.query(ray, predicate='intersects')]
                hits = [h for h in hits if h[0] > every * 0.1]    # (nearer: a strut that has run into this one)
                if not hits or not room.contains(Point(p)):
                    continue
                d, k = min(hits)
                mid = p + v * d / 2
                near = [j for j in tree.query(Point(mid).buffer(every * 0.5), predicate='intersects') if j not in (i, k, len(lines) - 1)]
                if d < every * 0.35 or near or any(np.linalg.norm(mid - m) < every * 0.62 for m in mids):
                    continue
                out.append(np.array([p, p + v * (d + (1e-3 if lines[k] is wall else 2e-4))]))
                mids.append(mid)
            at += rng.uniform(0.75, 1.25) * every
    return out


def end_group(bone, y_w, y_e, spacing, closest, rng, walls=None, place=None):
    """The struts of a bone's end: they run along the bone, spread with it under the whole joint surface, and more and more of
    them join in on the way there. bone: the room between the walls; y_w, y_e: the levels where the first ones begin and where
    the bone ends; closest: see group. walls(y): where the walls lie at a level (x of both), place(x, y): the x of a point on
    the bone itself: for a bent bone, which is worked out straightened."""
    x0, y0, x1, y1 = bone.bounds
    walls = walls or (lambda v: bone.intersection(LineString([(x0 - 1, v), (x1 + 1, v)])).bounds[::2])
    y = y_w + (y_e - y_w) * np.linspace(0, 1, 40)
    ab = np.array([walls(min(max(v, y0 + 0.001), y1 - 0.001)) for v in y])
    broad = int(np.argmax(ab[:, 1] - ab[:, 0]))                  # (past its broadest level an end only rounds off)
    ab[broad:] = ab[broad]
    ab = np.array([np.convolve(np.pad(q, 4, mode='edge'), np.ones(9) / 9, 'valid') for q in ab.T]).T
    guides = []
    for u in np.linspace(0.04, 0.96, 7):
        sway = np.interp(y, np.linspace(y.min(), y.max(), 7), rng.uniform(-0.3, 0.3, 7) * spacing)       # (uneven, as in the bone, not ruled)
        x = ab[:, 0] + (ab[:, 1] - ab[:, 0]) * u + np.convolve(np.pad(sway, 4, mode='edge'), np.ones(9) / 9, 'valid')
        guides.append(np.stack([place(x, y) if place else x, y], axis=1))
    return group(guides, spacing, closest, beside=[bone.exterior.coords], past=0.0, join=3.0, inside=bone)


def _field(bone, ring, value, h):
    """A smooth field over an area: along the edge it takes the values given (nan: none is given there, and the field's level
    lines meet the edge squarely). ring, value: points along the edge and their values. Returns the grid's corner, its
    values, and which of its squares lie in the area."""
    x0, y0, x1, y1 = bone.bounds
    corner = np.array([x0, y0]) - 3.5 * h
    nx, ny = int((x1 - x0) / h) + 8, int((y1 - y0) / h) + 8
    X, Y = np.meshgrid(corner[0] + h * np.arange(nx), corner[1] + h * np.arange(ny), indexing='ij')
    into = shapely.contains_xy(bone, X, Y)
    tree = shapely.STRtree(shapely.points(ring))
    ways = ((1, 0), (-1, 0), (0, 1), (0, -1))
    links, own, pull = [], np.zeros(X.shape), np.zeros(X.shape)
    for d in ways:
        near = np.roll(into, (-d[0], -d[1]), (0, 1))
        links.append(into & near)
        i, j = np.nonzero(into & ~near)
        v = value[tree.nearest(shapely.points(X[i, j] + d[0] * h / 2, Y[i, j] + d[1] * h / 2))]
        ok = ~np.isnan(v)
        np.add.at(own, (i[ok], j[ok]), 2.0)
        np.add.at(pull, (i[ok], j[ok]), 2.0 * v[ok])
    own += sum(k.astype(float) for k in links)
    own[~into] = 1.0
    times = lambda u: own * u - sum(np.roll(u, (-d[0], -d[1]), (0, 1)) * k for d, k in zip(ways, links))
    u = np.where(into, 0.5, 0.0)                                 # (conjugate gradients)
    r = np.where(into, pull - times(u), 0.0)
    z = r / own
    p, rz = z, (r * z).sum()
    for _ in range(4000):
        if rz < 1e-12:
            break
        q = times(p)
        a = rz / (p * q).sum()
        u, r = u + a * p, r - a * q
        z = r / own
        rz, old = (r * z).sum(), rz
        p = z + rz / old * p
    known, u = into.copy(), u.copy()
    for _ in range(3):                                           # a few squares past the edge, for reading it off there
        n = sum(np.roll(known, d, (0, 1)).astype(float) for d in ways)
        m = sum(np.roll(np.where(known, u, 0.0), d, (0, 1)) for d in ways)
        new = ~known & (n > 0)
        u[new] = m[new] / n[new]
        known |= new
    return corner, u, into


def _starts(edge, bears, bone, at):
    """Points of the stretch of an outline that bears the load, at the lengths `at` along it, and the directions into the bone."""
    line = LineString(edge[bears[0]:bears[-1] + 1])
    xy = lambda d: shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(d, 0, line.length)))
    t = xy(at + 1e-3) - xy(at - 1e-3)
    n = np.stack([-t[:, 1], t[:, 0]], axis=1) / np.linalg.norm(t, axis=1)[:, None]
    m = len(at) // 2
    return xy(at), n if shapely.contains_xy(bone, *(xy(at)[m] + 5e-4 * n[m])) else -n


def _follow(bone, corner, u, h, pts, into):
    """The level lines of a field (see _field) from points of the area's edge (into: the directions into it) to the edge's other side."""
    def read(q, pts):
        x = (pts - corner) / h
        i = np.clip(x.astype(int), 0, np.array(q.shape) - 2)
        f = x - i
        return ((q[i[:, 0], i[:, 1]] * (1 - f[:, 0]) + q[i[:, 0] + 1, i[:, 1]] * f[:, 0]) * (1 - f[:, 1])
                + (q[i[:, 0], i[:, 1] + 1] * (1 - f[:, 0]) + q[i[:, 0] + 1, i[:, 1] + 1] * f[:, 0]) * f[:, 1])
    gx, gy = np.gradient(u, h)
    def way(pts):                                                # along the level lines, the lower values on the left
        d = np.stack([read(gy, pts), -read(gx, pts)], axis=1)
        return d / (np.linalg.norm(d, axis=1)[:, None] + 1e-12)
    pts = pts + 4 * h * into                                     # (clear of the squares at the edge)
    sign = np.sign((way(pts) * into).sum(1))[:, None]
    paths = [list(np.linspace(p - 8 * h * q, p, 9)) for p, q in zip(pts, way(pts) * sign)]        # (straight on through the edge)
    on, step = shapely.contains_xy(bone, pts), h * 0.75
    for _ in range(int(2 * bone.length / step)):
        if not on.any():
            break
        i = np.flatnonzero(on)
        half = pts[i] + sign[i] * way(pts[i]) * step / 2
        pts[i] = pts[i] + sign[i] * way(half) * step
        for k in i:
            paths[k].append(pts[k].copy())
        on[i] = shapely.contains_xy(bone, pts[i])
    return [np.array(p) for p in paths if len(p) > 15]


def lines_of_load(bone, edge, value, spacing, rng, h=4e-4):
    """The curves along which the struts of a bone's end run: square to the surface that bears the load, side by side along
    the walls. bone: the room between the walls there. edge: points along its outline, from the one wall over the end to the
    other. value: the walls' values, 0 and 1; nan where the surface bears the load. The curves begin on that surface, about
    `spacing` apart, and run up to the area's other side."""
    corner, u, into = _field(bone, edge, value, h)
    bears = np.flatnonzero(np.isnan(value))
    long_ = LineString(edge[bears[0]:bears[-1] + 1]).length
    n = max(2, int(round(long_ / spacing)))
    at = (np.arange(n) + 0.5 + rng.uniform(-0.1, 0.1, n)) / n * long_
    rim = np.array([0.03, 0.12, 0.25]) / n * long_               # (some close to its rim: they fill the bulges beside the joint)
    return _follow(bone, corner, u, h, *_starts(edge, bears, bone, np.concatenate([rim, at, long_ - rim[::-1]])))


def lines_through(bone, levels, h=4e-4, step=5e-4, near=0.004, above=0.5):
    """The curves along which the struts of a small bone run from its upper end to its lower one, side by side along its walls:
    one for every level (0: the left wall, 1: the right one). The upper end is what faces up above that share of the height."""
    p = shapely.get_coordinates(shapely.segmentize(shapely.geometry.polygon.orient(bone, -1).exterior, step))[:-1]
    p = np.roll(p, -int(np.argmin(p[:, 1])), axis=0)             # clockwise from the lowest point: left wall, upper end, right wall
    k = int(near / step)
    d = np.roll(p, -k, axis=0) - np.roll(p, k, axis=0)
    faces = d[:, 0] / np.linalg.norm(d, axis=1)
    middle, at = (p[:, 1].min() + p[:, 1].max()) / 2, np.arange(len(p))
    up, down = np.flatnonzero((faces > 0.7) & (p[:, 1] > p[:, 1].min() + above * np.ptp(p[:, 1]))), (faces < -0.7) & (p[:, 1] < middle)
    left, right = np.flatnonzero(down & (at < up[0])), np.flatnonzero(down & (at > up[-1]))
    value = np.where(at < up[0], 0.0, 1.0)
    value[up[0]:up[-1] + 1] = np.nan
    value[:left[-1] + 1 if len(left) else 0] = np.nan
    value[right[0] if len(right) else len(p):] = np.nan
    corner, u, into = _field(bone, p, value, h)
    long_ = LineString(p[up[0]:up[-1] + 1]).length
    at = np.linspace(0, long_, 400)
    pts, n = _starts(p, up, bone, at)
    ij = np.round((pts + 3 * h * n - corner) / h).astype(int)
    there = np.maximum.accumulate(u[ij[:, 0], ij[:, 1]])
    return _follow(bone, corner, u, h, *_starts(p, up, bone, np.interp(levels, there + 1e-9 * at, at)))


def end_edge(bone, y_w, end, loaded, aside=0.26, step=5e-4, near=0.004):
    """A bone's end beyond the level y_w (end: 1 the upper one, -1 the lower one): the room between its walls, the outline
    from the left wall over the end to the right one, and the values lines_of_load wants there: 0 along the left wall, 1
    along the right one, nan on the surface that bears the load: from the first place to the last where it faces the end or
    where joint cartilage (loaded) lies on it (aside: the cosine of the angle by which this may look away from the end, so
    that a small facet on the bone's side does not count; -1 for a joint surface that reaches round to the side)."""
    x0, y0, x1, y1 = bone.bounds
    zone = bone.intersection(box(x0 - 1, y_w, x1 + 1, y1 + 1) if end > 0 else box(x0 - 1, y0 - 1, x1 + 1, y_w))
    zone = max(getattr(zone, 'geoms', [zone]), key=lambda g: g.area)
    p = shapely.get_coordinates(shapely.segmentize(shapely.geometry.polygon.orient(zone, -end).exterior, step))[:-1]
    cut = np.abs(p[:, 1] - y_w) < 1e-7
    p = np.roll(p, -int(np.flatnonzero(cut & ~np.roll(cut, -1))[0]), axis=0)        # from the last point of the cut across the shaft
    p = p[:int(np.flatnonzero(np.abs(p[1:, 1] - y_w) < 1e-7)[0]) + 2]
    k = int(near / step)
    q = np.pad(p, ((k, k), (0, 0)), mode='edge')
    d = q[2 * k:] - q[:-2 * k]
    faces = d[:, 0] / np.linalg.norm(d, axis=1)
    bears = np.flatnonzero((faces > 0.7) | (faces >= aside) & (shapely.distance(shapely.points(p), loaded) < near))
    value = np.where(np.arange(len(p)) < bears[0], 0.0, 1.0)
    value[bears[0]:bears[-1] + 1] = np.nan
    return zone, p, value


def end_struts(bone, y_w, end, past, loaded, sp, rng, aside=0.26):
    """The struts of a bone's end beyond the level y_w in its marrow cavity (end: 1 the upper one, -1 the lower one): about
    1.8 sp apart on the joint surface, running into each other on the way to the cavity, at least 2.2 sp apart where it ends,
    `past` beyond y_w. loaded, aside: see end_edge."""
    zone, edge, value = end_edge(bone, y_w, end, loaded, aside)
    far = np.abs(edge[:, 1] - y_w).max()
    closest = lambda c: np.interp(np.abs(c[:, 1] - y_w), [past, past + 0.6 * (far - past)], [sp * 2.2, sp * 0.9])
    lines = [c[::-1] for c in lines_of_load(zone, edge, value, sp * 1.8, rng)]
    return joined(lines, closest, past=0.0, join=3.0, walls=[edge[a:b + 1] for a, b in _runs(~np.isnan(value)) if b > a])


def closing(room, struts, canal, stretches, st, rng):
    """The struts that close the marrow cavity: one across every gap through which it would run on past the end of a stretch
    (from, to), somewhere in that stretch, so that it ends unevenly. Struts are st wide."""
    canal = canal.buffer(1e-6)
    out = []
    for from_, to in stretches:
        side = 1 if to > from_ else -1
        low, high = sorted((from_ - side * 0.02, to + side * 1e-4))
        band = box(-1, low, 1, high)
        free = room.intersection(band).difference(struts.difference(canal))
        across = lambda g, v: [q for q in getattr(g.intersection(LineString([(-1, v), (1, v)])), 'geoms', [g.intersection(LineString([(-1, v), (1, v)]))]) if q.length > 0]
        for _ in range(80):
            open_ = [g for g in getattr(free, 'geoms', [free]) if g.geom_type == 'Polygon' and g.intersects(canal)]
            gaps = [(g, q) for g in open_ for q in across(g, to) if q.length > 0.2 * st]
            if not gaps:
                break
            g, q = gaps[0]
            v = rng.uniform(*sorted((from_, to)))
            at = max(across(g, v) or [q], key=lambda r: min(r.bounds[2], q.bounds[2]) - max(r.bounds[0], q.bounds[0]))
            a, _, b, _ = at.bounds
            v, lean = at.bounds[1], rng.uniform(-0.3, 0.3) * (b - a)
            tie = LineString([(a - st, v - lean / 2), (b + st, v + lean / 2)]).buffer(st * 0.4, cap_style=2)
            out.append(tie)
            free = free.difference(tie)
    return out
