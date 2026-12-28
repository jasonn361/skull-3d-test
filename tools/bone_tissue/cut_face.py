# The layers of a cut face, fitted to each other: where the marrow lies between the struts of the spongy bone and where it
# runs together in the marrow cavity, and all layers drawn with fewer points in such a way that two that meet keep one
# border between them (no layer lies on another, and no gap opens through which one would look into the half bone).
import numpy as np
import shapely
from shapely import make_valid, set_precision
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import polygonize, unary_union

from geom import prism

DEEP = 0.0008                     # how far (m) the layers of a cut face reach into the half bone (the marrow's face lies at 0.6 mm)
GRID = 1e-7                       # the borders of the layers are worked out on a common grid (m)


def _polys(g):
    return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and not q.is_empty]


def _area(g):
    """Only the polygons of a shape (cutting one along another's edge leaves lines and points behind)."""
    return MultiPolygon(_polys(g))


def _filled(g):
    return unary_union([Polygon(q.exterior) for q in _polys(g)])


def _clean(g):
    g = set_precision(g, GRID)
    return unary_union([q for q in _polys(g) if q.area > 1e-9])


def marrow(room, struts, canal, st):
    """The marrow: the closed spaces between the struts of the spongy bone (st: the width of a strut), and the marrow cavity
    with its lining, which is the canal (canal: where that runs, free of struts) together with every space that is open to
    it. So the cavity ends at the last whole meshes of the spongy bone, and its lining lies on bone all along.
    room: what the wall and the epiphyseal line leave free. Returns (cavity, spaces)."""
    room, canal = set_precision(room, GRID), set_precision(canal, GRID)
    struts = set_precision(struts.intersection(room).difference(canal), GRID)
    struts = struts.buffer(-0.17 * st, join_style=2).buffer(0.17 * st, join_style=2)      # (a sliver along the wall is no strut)
    small = (0.8 * st) ** 2

    def whole(g, stub):
        """A strut that ends free is only a slit in the space round it: marrow takes its place (stub: what may stay of it)."""
        s = make_valid(g.buffer(0.62 * st, quad_segs=2).buffer(-0.62 * st, quad_segs=2)).intersection(room).difference(g.buffer(2e-6))
        return unary_union([g] + [q.buffer(4e-6) for q in _polys(s) if q.area > stub * st * st])

    def wide(g):
        """What is no narrower than half a strut: a slit between a strut and the wall is no space."""
        w = g.buffer(-0.25 * st, join_style=2).buffer(0.25 * st, join_style=2)
        return [q for q in _polys(shapely.intersection(_area(w), g, grid_size=GRID)) if q.area > small]
    cells = [g for g in _polys(room.difference(struts)) if g.area > small]
    own = [not canal.is_empty and g.intersection(canal).area > small for g in cells]
    cavity = Polygon()
    if any(own):
        gs = _polys(whole(unary_union([g for g, o in zip(cells, own) if o]), 0.05).intersection(room))
        cavity = Polygon(max(gs, key=lambda g: g.area).exterior)
    spaces = [q for g, o in zip(cells, own) if not o for q in wide(_area(whole(g, 0.5).intersection(room).difference(cavity.buffer(2e-6))))]
    # a bit of bone that marrow surrounds on all sides hangs on nothing: marrow takes its place there too
    spaces = [Polygon(g.exterior) for g in _polys(unary_union(spaces))]
    while not cavity.is_empty:
        bone = room.difference(unary_union(spaces + [cavity]))
        loose = [g for g in _polys(bone) if g.area > 1e-12 and g.distance(room.boundary) > 1e-5 and g.distance(cavity) < 1e-5]
        if not loose:
            break
        gone = unary_union([Polygon(g.exterior).buffer(4e-6) for g in loose])
        cavity = Polygon(max(_polys(unary_union([cavity, gone]).intersection(room)), key=lambda g: g.area).exterior)
        spaces = [g for g in spaces if g.intersection(cavity).area < 0.5 * g.area]
    return cavity, _area(unary_union(spaces))


def lined(cavity, t, st):
    """The marrow cavity's marrow and the lining (t thick) on its wall. (A corner too narrow for the lining is bone.)
    Returns (marrow, lining, what lies beyond a neck too narrow for it: spaces of the spongy bone, whose struts are st wide)."""
    if cavity.is_empty:
        return Polygon(), Polygon(), Polygon()
    core = cavity.buffer(-t, join_style=1)
    core = max(_polys(_clean(core.buffer(-0.25 * t, join_style=1).buffer(0.25 * t, join_style=1))), key=lambda g: g.area)
    own = _area(core.buffer(t, join_style=1).intersection(cavity))
    rest = cavity.difference(own.buffer(0.7 * st))
    rest = rest.buffer(-0.25 * st, join_style=2).buffer(0.25 * st, join_style=2).intersection(rest)
    return core, _area(own.difference(core)), MultiPolygon([g for g in _polys(rest) if g.area > (0.8 * st) ** 2])


def fitted(layers, tol, slit=None):
    """layers: {name: shape}, the first wins where two overlap. The same layers with fewer points; two that meet keep one
    border between them. What is left free between layers that touch all round it is closed; slit: only where it is
    narrower than this (m), a wider space stays open."""
    names = [k for k, g in layers.items() if not g.is_empty]
    shapes = [_area(set_precision(_area(layers[k]), GRID)) for k in names]
    faces = np.array(list(polygonize(unary_union([g.boundary for g in shapes]))), dtype=object)
    at = shapely.point_on_surface(faces)
    of = np.full(len(faces), -1)
    for i, g in enumerate(shapes):
        shapely.prepare(g)
        of[(of < 0) & shapely.contains(g, at)] = i
    # crumbs left by the rounding go to the layer they share the longest border with
    free = np.zeros(len(faces), bool) if slit is None else (of < 0) & ~shapely.is_empty(shapely.buffer(faces, -slit / 2))
    crumbs = np.where(((of < 0) | (shapely.area(faces) < (0.2 * tol) ** 2)) & ~free)[0]
    tree = shapely.STRtree(faces)
    for c in crumbs:
        near = [j for j in tree.query(faces[c], predicate='touches') if of[j] >= 0 and j not in crumbs]
        if near:
            of[c] = of[near[int(np.argmax([faces[c].boundary.intersection(faces[j].boundary).length for j in near]))]]
        elif faces[c].area > (0.2 * tol) ** 2:
            of[c] = -1
    out = [shapely.coverage_union_all(faces[of == i]) if (of == i).any() else Polygon() for i in range(len(names))]             # (a layer of crumbs alone may be gone)
    assert shapely.coverage_is_valid(np.array(out, dtype=object)), 'the layers do not fit'
    out = shapely.coverage_simplify(np.array(out, dtype=object), tol, simplify_boundary=False)
    return {k: (out[names.index(k)] if k in names else Polygon()) for k in layers}


def strip(pos, shell, tri):
    """The strip between the edge of a surface that was cut at z = 0 and the edge of the layer that lies on it (shell: the
    same points, moved outward)."""
    flat = np.isclose(pos[:, 2], 0.0)
    e = np.vstack([tri[flat[tri[:, i]] & flat[tri[:, j]]][:, [i, j]] for i, j in ((0, 1), (1, 2), (2, 0))])
    q = np.stack([pos[e[:, 0], :2], pos[e[:, 1], :2], shell[e[:, 1], :2], shell[e[:, 0], :2]], axis=1)
    q = shapely.convex_hull(shapely.multipoints(q))                  # (at a sharp corner two of its sides may cross)
    return unary_union(q[shapely.area(q) > 0])


def rims(face, rings, strips, tol):
    """The layers round the bone (face: its wall as drawn): rings that lie on its outline, each carried out to the edge of
    the layer's own surface, so that the bone shows nowhere between the two. Where two overlap the first one wins."""
    taken = _filled(face)
    out = []
    for r, s in zip(rings, strips):
        out.append(_clean(unary_union([r.simplify(tol), s]).difference(taken)))
        taken = taken.union(out[-1])
    return out


def on_the_bone(face, cut, cart_rim, peri_rim):
    """The cut edges of the layers whose surfaces close the half bone at the back: only their faces, and the wall's sides
    toward the marrow (anything deeper would come out at the back where the bone's surface runs off at a slant). The bone's
    face is carried out to the edge of its own surface (cut: the bone's true section), a hair lower than the rims."""
    skirt = _clean(cut.difference(_filled(face)))
    return {'bc_compact_bone': [prism(face, -DEEP, 0.0, bottom=False, outer=False)] + ([] if skirt.is_empty else [prism(skirt, 0.0, -0.00005, bottom=False, walls=False)]),
            'bc_articular_cartilage': [] if cart_rim.is_empty else [prism(cart_rim, 0.0, 0.0, bottom=False, walls=False)],
            'bc_periosteum': [prism(peri_rim, 0.0, 0.0, bottom=False, walls=False)]}


def under(spaces, room, core, m):
    """The marrow between the struts as it is drawn: it lies deeper than they do and runs on a little (m) under their edges,
    the wall's and the lining's."""
    return spaces.buffer(m, join_style=2, mitre_limit=2.0).intersection(room.buffer(m)).difference(core.buffer(m, join_style=1))


def under_lining(core, face, spaces):
    """The marrow of the cavity as it is drawn: it runs on under the lining and the wall."""
    return _clean(core.buffer(0.0006, join_style=2, mitre_limit=2.0).intersection(_filled(face).buffer(-0.0003)).difference(spaces))
