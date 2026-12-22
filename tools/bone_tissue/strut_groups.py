# Spongy bone whose struts run in groups along the lines of load (the femur's upper end). A group is given by a few curves
# traced from published sections; the struts between them, and the short ones that tie neighbours together, are worked out here.
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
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


def _longest(free):
    """The longest stretch of trues: (first, last), or None."""
    at = np.flatnonzero(np.diff(np.concatenate([[0], free.astype(int), [0]])))
    runs = list(zip(at[::2], at[1::2] - 1))
    return max(runs, key=lambda r: r[1] - r[0]) if runs else None


def group(guides, spacing, closest, beside=(), past=0.004):
    """The struts of one group: they run side by side and never cross. guides: curves of the group from its one edge to the
    other, each with the same number of points. The struts lie `spacing` apart where the group is widest; where two would lie
    nearer than `closest`, one of them runs into the other. beside: struts already drawn that these must not cross either.
    past: how far they run on beyond their ends (into the wall)."""
    G = np.array([_through(g, np.linspace(0, 1, 60)) for g in guides])
    fine = _through(G, np.linspace(0, 1, 12 * len(guides) + 1))
    width = np.cumsum([0.0] + [shapely.distance(shapely.points(b), LineString(a)).max() for a, b in zip(fine, fine[1:])])
    n = max(2, int(round(width[-1] / spacing)) + 1)
    curves = _through(G, np.interp(np.linspace(0, width[-1], n), width, np.linspace(0, 1, len(fine))))
    order, parts = [0, n - 1], [(0, n - 1)]                      # the group's two edges first, then always the middle of the widest gap
    while parts:
        a, b = parts.pop(0)
        if b - a > 1:
            order.append((a + b) // 2)
            parts += [(a, (a + b) // 2), ((a + b) // 2, b)]
    drawn, out = [LineString(c) for c in beside], {}
    for i in order:
        c = curves[i]
        d0, d1 = c[0] - c[1], c[-1] - c[-2]
        c = _even(np.vstack([c[0] + d0 / np.linalg.norm(d0) * past, c, c[-1] + d1 / np.linalg.norm(d1) * past]), closest / FINE)
        if drawn:
            run = _longest(shapely.distance(shapely.points(c), shapely.multilinestrings(drawn)) >= closest)
            if run is None or run[1] - run[0] < 3 * FINE:
                continue
            a, b = run
            pieces = [c[a:b + 1]]
            for end, own in ((a, c[max(0, a - 4 * FINE):a][::-1]), (b, c[b + 1:b + 1 + 4 * FINE])):
                if len(own):                                      # it runs into its neighbour over a length of four gaps
                    other = min(drawn, key=lambda q: q.distance(Point(c[end])))
                    w = np.linspace(0, 1, 4 * FINE + 1)[1:len(own) + 1, None]
                    w = w * w * (3 - 2 * w)
                    own = own * (1 - w) + _onto(other, own) * w
                    pieces = [own[::-1]] + pieces if end == a else pieces + [own]
            c = np.vstack(pieces)
        drawn.append(LineString(c))
        out[i] = c
    return [out[i] for i in sorted(out)]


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
