# Cut view of the sacrum and the coccyx, from the app's own models (models/vertebral_column; the disc between the two:
# models/pelvis_ligaments). Two cuts in one view:
#   lengthwise in the median plane: the right half of both bones with their disc, as in the spine's views (spine_cut.py:
#   class Sacrum), with the sacral canal down to the sacral hiatus;
#   across, square to the bone, through the first pair of sacral foramina: the part below the cut, seen from above. There the
#   sacral canal is open on each side to an anterior and to a posterior foramen.
# What the models do not hold (the layers inside) is drawn from published measurements: facts_research_5.json, block
# "measures", entry "sacrum". Everything in metres, in the frames of spine_cut.py.
import os

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from cut_face import _area, fitted, marrow
from femur_cut import section, smooth_outline
from geom import polys_of, prism, translate
from joint_surface import along_cut, cut_ring
from spine_cut import (BONES, GAP, MEDIAN, ROOT, TO_BODY, Bone, Frame, Parts, Sacrum, at_body, cut_solid, largest, median, median_shapes,
                       pillow, small_face, span, square_to, surface)

DISC = os.path.join(ROOT, 'models', 'pelvis_ligaments', 'ligaments_full.glb'), 'lig.sacrococcygeal'
FORAMINA = 0.355                                                      # where the cut across goes, as a share of the length of the sacrum's front in the midline: there the model's first foramina are open to the front and to the back and, on both sides, to the canal
WALL = dict(front=0.0016, back=0.0009, wing=(0.0014, 0.0010), arch=0.0010)     # compact bone on that cut: of the body, of the lateral parts (in front and elsewhere), of the back wall
COCCYX_WALL = 0.0007                                                  # and that of the coccyx (approximate)
DEEP = 0.0008                                                         # how far the layers of a cut face reach into the bone
LINE = 0.00042                                                        # half as thick as the lines that show how wide an opening is
FREE = 0.0008                                                         # what they leave free at both ends


def across_plane(S):
    """The cut across: its line in the median plane, from the front to the back of the body, and its frame (X to the body's
    right, Y forward, Z up along the sacrum; the origin in the middle of that line)."""
    f, b = square_to(*S.edges[:2], FORAMINA)
    e = (b - f) / np.linalg.norm(b - f)
    return f, b, Frame([[-1.0, 0, 0], -TO_BODY([*e, 0]), TO_BODY([-e[1], e[0], 0])], at_body((f + b) / 2)[0])


def line(p, q, lv, free=FREE):
    """A line with a bar at each end between two places of a cut face, a little short of both."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    return span([*(p + free * d), 0], [*(q - free * d), 0], LINE, [-d[1], d[0], 0], lv['tsides'])


def half(lv, rng):
    """The right half of the sacrum and the coccyx with the disc between them, cut in the median plane."""
    frame, out = Frame(MEDIAN), Parts()
    body, arch = median_shapes('s1')
    S = Sacrum(body)
    B = Bone('s1', None, frame, lv)
    out.put('bc_compact_bone', B.solid)
    out.put('bc_articular_cartilage', B.cartilage)
    P, I = surface(BONES, 'coccyx', lv['h'])
    solid, cut = cut_solid(P, I, frame)
    out.put('bc_compact_bone', solid)
    tail = smooth_outline(largest(median(BONES, 'coccyx', 0.002)), 0.0005)
    # the bones' layers
    room, struts = S.inside(B.deep, rng, lv['sp'], lv['st'])
    rooms, spaces = [room], [marrow(room, struts, Polygon(), lv['st'])[1]]
    for g, deep, wall in ((arch, B.deep, None), (tail, section(frame(P), I, 2, -DEEP).buffer(-0.00015), lambda o, _: np.full(len(o), COCCYX_WALL))):
        room, cells = small_face(g, 's1', lv, rng, deep, wall)
        rooms.append(room)
        spaces.append(cells)
    bones, rooms, spaces, left = (unary_union(g) for g in ([body, arch, tail], rooms, spaces, S.remains))
    # the disc: the model's, brought to the bones it is fastened to
    P, I = surface(*DISC, 2 * lv['h'])
    solid, disc = cut_solid(P, I, frame, 0.8 * DEEP)
    disc = _area(unary_union([disc, unary_union([disc, bones]).buffer(0.0003).buffer(-0.0003).intersection(disc.buffer(0.0009))]).difference(bones))
    drawn = fitted({'left': left, 'wall': bones.difference(unary_union([rooms, left])), 'spaces': spaces, 'struts': rooms.difference(spaces), 'disc': disc},
                   min(lv['tol'], 0.3 * lv['st']))
    out.bone(drawn, rooms, [B.cut, cut], DEEP, lv['tol'] * 1.2, ('left',))
    out.put('bc_sacral_disc_remains', pillow(drawn['left'], -DEEP, 0.0001, 0.0003))
    out.put(DISC[1], solid, prism(drawn['disc'], -DEEP, 0.0))
    # the sacral canal, and the hiatus where it is open at the back: from the lower end of its back wall to the end of the sacrum
    out.put('bc_sacral_canal', line(*S.canal(arch), lv, free=0.0))
    rim = np.array(arch.exterior.coords)
    out.put('bc_sacral_hiatus', line(rim[np.argmin(rim[:, 1])], S.edges[1].coords[-1], lv))
    return out


def across(lv, rng):
    """The sacrum cut across through its first foramina: what lies below the cut, seen from above."""
    out = Parts()
    f, b, frame = across_plane(Sacrum(median_shapes('s1')[0]))
    B = Bone('s1', None, frame, lv)
    out.put('bc_compact_bone', B.solid)
    out.put('bc_articular_cartilage', B.cartilage)
    xy, on, t = along_cut(*B.on)
    faces = [largest(smooth_outline(g, 0.0003)) for g in polys_of(B.cut) if g.area > 1.5e-6]
    body, arch, *wings = sorted(faces, key=lambda g: (abs(g.centroid.x) > 0.01, -g.centroid.y))
    assert len(wings) == 2, 'the cut does not lie in the first foramina'
    side = lambda o: np.maximum(0, o[:, 1]) ** 2                      # (1 where the wall faces the front, 0 at the sides and behind)
    walls = [lambda o, _: WALL['back'] + side(o) * (WALL['front'] - WALL['back']), lambda o, _: np.full(len(o), WALL['arch'])]
    walls += [lambda o, _: WALL['wing'][1] + side(o) * (WALL['wing'][0] - WALL['wing'][1])] * 2
    rooms, spaces = (unary_union(g) for g in zip(*(small_face(g, 's1', lv, rng, B.deep, w) for g, w in zip((body, arch, *wings), walls))))
    bones = unary_union(faces)
    drawn = fitted({'wall': bones.difference(rooms), 'spaces': spaces, 'struts': rooms.difference(spaces),
                    'cartilage': unary_union([cut_ring(g, xy, on, t, 0.00003)[0] for g in wings])}, min(lv['tol'], 0.3 * lv['st']))
    out.bone(drawn, rooms, [B.cut], DEEP, lv['tol'] * 1.2)
    out.put('bc_articular_cartilage', prism(drawn['cartilage'], -DEEP, 0.0))
    # the canal in the midline; between the lateral parts and the front corners of the body the openings to the front, between
    # them and the outer ends of the back wall those to the back
    mid = LineString([(0, body.centroid.y), (0, arch.centroid.y)]).difference(bones)
    out.put('bc_sacral_canal', line(*mid.coords, lv))
    front = body.intersection(box(-1, body.bounds[3] - 0.0045, 1, 1))
    for wing in wings:
        for k, g in (('anterior', front), ('posterior', arch)):
            out.put(f'bc_{k}_sacral_foramina', line(*shapely.shortest_line(g, wing).coords, lv))
    return out


_LAYOUT = {}


def layout():
    """Where the two pieces stand, side by side round the origin: the lengthwise cut on the left. The same at every level of detail."""
    if not _LAYOUT:
        P = [surface(BONES, k, 0.002)[0] for k in ('sacrum', 'coccyx')]
        boxes = []
        for frame, points in ((Frame(MEDIAN), np.vstack(P)), (across_plane(Sacrum(median_shapes('s1')[0]))[2], P[0])):
            q = frame(points)
            q = q[q[:, 2] <= 0][:, :2]
            boxes.append((q.min(0), q.max(0)))
        (l0, l1), (r0, r1) = boxes
        wide = (l1 - l0)[0] + GAP + (r1 - r0)[0]
        _LAYOUT.update(half=translate(-wide / 2 - l0[0], -(l0 + l1)[1] / 2, 0.0), across=translate(wide / 2 - r1[0], -(r0 + r1)[1] / 2, 0.0))
    return _LAYOUT


def sacrum_view(lv, rng, piece):
    """One piece of the view, where it stands."""
    return {k: m.transformed(layout()[piece]) for k, m in {'half': half, 'across': across}[piece](lv, rng).items()}
