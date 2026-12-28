# Cut view of the atlas and the axis, with the rim of the foramen magnum over them, from the app's own models
# (models/vertebral_column, models/vertebral_column_ligaments, models/skull). No disc lies between these bones: the head
# nods and turns in joints, and ligaments hold the dens. Four pieces:
#   half: lengthwise in the median plane, the right half (as Gray's figure 308);
#   across: level, through the front arch of the atlas, the dens and the transverse ligament behind it: the part below the
#   cut, seen from above;
#   frontal: upright from side to side, through the middle of the dens and the joints beside it: the part behind the cut,
#   seen from the front;
#   joint: the middle of the cut across, enlarged: the dens between the front arch and the transverse ligament.
# What the models do not hold (the layers inside) is drawn from published measurements: facts_research_5.json, block
# "measures", entry "atlas_axis". Everything in metres, in the frames of spine_cut.py.
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from cut_face import _area, fitted, marrow
from femur_cut import smooth_outline, vertex_normals
from geom import merge, polys_of, prism, scale, translate
from joint_surface import along_cut, cut_ring, dots, nearest, normals
from spine_cut import (ATLAS, DENS_WALL, GAP, LIGS, MEDIAN, RIM, SIDE, SLIT, TO_BODY, Bone, Frame, Parts, between, body_room,
                       body_struts, bone, by_size, cut_solid, eased, ended, faces_at, joint_room, largest, median, pillow, plane, small_face, span,
                       surface, thicker, vein, welded, within)

PAIRS = {'c0': [('c0', 'c1')], 'c1': [('c0', 'c1'), ('c1', 'c2')], 'c2': [('c1', 'c2')]}       # the joints of each bone in this view
LEVEL = 1.5415                                                        # height of the cut across: there it meets both arches of the atlas, its transverse processes, the dens and the transverse ligament
DEPTH = -0.0095                                                       # where the frontal cut goes: through the middle of the dens, its apical and its alar ligaments
SKULL_ENDS = plane([0, RIM[0], 0], [0, 1, 0]), plane([0, 0, RIM[1]], [0, 0, -1])        # where the skull ends that is drawn over the atlas,
FRONTAL_ENDS = SKULL_ENDS[0], plane([0, 0, -0.060], [0, 0, -1])      # and in the piece behind the frontal cut
SLICE = 0.005                                                         # what is left of the nuchal ligament below the cut across
BLOCK = 0.0130, -0.0205, 0.0034                                       # the enlarged piece: half its width, how far back it reaches, its thickness
TIMES = 2.5                                                           # how many times enlarged
LOW = 1.5088                                                          # the lower end of the axis: there the nuchal ligament is cut off
BODY = 1.5175, 1.5514                                                 # the lower end of its body and the tip of the dens
MEMBRANE = 0.0008                                                     # the thin membranes are drawn this thick (approximate),
TECTORIAL = 0.0010                                                    # and this one, as measured
LINE = 0.00036                                                        # half as thick as the line that shows how wide the canal is
DEEP = 0.0008                                                         # how far the layers of a cut face reach into the bone
LOOSE = 1.5345, 0.0036                                                # where the dens joins the body the spongy bone is loosest: the middle of that place, half its height
BANDS = 'lig.cruciform_longitudinal'                                  # the bands that run up and down from the transverse ligament
CAPSULES = 'lig.atlanto_occipital_capsule', 'lig.lateral_atlantoaxial_capsule'     # of the joints on either side: they are cut in the frontal piece


# ------------------------------------------------------------------ the ligaments
def room_before(P, I, S, N, need, wide, both=True, reach=0.005):
    """A ligament brought to a surface behind which or before which it lies (its points S with the normals N): until its side
    toward that surface stands `need` off it (both: it may also come nearer), within `wide` of the midline and `reach` of the
    surface."""
    for _ in range(4):
        n = vertex_normals(P, I)
        i, d = nearest(P, S)
        v = P - S[i]
        gap = (v * N[i]).sum(1)
        on = ((n * N[i]).sum(1) < -0.3) & (np.abs(P[:, 0]) < wide) & (np.abs(gap) < reach) & (np.linalg.norm(v - gap[:, None] * N[i], axis=1) < 0.0012)
        way = need - gap[on]
        P = P + eased(P, P[on], (way if both else np.maximum(way, 0))[:, None] * N[i][on], 0.0035, 0.0085, 0.002)
    return P


def facing(P, I, low, high, wide, back=-0.3):
    """Points on the side of a surface that looks to the back, near the midline between two heights, and their normals."""
    c, n = P[I].mean(1), normals(P, I)
    k = (n[:, 2] < back) & (c[:, 1] > low) & (c[:, 1] < high) & (np.abs(c[:, 0]) < wide)
    q, t = dots(P, I[k], 0.0006)
    return q, n[k][t]


_LIGAMENTS = {}


def ligaments(h):
    """The ligaments of this view: {part: (points, triangles)}, in the body's coordinates."""
    if h in _LIGAMENTS:
        return _LIGAMENTS[h]
    out = {'lig.' + k: surface(LIGS, 'lig.' + k, h) for k in ('apical_dens', 'transverse_atlas', 'cruciform_longitudinal')}
    for k in ('lig.alar', 'lig.lateral_atlanto_occipital', *CAPSULES):                      # (one on each side)
        (P, I), (Q, J) = (surface(LIGS, k + side, h) for side in ('_r', '_l'))
        out[k] = np.vstack([P, Q]), np.vstack([I, J + len(P)])
    for k in CAPSULES:
        out[k] = thicker(*out[k], MEMBRANE)
    # the transverse ligament lies on the back of the dens, with cartilage and a slit between them
    P, I = bone('c2', 0.002)
    S, N = facing(P + eased(P, *joint_room('c1', 'c2')['c2'], 0.002, 0.004, 0.001), I, 1.5385, 1.5480, 0.006)
    P, I = out['lig.transverse_atlas']
    out['lig.transverse_atlas'] = room_before(P, I, S, N, ATLAS + SLIT, 0.0055), I
    # the tectorial membrane passes behind it and behind its bands
    P, I = thicker(*surface(LIGS, 'lig.tectorial', h), TECTORIAL)
    P = room_before(P, I, *facing(*out['lig.transverse_atlas'], 1.536, 1.550, 0.009), SLIT, 0.010, both=False)
    out['lig.tectorial'] = room_before(P, I, *facing(*out[BANDS], 1.528, 1.560, 0.004), SLIT, 0.010, both=False), I
    for k in ('anterior_atlanto_occipital', 'posterior_atlanto_occipital', 'anterior_atlantoaxial', 'posterior_atlantoaxial'):
        out['lig.' + k] = thicker(*surface(LIGS, 'lig.' + k, h), MEMBRANE)
    for k in ('anterior_longitudinal', 'posterior_longitudinal'):
        P, I = surface(LIGS, 'lig.' + k, h)
        P, I = between(P, I[(P[I][:, :, 1] > BODY[0] - 0.02).any(1)], ([0, BODY[0] + 0.0012, 0], [0, -1, 0]))
        out['lig.' + k] = thicker(P, I, TECTORIAL)
    # the nuchal ligament, in the median plane from the axis up to the skull
    g = median(LIGS, 'lig.nuchal').intersection(box(-1, LOW, -RIM[1], RIM[0]))
    g = largest(g.difference(unary_union([median_cut(k).buffer(0.0001) for k in PAIRS])))
    w = SIDE['lig.nuchal']
    m = pillow(g.simplify(0.0002), 0.0, w, 0.45 * w, steps=2, bottom=False)
    m = merge([m, m.transformed(np.diag([1, 1, -1.0, 1]))])
    out['lig.nuchal'] = welded(TO_BODY(m.pos), m.tri)
    _LIGAMENTS[h] = out
    return out


def median_cut(k):
    """A bone of this view in the median plane."""
    P, I = bone(k, 0.002)
    P = P + sum(eased(P, *joint_room(*both)[k], 0.002, 0.004, 0.001) for both in PAIRS[k])
    return cut_solid(P, I, Frame(MEDIAN))[1]


# ------------------------------------------------------------------ the cut faces of the bones
def wall(k, frame, ends=()):
    """How thick the compact bone is at places of a cut face, for the outward directions there: a function for lined_in().
    Where the drawn part only ends (ends) there is none."""
    def thick(o, q):
        P, O = frame.back(np.column_stack([q, np.zeros(len(q))])), np.column_stack([o, np.zeros(len(o))]) @ frame.R
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        if k == 'c0':
            t = np.full(len(q), 0.0011)
        elif k == 'c1':                                               # its two arches; the lateral masses and the transverse processes
            t = np.where((x < 0.0095) | (z < -0.027), 0.0013, 0.0009)
        else:                                                         # the dens and the body: measured
            t = np.interp((y - BODY[0]) / (BODY[1] - BODY[0]), *DENS_WALL)
            t = np.where((x < 0.0078) & (z > -0.020), np.where(O[:, 1] < -0.7, 0.0006, t), 0.0009)
        for p in ends:
            t = np.where(np.abs(p(P)[:, 2]) < 0.0001, 0.0, t)
        return t
    return thick


def end_faces(B, k, frame, ends, lv, rng, deep):
    """The faces of a bone where the drawn part of it ends at other planes: cut faces as well, with their wall and spongy bone.
    They begin as far behind the frame's plane as the layers of the cut face there reach (deep): see edge_faces."""
    out = Parts()
    for p, g in B.faces:
        others = [Frame(frame.R, frame.o - deep * frame.R[2])] + [q for q in ends if q is not p]
        g = within(g, p, others)
        faces = [largest(q) for q in (smooth_outline(q, 0.0003) for q in polys_of(g) if q.area > 1.5e-6) if not q.is_empty]
        if not faces:
            continue
        rooms, spaces = (unary_union(q) for q in zip(*(small_face(q, k, lv, rng, q, wall(k, p, others)) for q in faces)))
        drawn = fitted({'wall': unary_union(faces).difference(rooms), 'spaces': spaces, 'struts': rooms.difference(spaces)}, min(lv['tol'], 0.3 * lv['st'] * by_size(k)))
        part = Parts()
        part.bone(drawn, rooms, [g], deep, lv['tol'] * 1.2)
        for name, m in part.items():
            out.put(name, m.transformed(p.to(frame)))
    return out


def edge_faces(drawn, frame, ends, deep, tol):
    """The sides of the cut face's layers where the piece ends at other planes: of the wall and of the marrow (those of the struts
    are there already)."""
    out = Parts()
    for p in ends:
        d, q = (frame.R @ p.R[2])[:2], frame(p.o)[:2]
        if np.linalg.norm(d) < 0.5:
            continue
        e, q = 3 * np.array([-d[1], d[0]]), q - 2 * tol * d           # (the line on which it ends, a hair inside)
        for layer, name in (('wall', 'bc_compact_bone'), ('spaces', 'bc_red_marrow')):
            for g in getattr(drawn[layer].intersection(LineString([q - e, q + e])), 'geoms', [drawn[layer].intersection(LineString([q - e, q + e]))]):
                if g.length > tol:
                    a, b = np.array(g.coords)[[0, -1]] + 2 * tol * d
                    side = p(frame.back([[*a, 0], [*b, 0], [*b, -deep], [*a, -deep]]))[:, :2]
                    out.put(name, prism(Polygon(side), 0.0, 0.0, bottom=False, walls=False).transformed(p.to(frame)))
    return out


def loosened(spaces, frame, st):
    """The marrow's spaces with every two or three neighbours run together where the axis' spongy bone is loosest."""
    y, high = LOOSE
    cells = polys_of(spaces)
    if not cells:
        return spaces
    c = frame.back([[*g.centroid.coords[0], 0] for g in cells])
    left = [i for i in np.argsort(c[:, 1]) if abs(c[i, 1] - y) < high and abs(c[i, 0]) < 0.0075 and c[i, 2] > -0.020]
    out = [g for i, g in enumerate(cells) if i not in left]
    while left:
        group = [left.pop(0)]
        for _ in range(2):
            near = [i for i in left if cells[i].distance(unary_union([cells[k] for k in group])) < 1.3 * st]
            if near:
                group.append(min(near, key=lambda i: np.linalg.norm(c[i] - c[group].mean(0))))
                left.remove(group[-1])
        out.append(unary_union([cells[k] for k in group]).buffer(0.75 * st, quad_segs=2).buffer(-0.75 * st, quad_segs=2))
    return _area(unary_union(out))


def cut(lv, rng, frame, bones, ligs, ends=(), body=None, deep=DEEP):
    """The part of the bones and ligaments that lies behind the plane of a frame, with the layers of the cut face (deep: how far
    these reach into the bone). ligs: the ligaments, or {ligament: further planes at which it ends}; ends: planes square to the
    frame's (or level with it) at which the piece ends; body: how the inside of the axis' body is drawn, if not as in small bones
    (its cut face, what is bone below it): (room, struts, vein's canal). Returns the parts and the drawn layers."""
    out = Parts()
    st = lv['st'] * by_size('c1')
    whole, cuts, rooms, spaces, cart, veins = [], [], [], [], [], []
    for k in bones:
        B = Bone(k, PAIRS[k], frame, lv, ends)
        out.put('bc_compact_bone', B.solid)
        if len(B.cartilage.tri):
            out.put('bc_articular_cartilage', B.cartilage)
        for name, m in end_faces(B, k, frame, ends, lv, rng, deep).items():
            out.put(name, m)
        cuts.append(B.cut)
        xy, on, t = along_cut(*B.on)
        faces = [largest(g) for g in (smooth_outline(g, 0.0003) for g in polys_of(B.cut) if g.area > 1.5e-6) if not g.is_empty]
        main = max(faces, key=lambda g: g.area)
        for g in faces:
            whole.append(g)
            if k == 'c2' and body and g is main:
                room, s, canal = body(g, B.deep)
                veins.append(canal)
                cells = marrow(room.difference(canal), unary_union([s, canal.buffer(0.5 * st)]).difference(canal), Polygon(), st)[1]
            else:
                room, cells = small_face(g, k, lv, rng, B.deep, wall(k, frame, ends))
            if k == 'c2' and g is main:
                cells = loosened(cells, frame, st)
            rooms.append(room)
            spaces.append(cells)
            if on.any():
                cart += [cut_ring(Polygon(ring), xy, on, t, 0.00003)[0] for ring in (g.exterior, *g.interiors)]
    whole, rooms, spaces, veins = (unary_union(g) for g in (whole, rooms, spaces, veins))
    rooms = rooms.difference(veins)
    faces = {'vein': veins, 'wall': whole.difference(unary_union([rooms, veins])), 'spaces': spaces, 'struts': rooms.difference(spaces),
             'cartilage': within(unary_union(cart).difference(whole), frame, ends)}
    hard = unary_union([whole, faces['cartilage']])
    behind = {}
    for k, (P, I) in ligaments(2 * lv['h']).items():
        if k in ligs:
            own = (*ends, *(ligs[k] if isinstance(ligs, dict) else ()))
            m, g = cut_solid(P, I, frame, 0.8 * deep)
            behind[k] = merge([ended(m, frame, own)] + [prism(q, 0.0, 0.0, bottom=False, walls=False).transformed(p.to(frame)) for p, q in faces_at(P, I, frame, own)])
            g = within(g, frame, own)
            if not g.is_empty:                                        # (it lies on what it is fastened to)
                g = _area(unary_union([g, unary_union([g, hard]).buffer(0.0003).buffer(-0.0003).difference(hard).intersection(g.buffer(0.0009))]))
            faces[k] = within(g.difference(whole), frame, own)
    drawn = fitted(faces, min(lv['tol'], 0.3 * st), 0.0001)
    out.bone(drawn, rooms, cuts, deep, lv['tol'] * 1.2, ('vein',))
    for k, m in edge_faces(drawn, frame, ends, deep, lv['tol']).items():
        out.put(k, m)
    if not drawn['vein'].is_empty:
        out.put('bc_basivertebral_vein', pillow(drawn['vein'], -deep, 0.0001, 0.00025))
    if not drawn['cartilage'].is_empty:
        out.put('bc_articular_cartilage', prism(drawn['cartilage'], -deep, 0.0))
    for k, m in behind.items():
        if len(m.tri):
            out.put(k, m)
        if not drawn[k].is_empty:
            out.put(k, prism(drawn[k], -deep, 0.0))
    return out, drawn


def canal(drawn, p, q, lv):
    """A line with a bar at each end that shows how wide the vertebral canal is: along the line from p to q of a cut face, in its
    widest free space, a little short of both ends of that."""
    free = LineString([p, q]).difference(unary_union(list(drawn.values())))
    p, q = np.array(max(getattr(free, 'geoms', [free]), key=lambda g: g.length).coords)[[0, -1]]
    d = (q - p) / np.linalg.norm(q - p)
    return span([*(p + 0.0006 * d), 0], [*(q - 0.0006 * d), 0], LINE, [-d[1], d[0], 0], lv['tsides'])


def half(lv, rng):
    """The right half of the three bones, cut in the median plane."""
    def body(g, deep):
        room = largest(body_room(g, 'c2').intersection(deep))
        ways = vein(g, 'c2', rng)[1].intersection(g)
        return room, body_struts(room, 'c2', rng, lv['sp'] * by_size('c2'), lv['st'] * by_size('c2')), ways
    out, drawn = cut(lv, rng, Frame(MEDIAN), PAIRS, {'lig.apical_dens', 'lig.transverse_atlas', BANDS, 'lig.tectorial', 'lig.anterior_atlanto_occipital', 'lig.posterior_atlanto_occipital',
                                                     'lig.anterior_atlantoaxial', 'lig.posterior_atlantoaxial', 'lig.anterior_longitudinal', 'lig.posterior_longitudinal', 'lig.nuchal'}, SKULL_ENDS, body)
    out.put('bc_vertebral_canal', canal(drawn, (0.0, 1.5392), (0.05, 1.5392), lv))       # (at the height of the atlas)
    return out


LEVELLED = Frame([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]], [0, LEVEL, 0])


def across(lv, rng):
    """The atlas and the dens cut across, level, through the transverse ligament: the part below, seen from above. Of the nuchal
    ligament only a slice, because the sheet would hide half of the axis' spinous process."""
    ligs = dict.fromkeys(('lig.transverse_atlas', BANDS, 'lig.tectorial', 'lig.posterior_atlantoaxial', 'lig.anterior_longitudinal', 'lig.posterior_longitudinal'), ())
    out, drawn = cut(lv, rng, LEVELLED, ('c1', 'c2'), {**ligs, 'lig.nuchal': (plane([0, LEVEL - SLICE, 0], [0, -1, 0]),)})
    out.put('bc_vertebral_canal', canal(drawn, (0.0, 0.0), (0.0, -0.05), lv))
    return out


def frontal(lv, rng):
    """The three bones cut from side to side through the middle of the dens: the part behind, seen from the front."""
    frame = Frame([[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]], [0, 0, DEPTH])
    return cut(lv, rng, frame, PAIRS, {'lig.apical_dens', 'lig.alar', 'lig.transverse_atlas', BANDS, 'lig.tectorial', *CAPSULES, 'lig.lateral_atlanto_occipital'}, FRONTAL_ENDS)[0]


def joint(lv, rng):
    """A block out of the middle of the cut across, enlarged: the dens in the ring of the front arch and the transverse ligament."""
    x, z, h = BLOCK
    ends = plane([x, 0, 0], [1, 0, 0]), plane([-x, 0, 0], [-1, 0, 0]), plane([0, 0, z], [0, 0, -1]), plane([0, LEVEL - h, 0], [0, -1, 0])
    fine = {**lv, **{k: lv[k] / TIMES for k in ('h', 'seam', 'tol', 'sp', 'st')}}                              # (drawn as fine as the rest when enlarged)
    out = cut(fine, rng, LEVELLED, ('c1', 'c2'), {'lig.transverse_atlas', BANDS, 'lig.tectorial'}, ends, deep=DEEP / TIMES)[0]
    return {k: m.transformed(scale(TIMES)) for k, m in out.items()}


# ------------------------------------------------------------------ the view
_LAYOUT = {}


def layout():
    """Where the four pieces stand round the view's middle: above the lengthwise cut and the cut across, under the one the frontal
    cut and under the other the enlarged block out of it. The same at every level of detail."""
    if not _LAYOUT:
        lv = dict(tsides=4, h=0.0075, seam=0.0034, tol=0.00025, sp=0.0042, st=0.0008)
        boxes = {}
        for k, piece in (('half', half), ('across', across), ('frontal', frontal), ('joint', joint)):
            b = [m.box() for m in piece(lv, np.random.default_rng(1)).values() if len(m.tri)]
            boxes[k] = np.min([lo for lo, _ in b], axis=0), np.max([hi for _, hi in b], axis=0)
        size = {k: hi - lo for k, (lo, hi) in boxes.items()}
        wide = [max(size[a][0], size[b][0]) for a, b in (('half', 'frontal'), ('across', 'joint'))]
        tall = [max(size[a][1], size[b][1]) for a, b in (('half', 'across'), ('frontal', 'joint'))]
        x = -(sum(wide) + GAP) / 2 + wide[0] / 2, (sum(wide) + GAP) / 2 - wide[1] / 2
        y = (sum(tall) + GAP) / 2 - tall[0] / 2, -(sum(tall) + GAP) / 2 + tall[1] / 2
        for k, i, j in (('half', 0, 0), ('across', 1, 0), ('frontal', 0, 1), ('joint', 1, 1)):
            lo, hi = boxes[k]
            _LAYOUT[k] = translate(x[i] - (lo + hi)[0] / 2, y[j] - (lo + hi)[1] / 2, 0.0)
    return _LAYOUT


def atlas_view(lv, rng, piece):
    """One piece of the view, where it stands."""
    return {k: m.transformed(layout()[piece]) for k, m in {'half': half, 'across': across, 'frontal': frontal, 'joint': joint}[piece](lv, rng).items()}
