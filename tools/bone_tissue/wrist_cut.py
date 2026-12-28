# Cut view of the wrist bones, from the app's own models of the right hand (models/upper_limb, _ligaments, _joint_cartilages).
#   lengthwise: from side to side through the ends of radius and ulna, the wrist bones and the bases of the metacarpals, the back
#   half seen from the palm, as the textbooks draw the joints of the wrist. The wrist is hollow toward the palm, so the cut bends
#   with it: a flat one misses the thumb's saddle joint or the disc beside the ulna;
#   across, at the height of the pisiform, seen from the fingers;
#   a slice of the first cut, enlarged, where radius, scaphoid, lunate and capitate meet.
# How such a cut is made: joint_cut.py. What the models do not hold (the layers inside, the joints' cavities, how thick the cartilage
# is) comes from published measurements where there are any: facts_research_17.json, block "measures". Everything in metres.
import functools
import os
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import box

from bone_cut import MADE, View, model
from geom import prism
from joint_cut import CAPSULES, Cut, Site, edge_tie, saw_through, tie
from spine_cut import ROOT, Frame, pieces, welded
from thorax_cut import MM, halved, ramp, unit

sys.path.insert(0, os.path.join(ROOT, 'tools', 'wrist'))
from moved import is_set_right, moved, turned

ARM = 'radius', 'ulna'
NEAR = 'scaphoid', 'lunate', 'triquetrum', 'pisiform'                 # the near row and the far row, each from the thumb's side
FAR = 'trapezium', 'trapezoid', 'capitate', 'hamate'
HAND = tuple('metacarpal_%d' % i for i in range(1, 6))
BONES = (*ARM, *NEAR, *FAR, *HAND)
SHEETS = 'carpal_surface_of_radius', 'head_of_ulna', 'ulnar_notch_of_radius', 'proximal_carpal_row', 'intercarpal', 'carpometacarpal', 'intermetacarpal'        # the app's joint cartilages here
DISC, CARPAL, META = 'lig.distal_radioulnar_disc', 'lig.interosseous_intercarpal', 'lig.interosseous_metacarpal'
SIDES = 'lig.radial_collateral_wrist', 'lig.ulnar_collateral_wrist'    # they close the wrist joint at its two sides
RIGHT = is_set_right()                                                 # (until the app's own hand is corrected its places are put right here: tools/wrist)

UP, PALM = (0.1463, 0.9658, -0.2140), (0.081, 0.2039, 0.9756)          # up along the radius, and out of the palm
TOP, LOW = 42 * MM, -31 * MM                                           # the arm's bones and the metacarpals are cut off so far over and under the middle of the capitate,
OVER = 4.6 * MM                                                        # and the wrist is cut across so far over it
BASES = -14 * MM                                                       # the ligaments between the bases of the metacarpals lie at this height: their joints end there
CARTILAGE = 0.7 * MM                                                   # joint cartilage (measured on the radius 0.64 to 0.89, on the hamate 0.73)
PLATE = 1.0 * MM, 3.6 * MM                                              # the disc between radius and ulna, in its middle and at the ulna's styloid process (1 to 2 and up to 5 were measured)
TIES = 1.6 * MM, 2.0 * MM                                              # how broad the small ligaments between the bones are, in the near row and elsewhere (approximate)
WALL = 0.35 * MM, 0.6 * MM                                             # compact bone of the small bones, and under their cartilage (measured on the trapezium 0.2 to 0.4)
SEAT = {'radius': 1.7 * MM, 'ulna': 0.8 * MM}                           # under the cartilage of the arm's bones (measured on the radius 1.5 to 2.2)
SHAFT = {'radius': (0.7, 1.6, 24, 42), 'ulna': (0.7, 1.4, 27, 42), **{k: (0.4, 1.5, -14, -31) for k in HAND}}       # the long bones' wall at two heights, all in mm
TIMES = 4                                                              # how many times larger than real the slice is


class Wrist(Site):
    """The bones of the wrist, with the ends of the forearm's bones and the bases of the metacarpals."""

    def __init__(self):
        super().__init__('upper_limb', BONES, SHEETS, SHAFT, {**{k: (1, TOP) for k in ARM}, **{k: (-1, LOW) for k in HAND}}, CARTILAGE)

    def stood(self, P, k):
        return P if RIGHT else moved(P, k)

    def turned(self, N, k):
        return N if RIGHT else turned(N, k)

    @functools.lru_cache(None)
    def frame(self):
        """Of the lengthwise cut: to the right toward the little finger, up along the radius, out of the palm; from the middle of the capitate."""
        P, I = model('upper_limb', 'capitate_r')
        P = self.stood(P, 'capitate')
        a, b, c = (P[I[:, k]] - P[0] for k in range(3))
        v = (a * np.cross(b, c)).sum(1)
        up = unit(np.array([UP]))[0]
        right = unit(np.cross(up, PALM)[None])[0]
        return Frame([right, up, np.cross(right, up)], P[0] + ((a + b + c) * v[:, None]).sum(0) / (4 * v.sum()))

    def far(self, k, far):
        if k == 'ulna':                                               # (the app's goes on up the bone, past the notch of the radius)
            up = self.frame().R[1]
            top = (model('upper_limb_joint_cartilages', 'cart.ulnar_notch_of_radius_r')[0] @ up).max() + 0.5 * MM
            return lambda X: np.minimum(far(X), top - X @ up)
        if k in HAND[1:]:                                             # (and the metacarpals' past the ligaments between their bases)
            f = self.frame()
            return lambda X: np.minimum(far(X), f(self.stood(X, k))[:, 1] - BASES)
        return far

    def wall(self, k, out, q, cut):
        return super().wall(k, out, q, cut) if k in self.shaft else np.full(len(q), WALL[0])

    def seat(self, k, q, cut):
        return SEAT.get(k, WALL[1])

    def loose(self, k, q, cut):
        if k == 'scaphoid' and cut.name == 'half':                    # (closest at its upper end, loosest at its waist)
            return 0.93 + 0.14 * ramp(-q[:, 1], -13 * MM, -7 * MM)
        return super().loose(k, q, cut)


HERE = Wrist()


@functools.lru_cache(None)
def disc():
    """The disc between radius and ulna, closed: as wide as the app's own, as thick as it was measured, and led past the head of the
    ulna and its cartilage (the app's is a thin flat plate that touches them)."""
    P = model('upper_limb_ligaments', DISC + '_r')[0]
    o, ulna = P.mean(0), HERE.points('ulna')
    up = np.linalg.svd(P - o, full_matrices=False)[2][2]
    up *= np.sign(up @ HERE.frame().R[1])
    out = P[ulna.query(P)[0].argmin()] - P[HERE.points('radius').query(P)[0].argmin()]       # from the radius to the ulna's styloid process
    out = unit((out - (out @ up) * up)[None])[0]
    f = Frame([out, np.cross(up, out), up], o)
    g = shapely.convex_hull(shapely.multipoints(f(P)[:, :2]))
    m = halved(prism(g, -0.1 * MM, 0.1 * MM), lambda a, b: np.linalg.norm(a - b, axis=1) > 0.9 * MM)
    Q, I = welded(m.pos, m.tri)
    U = f(ulna.data)
    U = U[(U[:, 2] > -4 * MM) & (U[:, 2] < 8 * MM)]
    d, j = cKDTree(U[:, :2]).query(Q[:, :2], 60)
    low = lambda far: np.where(d < far, U[j, 2], 1.0).min(1)
    a, b = g.bounds[0], g.bounds[2]
    end = ramp(Q[:, 0], b - 5 * MM, b - 3 * MM)
    free = low(1.2 * MM) - CARTILAGE - 0.35 * MM + end                 # so high it may reach under the ulna, but for its end,
    grown = np.clip(low(0.7 * MM), -0.5 * MM, 3 * MM) + 0.3 * MM       # which has grown onto it, in the pit beside the styloid process
    thick = PLATE[0] + (PLATE[1] - PLATE[0]) * ramp(Q[:, 0], a + 0.45 * (b - a), b - 1 * MM)
    under = np.minimum(PLATE[0] / 2, free) - thick
    near = cKDTree(Q[:, :2]).query(Q[:, :2], 130)[1]
    for _ in range(3):
        under = np.minimum(under[near].mean(1), free - thick)
    return f.back(np.column_stack([Q[:, :2], under + np.where(Q[:, 2] > 0, thick + end * np.maximum(grown - under - thick, 0), 0)])), I


# ------------------------------------------------------------------ the two cuts
# Places that the lengthwise cut has to meet, in its frame (mm); elsewhere it runs along the middle of the bones' thickness
MEET = np.array([(-19.8, -6.7, 6.8), (-24.2, -9.5, 9.1), (-12.6, -1.8, 4.3),                     # the thumb's saddle joint and its metacarpal's base, the scaphoid's lower end
                 (-5.7, -5.3, -1.5), (6.7, 0.7, -3.6),                                           # the ligaments between trapezoid, capitate and hamate
                 (-5.9, -14.0, -0.8), (5.2, -15.3, -0.8), (15.0, -14.0, 2.2),                    # and between the bases of the metacarpals
                 (9.0, 24.2, -1.8), (15.0, 23.6, -1.8), (22.0, 22.7, -3.3), (23.6, 21.0, -4.2),  # the disc and the ulna's styloid process
                 (-17.9, 13.5, -2.0)]) * MM                                                      # the radius' styloid process


def ties(cut, B):
    """The small ligaments between the bones: in the near row they close the joints toward the forearm, elsewhere they lie where the app has them."""
    yield CARPAL, edge_tie(B['scaphoid'], B['lunate'], np.array([0, 1]), TIES[0])
    yield CARPAL, edge_tie(B['lunate'], B['triquetrum'], np.array([0.7, 0.7]), TIES[0])
    for k in (CARPAL, META):
        P, I = model('upper_limb_ligaments', k + '_r')
        own = pieces(I, len(P))
        for q in np.unique(own):
            c = shapely.Point(cut.frame(HERE.stood(P[np.unique(I[own == q])].mean(0)[None], 'capitate'))[0][:2])
            a, b = sorted(B, key=lambda n: B[n].distance(c))[:2]
            if (a in FAR and b in FAR) or (k == META and 'metacarpal_1' not in (a, b)):
                yield k, tie(B[a], B[b], c, TIES[1])


# The joints: {the part here: (the bones and ligaments that have it between them, how wide a gap still belongs to it, the bones of which it
# touches one of the first and one of the second, how thick the capsule is that closes it)}
JOINTS = {
    'bc_distal_radioulnar_cavity': (('radius', 'ulna', DISC), 1.5 * MM, ('radius', 'ulna'), 0.5 * MM),
    'bc_radiocarpal_cavity': (('radius', 'ulna', DISC, 'scaphoid', 'lunate', 'triquetrum', CARPAL), 5 * MM, (ARM, NEAR[:3]), 2.2 * MM),
    'bc_thumb_carpometacarpal_cavity': (('trapezium', 'metacarpal_1'), 2 * MM, ('trapezium', 'metacarpal_1'), 0.6 * MM),
    'bc_carpometacarpal_cavity': ((*FAR, *HAND[1:], CARPAL, META), 1.5 * MM, (FAR, HAND[1:]), 0.6 * MM),
    'bc_midcarpal_cavity': ((*NEAR[:3], *FAR, CARPAL), 2 * MM, (NEAR[:3], FAR), 0.6 * MM)}
ACROSS = {
    'bc_pisiform_cavity': (('triquetrum', 'pisiform'), 2 * MM, ('triquetrum', 'pisiform'), 0.6 * MM),
    'bc_midcarpal_cavity': ((*NEAR[:3], *FAR), 2 * MM, ((*NEAR[:3], *FAR), (*NEAR[:3], *FAR)), 0.6 * MM)}


def wrist():
    """Lengthwise through all its joints (the cut bends with the hollow of the hand and meets every joint of the wrist but the pisiform's),
    across through the pisiform's, and the corner between radius, scaphoid, lunate and capitate."""
    f, flat = HERE.frame(), [k for k in BONES if k != 'pisiform']
    half = Cut(HERE, 'half', saw_through(f, [HERE.bone(k, 0.0) for k in flat], MEET), flat, JOINTS, {DISC: disc}, ties,
               lambda k, q: CAPSULES if k != 'bc_radiocarpal_cavity' else SIDES[int(q.centroid.x > 0)])
    across = Cut(HERE, 'across', Frame([f.R[0], f.R[2], -f.R[1]], f.back([0, OVER, 0])), [*NEAR, *FAR], ACROSS)
    return View(half, across, 'half', box(-9.5 * MM, 7.5 * MM, 4.5 * MM, 21.5 * MM), TIMES)


MADE['cut_wrist'] = wrist, TIMES
