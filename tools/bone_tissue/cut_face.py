# The layers of a cut face, fitted to each other. Each is drawn with fewer points than it was worked out with; here they
# are made to meet along one shared line all the same, so that no layer lies on another and no gap opens between two of
# them through which one would look into the half bone.
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union

from geom import prism

DEEP = 0.0008                     # how far (m) the layers of a cut face reach into the half bone (the marrow's face lies at 0.6 mm)


def _filled(g):
    return unary_union([Polygon(q.exterior) for q in getattr(g, 'geoms', [g]) if not q.is_empty])


def _clean(g):
    g = shapely.set_precision(g, 1e-7)
    return unary_union([q for q in getattr(g, 'geoms', [g]) if q.area > 1e-9])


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


def fit_layers(wall, spongy, line, cavity, lining, tol):
    """The layers inside the bone: its wall (compact bone), the struts of its spongy bone, the epiphyseal line that the
    struts run into, the marrow cavity and its lining. Returns them as drawn, and the marrow of the cavity, which runs on
    under the lining and the wall."""
    face = wall.simplify(tol)
    room = _filled(face).difference(face)
    line = _clean(line.simplify(tol).intersection(room))
    cav = _clean(cavity.simplify(tol).intersection(room))
    lined = unary_union([cavity, lining]).simplify(tol).intersection(room)
    solid = unary_union([wall, spongy, line, cavity, lining]).simplify(tol)
    rest = solid.intersection(room).difference(unary_union([line, lined]))
    # (a sliver thinner than the drawing's tolerance is no strut: along the shaft it belongs to the lining)
    struts = rest.buffer(-tol * 0.7, join_style=2).buffer(tol * 0.7, join_style=2).intersection(rest)
    slivers = [g for g in getattr(rest.difference(struts), 'geoms', [rest.difference(struts)]) if not g.is_empty and g.distance(lined) < tol]
    struts, marrow = _clean(struts), Polygon()
    if not cav.is_empty:
        lined = unary_union([lined] + slivers)
        spaces = room.difference(unary_union([struts, line, lined]))
        marrow = _clean(cav.buffer(0.0006, join_style=2, mitre_limit=2.0).intersection(_filled(face).buffer(-0.0003)).difference(spaces))
    return face, struts, line, _clean(lined.difference(cav)), marrow


def on_the_bone(face, cut, cart_rim, peri_rim):
    """The cut edges of the layers whose surfaces close the half bone at the back: only their faces, and the wall's sides
    toward the marrow (anything deeper would come out at the back where the bone's surface runs off at a slant). The bone's
    face is carried out to the edge of its own surface (cut: the bone's true section), a hair lower than the rims."""
    skirt = _clean(cut.difference(_filled(face)))
    return {'bc_compact_bone': [prism(face, -DEEP, 0.0, bottom=False, outer=False)] + ([] if skirt.is_empty else [prism(skirt, 0.0, -0.00005, bottom=False, walls=False)]),
            'bc_articular_cartilage': [] if cart_rim.is_empty else [prism(cart_rim, 0.0, 0.0, bottom=False, walls=False)],
            'bc_periosteum': [prism(peri_rim, 0.0, 0.0, bottom=False, walls=False)]}


def marrow_spaces(spaces, inner, cavity, lining, tol):
    """The marrow between the struts: it lies deeper and runs on a little under their edges, the wall's and the lining's."""
    return spaces.buffer(tol * 1.2, join_style=2, mitre_limit=2.0).intersection(inner.buffer(tol * 1.2).difference(cavity.buffer(lining / 2, join_style=1)))
