"""How a joints_<name>.py file says which joint surfaces of a bone make a part (read by articular.py).

A bone's joint surface falls into connected pieces, and every triangle of it looks at some bone (or at none).

  comp(bone, facing)            the connected pieces of `bone` whose larger share looks at `facing` (one bone id, or
                                several; None: at no bone)
  comp(bone, facing, rank=0)    of those, only the largest (1: the second largest; (1, 2): the second and third)
  comp(bone, facing, pick='highest')   of those, only the one that lies highest ('lowest': lowest)
  face(bone, facing)            the triangles of `bone` that look at `facing`, whatever piece they are in
  face(bone, facing, within=X)  the same, only in the pieces whose larger share looks at X
  face(bone, facing, within=X, invert=True)   the triangles of those pieces that do NOT look at `facing`

t=<mm> on a piece overrides the part's thickness for that bone.
half='r' / 'l'                  (both) only what lies on that side of the midline
out=(from, to)                  (both) only what lies that far out from the midline (m): the head of a rib and its tubercle
                                look at the same vertebra. The middle of the piece counts
maybe=True                      (comp) no fault if a level's bone has no such piece (its joint surface may hang together there
                                with another one, which a second rule takes); maybe=('low',): only on that level (a small
                                facet the rough model of the bone has lost)

Corrections (EDITS = {bone: [...]} in a joints file): where published measurements of the living joint say more than the
triangles the source marks. Each names its sources beside it.

  between(a, b, width, degrees)    the strip of bone between two marked pieces belongs to the joint surface too: every
                                point that has one piece on its one side and the other on the opposite side (the ways
                                to the nearest points of the two open at least so many degrees), where the strip is no
                                wider than width (m). a, b: a point on each piece
  strip(point, axis, toward, width)    a strip across a hollow surface carries no cartilage: width (m) wide, along the
                                line on the surface that lies in the direction `toward` from the joint's axis
  beyond(point, normal)         what lies past a plane, on the side its normal points to, carries none
  side(point, axis, toward, degrees, edge, corner)   a part of the side of a round head carries none: so many degrees round
                                the head's axis, the middle of them in the direction `toward`, below the plane `edge`
                                (a point on it and its upward normal), its upper corners rounded by corner (m)
  drop(point)                   the piece of joint surface that the source marks at this point is none
  under(part)                   the joint surface ends under the middle of a closed ring that is fixed round it (a labrum):
                                the ring stands on cartilage with its inner half and on bone with its outer half
  tip(a, b, apex, corner)       a joint surface that runs out in a point, which the source cuts off: the triangle between two
                                points of its border (a, b) and the end of the point (apex) belongs to it too. The end is
                                rounded by corner (m)
  rough(point, point, point, ...)   the bone inside the outline through these points (in order, three or more, no inward
                                corner) carries none: rough ground which the source marks through, between two facets or on
                                a side of the bone. Only on the side that the outline lies on
  agree(bone, reach)            the two surfaces of a plane joint are alike, but on this bone the source marks the whole side
                                that looks at the neighbour: what looks at it from no further than reach (m) carries
                                cartilage only straight across from the neighbour's own joint surface
  alike(bone, near, margin)     the two surfaces of a joint are of one size, but on this bone the source marks its own much
                                larger: the piece of joint surface at this point (near) ends where the neighbour's there
                                does, seen along the direction in which that looks, with margin (m) more all round

A bone on which the source marks nothing (MARKED = {bone: rule, or a list of them} in a joints file), and joint surfaces
that it leaves out on a bone where it marks others (ADDED, written the same way):

  inside(capsule, disc, without)   the joint surface is the bone inside the joint's capsule, which is fixed along the
                                border of the joint surface: the points that see the capsule's inner side (and the disc)
                                all round, not its outer side. without: landmarks of the app whose painted area is no
                                part of it
  painted(landmarks)            the joint surface is where the app paints these landmarks
  opposite(bone, reach)         the joint surface is what lies straight across the joint space, no further than reach (m),
                                from the joint surfaces of the neighbouring bone (the two of a plane joint are alike)
  against(part, reach, near)    the joint surface is where the bone lies against another part of the model, a bone or a
                                ligament: what faces it from no further than reach (m). near=(point, radius): only there
  mirrored()                    the joint surface is the mirror image of what the source marks on this bone's other side

A facet that the source leaves out right beside a surface it marks (MORE, written the same way): the two are taken as one
surface, with one border round both. against() as above, and

  flat(point, degrees)          the facet is the smooth face of the bone round this point: the triangles connected with it
                                that turn away from the whole face's direction by no more than so many degrees
  across(bone, reach)           the facet is what looks at a joint surface of the neighbouring bone from no further than
                                reach (m), each point straight out from the bone (opposite: along the joint's one direction)

t may also be graded(a, ta, b, tb): ta mm at the point a and all that lies behind it, tb mm at b and beyond, evenly in
between (seen along the line from a to b)."""


def comp(bone, facing, rank=None, pick=None, t=None, half=None, out=None, maybe=False):
    d = {'bone': bone, 'mode': 'comp', 'facing': facing, 'rank': rank, 'pick': pick, 'half': half, 'out': out, 'maybe': maybe}
    if t is not None:
        d['t'] = t
    return d


def face(bone, facing, within=None, invert=False, t=None, half=None, out=None):
    d = {'bone': bone, 'mode': 'face', 'facing': facing, 'within': within, 'invert': invert, 'half': half, 'out': out}
    if t is not None:
        d['t'] = t
    return d


def between(a, b, width, degrees):
    return {'kind': 'between', 'a': a, 'b': b, 'width': width, 'degrees': degrees}


def strip(point, axis, toward, width):
    return {'kind': 'strip', 'point': point, 'axis': axis, 'toward': toward, 'width': width}


def beyond(point, normal):
    return {'kind': 'beyond', 'point': point, 'normal': normal}


def side(point, axis, toward, degrees, edge, corner):
    return {'kind': 'side', 'point': point, 'axis': axis, 'toward': toward, 'degrees': degrees, 'edge': edge, 'corner': corner}


def drop(point):
    return {'kind': 'drop', 'point': point}


def under(part):
    return {'kind': 'under', 'part': part}


def tip(a, b, apex, corner=0.002):
    return {'kind': 'tip', 'a': a, 'b': b, 'apex': apex, 'corner': corner}


def rough(*points):
    return {'kind': 'rough', 'points': points}


def agree(bone, reach):
    return {'kind': 'agree', 'bone': bone, 'reach': reach}


def alike(bone, near, margin):
    return {'kind': 'alike', 'bone': bone, 'near': near, 'margin': margin}


def inside(capsule, disc=None, without=()):
    return {'kind': 'inside', 'capsule': capsule, 'disc': disc, 'without': tuple(without)}


def painted(*landmarks):
    return {'kind': 'painted', 'landmarks': landmarks}


def opposite(bone, reach):
    return {'kind': 'opposite', 'bone': bone, 'reach': reach}


def against(part, reach, near=None):
    return {'kind': 'against', 'part': part, 'reach': reach, 'near': near}


def mirrored():
    return {'kind': 'mirrored'}


def flat(point, degrees):
    return {'kind': 'flat', 'point': point, 'degrees': degrees}


def across(bone, reach):
    return {'kind': 'across', 'bone': bone, 'reach': reach}


def graded(a, ta, b, tb):
    return {'a': a, 'ta': ta, 'b': b, 'tb': tb}
