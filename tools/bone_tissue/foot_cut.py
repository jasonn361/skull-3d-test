# Cut views of the ankle and of the middle of the foot, from the app's own models of the right leg (models/lower_limb, _ligaments,
# _joint_cartilages).
#   The ankle: lengthwise through tibia, talus, navicular, calcaneus and cuboid, the outer half seen from the inner side. The cut bends
#   with the bones: the calcaneus points outward under the head of the talus, and a flat cut meets only one of the two in full;
#   from side to side through both malleoli, the back part seen from the front; and of this cut the corner where tibia, fibula and
#   talus meet, enlarged.
# How such a cut is made: joint_cut.py. What the models do not hold (the layers inside, the joints' cavities, how thick the cartilage
# is) comes from published measurements where there are any: facts_research_18.json, block "measures". Everything in metres.
import functools

import numpy as np
import shapely
from shapely.geometry import Polygon, box

from bone_cut import MADE, View, model
from cut_face import _area
from femur_cut import vertex_normals
from joint_cut import CAPSULES, SLIT, Cut, Site, closed, saw_through
from spine_cut import Frame, between, largest
from strut_field import Grain
from thorax_cut import MM, ramp, unit

LEG = 'tibia', 'fibula'
HIND = 'talus', 'calcaneus', 'navicular', 'cuboid'
THICK = {'distal_tibia': 1.15 * MM, 'trochlea_of_talus': 1.1 * MM, 'lateral_malleolus': 0.85 * MM}        # the joint cartilage of the ankle (measured: tibia 1.16, talus 1.10, fibula 0.85),
CARTILAGE = 0.7 * MM                                                   # and of the other joints of the foot (measured at the back of the foot 0.57 to 0.89)
WALL, SEAT = 0.5 * MM, 0.8 * MM                                        # compact bone of the small bones (measured on the talus 0.45 on average), and under their cartilage
SOLE = 3.4 * MM, 1.3 * MM, 5 * MM                                      # that of the calcaneus toward the sole, before its tuberosity: in the middle, at the two sides (measured 3.1 to 3.7 and 1.2 to 1.4), and how far apart these are
THALAMUS = 1.6 * MM                                                    # under its joint with the talus and before that, where the talus bears on it (thicker than elsewhere; how much: approximate)
STOUT = 0.35 * MM                                                      # so much thicker than in the models the ligaments are drawn on either side (approximate)
TOP = 68 * MM                                                          # the bones of the leg are cut off so far over the middle of the frame, about 3.5 cm over the ankle joint
SPLIT = 1.5 * MM                                                       # so far they stay from each other where the ligament between them lies
TIMES = 4                                                              # how many times larger than real the slices are


@functools.lru_cache(None)
def stout(name, upto=None):
    """A ligament of the app, closed, and somewhat thicker than there: it is only a thin sheet in the models. upto: (point, direction)
    where the view cuts it off."""
    P, I = model('lower_limb_ligaments', 'lig.%s_r' % name)
    P = P + STOUT * vertex_normals(P, I)
    return (P, I) if upto is None else between(P, I, tuple(np.array(v) for v in upto))


def upright(right):
    """The axes of a cut that stands upright: to the right (seen from above, x and z of the body), up, and toward the one who looks at it."""
    right = unit(np.array([[right[0], 0.0, right[1]]]))[0]
    return [right, [0, 1, 0], np.cross(right, [0, 1, 0])]


def ligaments(*names, **ends):
    """Some of them, as joint_cut.Cut wants them."""
    return {'lig.' + k: functools.partial(stout, k, ends.get(k)) for k in names}


# The foot from its inner side: to the right toward the heel, up, and out of the picture to the inner side; its middle lies in the tarsal canal
SIDE = Frame(upright((0.1, -1)), np.array([-80, 50, -40]) * MM)
# How the struts of the two big bones run, seen so (mm), after published sections and X-rays (facts_research_18.json, "struts")
GRAIN = {
    'talus': Grain(SIDE, [
        # upright, from the trochlea to the joint with the calcaneus
        [(-5, 34.5), (0, 24), (4, 15), (5, 7.5)], [(3, 34.5), (7, 25), (10, 17), (12, 10.5)], [(11, 31), (14, 24), (17, 17), (19, 11.5)], [(18, 24), (20.5, 19), (22.5, 15.5), (24, 12)],
        # forward through the neck into the head
        [(-12, 32), (-18, 27.5), (-24, 26), (-30, 26)], [(-7, 30), (-14, 22), (-22, 19.5), (-30, 19)], [(-2, 22), (-10, 16), (-19, 13.5), (-29, 12.5)], [(-5, 13), (-10, 11), (-17, 9), (-25, 7.5)]],
        spaces=[([(-18, 31), (-8, 31), (-5, 15), (-14, 8)], (-30, 30), 1.35)]),                          # (fewer in the neck)
    'calcaneus': Grain(SIDE, [
        # from the joint with the talus down and back to the tuberosity
        [(2.5, 1), (6, -8), (12, -19), (21, -32)], [(9, 5), (15, -5), (23, -17), (33, -32)], [(17, 7.5), (26, -2), (35, -12), (46, -25)], [(25, 9), (33, 2.5), (41, -3), (50, -10)],
        # from the joint with the cuboid back and up to the front of that joint
        [(-22, 2.5), (-15, 0.5), (-8, 0.5), (-1, 0)], [(-20, -5), (-14, -5), (-7, -3), (0, 0.5)], [(-18, -14), (-13, -12), (-6, -7.5), (1.5, -0.5)],
        # along the sole
        [(-17, -14.5), (-6, -16), (8, -21.5), (22, -32)], [(-16, -17), (-5, -20.5), (8, -26.5), (20, -34)],
        # along the back
        [(46, 0), (49, -8), (49.5, -17), (46, -28), (36, -37)]],
        spaces=[([(1, -2), (-14.5, -12.8), (13.5, -23.5)], (-14, 6), 3.2)])}                            # between them the triangle where there are hardly any


class Foot(Site):
    """Bones of the foot that meet."""

    def __init__(self, bones, sheets, shaft, ends, frame):
        super().__init__('lower_limb', bones, sheets, shaft, ends, max(THICK.get(k, CARTILAGE) for k in sheets))
        self.own, self.thick = frame, np.array([THICK.get(k, CARTILAGE) for k in sheets])

    def frame(self):
        return self.own

    def lining(self, k, X):
        tree, who = self.sheet_at(k)
        return self.thick[who[tree.query(X)[1]]]

    def apart(self, k, o):
        return SPLIT if {k, o} == set(LEG) else super().apart(k, o)

    def wall(self, k, out, q, cut):
        if k in self.shaft:
            return super().wall(k, out, q, cut)
        t = np.full(len(q), WALL)
        if k == 'calcaneus':
            (u, _, w), up = SIDE(cut.back(q)).T / MM, (out @ cut.axes)[:, 1]
            sole = SOLE[0] + (SOLE[1] - SOLE[0]) * ramp(np.abs(w + 5), 1, 1 + SOLE[2] / MM)
            t = t + (sole - WALL) * ramp(-up, 0.4, 0.8) * ramp(u, -15, -8) * (1 - ramp(u, 12, 20))
            t = t + (THALAMUS - WALL) * ramp(up, 0.1, 0.5) * ramp(u, -9, -5) * (1 - ramp(u, 26, 30))
        return t

    def seat(self, k, q, cut):
        return SEAT

    def stump(self, k):
        return super().stump(k) if k in self.shaft else WALL

    def loose(self, k, q, cut):
        return GRAIN[k].loose(cut.back(q)) if k in GRAIN else super().loose(k, q, cut)

    def grain(self, k):
        return GRAIN.get(k)


# ------------------------------------------------------------------ the ankle
ANKLE = Foot((*LEG, *HIND), ('distal_tibia', 'lateral_malleolus', 'trochlea_of_talus', 'subtalar', 'talocalcaneonavicular', 'calcaneocuboid', 'cuneonavicular', 'cuneocuboid', 'tarsometatarsal'),
             {'tibia': (0.7, 1.6, 40, 68), 'fibula': (0.8, 1.8, 20, 68)}, {k: (1, TOP) for k in LEG}, SIDE)
# Places that the lengthwise cut has to meet, in its frame (mm); elsewhere it runs along the middle of the bones' thickness
MEET = np.array([(0, 55, 5), (-7, 6, 9), (-13, 4, 7), (0, 6, 6)]) * MM  # the middle of the tibia, the joint under the head of the talus, the ligament behind it
TURN, FRONT = 19, (-82, 50, -42)                                       # the cut from side to side is turned so many degrees, so that it meets both malleoli, and goes through this place (mm)
RECESS = 47 * MM                                                       # the ligament between tibia and fibula ends at this height, about 1 cm over the joint: so far the joint's cavity goes up between them
SYNDESMOSIS = 'bc_interosseous_tibiofibular_ligament'
AHEAD = box(-1, -1, -12 * MM, 1)                                       # (the talus meets the calcaneus twice, in front of the tarsal canal and behind it)
JOINTS = {
    'bc_talocrural_cavity': (('tibia', 'talus', 'lig.posterior_tibiofibular'), 5 * MM, ('tibia', 'talus'), 1.0 * MM),
    'bc_talocalcaneal_cavity': (('talus', 'calcaneus', 'lig.interosseous_talocalcaneal'), 4 * MM, ('talus', 'calcaneus'), 0.8 * MM, box(6 * MM, -1, 1, 1)),
    'bc_talocalcaneonavicular_cavity': (('talus', 'calcaneus', 'navicular', 'lig.interosseous_talocalcaneal', 'lig.talonavicular'), 3 * MM, ('talus', ('navicular', 'calcaneus')), 0.8 * MM, AHEAD),
    'bc_calcaneocuboid_cavity': (('calcaneus', 'cuboid'), 1.2 * MM, ('calcaneus', 'cuboid'), 0.8 * MM)}
ACROSS = {
    'bc_talocrural_cavity': (('tibia', 'fibula', 'talus', SYNDESMOSIS), 1.6 * MM, (LEG, 'talus'), 1.0 * MM),
    'bc_talocalcaneal_cavity': (('talus', 'calcaneus', 'lig.interosseous_talocalcaneal', 'lig.lateral_talocalcaneal'), 3 * MM, ('talus', 'calcaneus'), 0.8 * MM, box(-1, -1, -8 * MM, 1)),
    'bc_talocalcaneonavicular_cavity': (('talus', 'calcaneus', 'lig.interosseous_talocalcaneal'), 1.6 * MM, ('talus', 'calcaneus'), 0.8 * MM, box(17 * MM, -1, 1, 1))}


def syndesmosis(cut, B):
    """The ligament between tibia and fibula, from the joint's recess up to where the view ends."""
    solid = shapely.union(B['tibia'], B['fibula'])
    yield SYNDESMOSIS, largest(_area(closed(solid, 4 * MM).difference(solid).intersection(box(-1, RECESS, 1, TOP))))


def sling(cut, B):
    """Under the head of the talus the capsule reaches from the calcaneus to the navicular, close to the head."""
    head = B['talus'].buffer(CARTILAGE + SLIT)
    yield CAPSULES, _area(head.buffer(0.8 * MM).difference(head).intersection(box(-27 * MM, 0, -12 * MM, 9 * MM)))


def ankle():
    """Lengthwise, from side to side through both malleoli, and the corner where tibia, fibula and talus meet."""
    long_, f, t = [k for k in ANKLE.bones if k != 'fibula'], ANKLE.frame(), np.radians(TURN)
    ties = 'posterior_tibiofibular', 'interosseous_talocalcaneal', 'talonavicular', 'plantar_calcaneocuboid'
    half = Cut(ANKLE, 'half', saw_through(f, [ANKLE.bone(k, 0.0) for k in long_], MEET), long_, JOINTS,
               ligaments(*ties, 'long_plantar', long_plantar=(tuple(f.back([-0.048, 0, 0])), tuple(-f.R[0]))), sling, grown=['lig.' + k for k in (*ties, 'long_plantar')],
               fills=[('lig.plantar_calcaneocuboid', ('calcaneus', 'cuboid', 'lig.plantar_calcaneocuboid'), 4 * MM, box(-28 * MM, -1, -8 * MM, -14 * MM))], seen=('fibula',), capped=True)
    ties = 'deltoid', 'interosseous_talocalcaneal', 'lateral_talocalcaneal'
    across = Cut(ANKLE, 'across', Frame(upright((np.cos(t), np.sin(t))), np.array(FRONT) * MM), [*LEG, 'talus', 'calcaneus'], ACROSS, ligaments(*ties), syndesmosis,
                 lambda k, q: 'lig.deltoid' if q.centroid.x > 20 * MM else CAPSULES, grown=['lig.' + k for k in ties],
                 fills=[('lig.deltoid', ('tibia', 'talus', 'calcaneus', 'lig.deltoid'), 5 * MM, box(20 * MM, 2 * MM, 1, 30 * MM))], capped=True)
    return View(half, across, 'across', box(-16 * MM, 26 * MM, 2 * MM, 44 * MM), TIMES)


MADE['cut_ankle'] = ankle, TIMES


# ------------------------------------------------------------------ the middle of the foot
WEDGES = 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'
META = tuple('metatarsal_%d' % i for i in range(1, 6))
ALONG, BACK = (0.0057, -0.2003, 0.9797), (-0.5309, 0.8296, 0.1727)     # along the foot, and out of its back
FORE = dict(zip(META, (34, 27, 26, 19, 15)))                           # the metatarsals are cut off at these heights in the frame (mm), about 16 before their bases: there their marrow cavities begin,
REAR = -40 * MM                                                        # talus and calcaneus at this one
SHAFT = {k: (0.5, 1.2, y - 13, y) for k, y in FORE.items()}             # the metatarsals' wall at two heights, all in mm (approximate)
MIDFOOT = Foot((*HIND, *WEDGES, *META), ('talocalcaneonavicular', 'calcaneocuboid', 'cuneonavicular', 'intercuneiform', 'cuneocuboid', 'tarsometatarsal', 'intermetatarsal'), SHAFT,
               {**{k: (-1, REAR) for k in ('talus', 'calcaneus')}, **{k: (1, y * MM) for k, y in FORE.items()}}, Frame([np.cross(ALONG, BACK), ALONG, BACK], np.array([-87.3, 50, 4.4]) * MM))
OUTSIDE = 'dorsal_intercuneiform', 'plantar_intercuneiform', 'dorsal_cuneocuboid', 'plantar_cuneocuboid'
TIED = 'interosseous_cuneometatarsal', 'interosseous_intercuneiform', 'interosseous_cuneocuboid', 'interosseous_metatarsal'
# Places that the cut from above has to meet, in its frame (mm): the ligaments between the bones, each at a height at which the app has
# it, and the middle of metatarsal II where it is cut off
LIGAMENTS = np.array([(-5, 24, 4.5), (0, 24, 5), (-8.4, 17, 2.3), (9, 10, -1.5), (-12, 10, 3.5), (-3, 3.4, 6), (6.6, -0.7, 1), (23, 8, 0.5), (13, 15, 3), (3, 18, 5.5)]) * MM
BARE = Polygon(np.array([(0, 17.5), (3.3, 17.5), (12.6, 15), (23.6, 7.8), (40, 7.8), (40, 40), (0, 40)]) * MM)           # beyond the ligaments between the metatarsals, where the models have some cartilage too
ARCH = 32, -18, (-85, 48, 8)                                           # the cut across: turned and tipped so many degrees, so that it meets the ligaments between its four bones, and through this place (mm)
COMMON = 'bc_cuneonavicular_cavity'
FORWARD = {
    'bc_talocalcaneonavicular_cavity': (('talus', 'navicular'), 3 * MM, ('talus', 'navicular'), 0.8 * MM),
    'bc_calcaneocuboid_cavity': (('calcaneus', 'cuboid'), 1.2 * MM, ('calcaneus', 'cuboid'), 0.8 * MM),
    'bc_first_tarsometatarsal_cavity': (('medial_cuneiform', 'metatarsal_1'), 1.5 * MM, ('medial_cuneiform', 'metatarsal_1'), 0.8 * MM),
    'bc_lateral_tarsometatarsal_cavity': (('cuboid', 'metatarsal_4', 'metatarsal_5', 'lig.interosseous_metatarsal'), 1.2 * MM, ('cuboid', ('metatarsal_4', 'metatarsal_5')), 0.8 * MM),
    COMMON: (('navicular', *WEDGES, 'cuboid', *META[1:4], *('lig.' + k for k in TIED)), 1.2 * MM, (('navicular', *WEDGES, 'metatarsal_3'), (*WEDGES, 'cuboid', *META[1:4])), 0.8 * MM,
             box(-1, -1, 1, 16 * MM), ('navicular', 'cuboid'))}            # (none of it beyond the ligaments between the metatarsals)


def midfoot():
    """From above, slanting through all its joints; across through the cuneiforms and the cuboid; and the corner where the ligament from
    the medial cuneiform to metatarsal II lies."""
    half = Cut(MIDFOOT, 'half', saw_through(MIDFOOT.frame(), [MIDFOOT.bone(k, 0.0) for k in MIDFOOT.bones], LIGAMENTS), MIDFOOT.bones, FORWARD,
               ligaments(*TIED), grown={**dict.fromkeys('lig.' + k for k in TIED), 'lig.interosseous_cuneometatarsal': ('medial_cuneiform', 'lateral_cuneiform', *META[1:4])},
               fills=[*(('lig.interosseous_intercuneiform', (*two, 'lig.interosseous_intercuneiform', 'lig.interosseous_cuneometatarsal'), 3 * MM, where)
                        for two, where in ((WEDGES[:2], box(-17 * MM, 4 * MM, -4 * MM, 15 * MM)), (WEDGES[1:], box(-10 * MM, -1 * MM, 3 * MM, 9 * MM)))),
                      ('lig.interosseous_cuneometatarsal', ('lateral_cuneiform', 'cuboid', *META[2:4], 'lig.interosseous_cuneometatarsal'), 2 * MM, box(6 * MM, 5 * MM, 13 * MM, 12 * MM))], bare=BARE, capped=True)
    (turn, tip), ties = np.radians(ARCH[:2]), (*TIED[1:3], *OUTSIDE)
    right, up = np.array([np.cos(turn), 0, np.sin(turn)]), np.array([0, 1.0, 0])
    up = np.cos(tip) * up - np.sin(tip) * np.cross(right, up)
    across = Cut(MIDFOOT, 'across', Frame([right, up, np.cross(right, up)], np.array(ARCH[2]) * MM), (*WEDGES, 'cuboid'),
                 {COMMON: ((*WEDGES, 'cuboid', *('lig.' + k for k in TIED[1:3])), 1.2 * MM, (WEDGES, (*WEDGES, 'cuboid')), 0.8 * MM)},
                 ligaments(*ties), grown=['lig.' + k for k in ties], fills=[('lig.interosseous_intercuneiform', (*WEDGES[1:], 'lig.interosseous_intercuneiform'), 1.2 * MM, box(-10 * MM, 8 * MM, 0, 20 * MM))],
                 seen=('navicular',), capped=True)
    return View(half, across, 'half', box(-17 * MM, 7 * MM, 1 * MM, 25 * MM), TIMES)


MADE['cut_midfoot'] = midfoot, TIMES
