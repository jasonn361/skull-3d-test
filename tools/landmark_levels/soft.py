"""The ends of muscles and ligaments: the ground a muscle has on the bones it arises from and ends on, and a ligament on the
bones it holds.

tools/soft_landmarks/build.py paints them where the part lies within 3 mm of those bones, counted from where it comes nearest
to any of them. That goes wrong in several ways, put right here:

    several bones   The nearest bone set the measure for all of them, so a muscle with an end on four fingers was painted on one.
                    Here every bone (every place on a bone) that the relation rows name counts from its own nearest point.
    moved places    A row often names a place on a bone (the iliac fossa), and the areas of many of those are painted anew by
                    the other files here: the muscle's end follows them. WHERE names places where the rows say too little.
    long muscles    A muscle that lies along a bone was painted on it far past the part it arises from. SPAN says how far that
                    part reaches.
    flat muscles    One that lies flat on the bone it comes from was painted over nearly its whole length. RULES says where its
                    bony end is, and where the ends of some small muscles are that stand off their bone or cartilage.
    tips            What a muscle is drawn past the line it is fastened to belongs to that end too, but for the free lower ends of
                    sheets fastened along an edge (FREE).
    ligaments       Those between two small bones lie within 3 mm of both, and both ends covered the same ground. Here each
                    place belongs to the bone it is nearest to; a capsule is fastened along its rims and a band by its ends,
                    however near a bone runs to the rest of it. LIGAMENTS has the ones that need a rule of their own.

Where a muscle arises, and how far along the bone, is as the Vo Truong Toan lecture has it (face p. 30 to 35, arm p. 83 to 94,
leg p. 112 to 133), read against Wikipedia's articles on the single muscles, most of them Gray's text. For the flat muscles:
    corrugator supercilii   the inner end of the superciliary arch (VTT p. 30). The bony end reaches from 4.3 +- 1.9 to 13.9 +-
                    4.3 mm beside the midline (doi 10.1007/s00276-013-1174-5), from 2.9 +- 1.0 to 14.0 +- 2.8 mm (Janis et al.
                    2007, Plast Reconstr Surg 120:1647).
    levator anguli oris     the canine fossa (VTT p. 32), about 1 cm below the infraorbital foramen (Radiopaedia); on the muscle
                    its upper end, as high as Z-Anatomy's own patch of it.
    flexor digitorum profundus      its top lies above the shaft, in the hollow on the inner side of the coronoid process (Gray 1918,
                    in Wikipedia's articles on the ulna and on that process).
Two that arise along one line past several places:
    masseter        the whole lower border of the cheekbone and the zygomatic arch, in front up to the zygomatic process of the
                    maxilla (VTT and the other sources of its card; Gray, in Wikipedia's article on it).
    vastus lateralis    from the greater trochanter down the outer lip of the gluteal tuberosity to that of the linea aspera (Gray, in
                    Wikipedia's article on it; Elsevier Complete Anatomy, origin of vastus lateralis muscle, 21632).
The ends of a ligament are those its own card names (the line "Attachments"), and:
    anterior, posterior longitudinal ligament   the front, the back of each vertebra's body from its upper to its lower border;
                    between two of them lies the disc, which the ligament is attached to as well (VTT p. 57, Kenhub).
    arcuate popliteal ligament      from the head of the fibula one limb to the lateral condyle of the femur, one to the back of
                    the tibia's intercondylar area (Gray).

Left to others: the muscles of back and chest wall and the pectoralis major (OTHERS: fastened along its rim, not by the face
that lies on the ribs), and the ends in CLOSE and FREE_END in tools/soft_landmarks/build.py (muscles thinner than the band
painted here; serratus anterior and pectoralis minor, which lie on the ribs they pass and arise only with the tips of their
slips). What REACH there says of muscles that lie along their bone all the way holds here too."""
import glob, itertools, os, re, sys
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, P, Solid, along, unit  # noqa: E402

MUSCLES = {'head_muscles', 'neck_muscles', 'upper_limb_muscles', 'lower_limb_muscles', 'pelvic_muscles'}
BANDS_OF_THE_SPINE = ('lig.anterior_longitudinal', 'lig.posterior_longitudinal')
KINDS = ('origin', 'insertion')
BANDS = (0.003, 0.005, 0.008)       # m: a muscle's end is what lies this near to its bone, more than at its nearest point (the next
LEAST = 2.5e-5                      # one, where that gives less than this, m2: too small to see and to tap)
FAR = 0.010                         # m: a bone the muscle does not come this near to has no part in its end, unless none does
NEXT = 0.002                        # m: a muscle of several bodies has the end at a place on the body nearest to it, and on those that come as near
                                    # to it as to any other place, or this much less
LINES = re.compile('line$|linea|border|crest|ridge|margin|pecten|arch$|notch|groove|scapula.spine|gluteal_tuberosity|temporal_process|temporal_bone.zygomatic')
OFF, STRIP = 0.010, 0.002           # m: how much further than its nearest point a muscle can be from such a line it is fastened along; half
                                    # the width of its end there
TIP, OVER, OUT = 0.6, 0.12, 0.018   # what lies further out than this share of an end belongs to it, up to this much of the muscle, if the
SIDE = 0.25                         # muscle's tip is no further off (m); not where the end runs along the muscle's side (its middle nearer to
                                    # the muscle's than this share of its length)
SHARED, KEPT = 0.10, 0.35           # two ends of a ligament that share more than this much of the smaller one are parted; each keeps at least
                                    # this much of what it was
CLEAN = 0.003                       # m: no spot of an end further than this from where it ends (a large triangle at its border can leave one)
FACING = 0.001                      # m: how far before a ligament's surface its bones are measured from: of a thin disc each face has its bone
RIM, END = (0.006, 0.25, 0.002), (0.003, 0.35, 0.18)      # how far a capsule is fastened from its rim (m; or this share of the rim's size, if that is
                                    # less, but the last at least), a band
BY, SCRAP = 0.0035, 0.05            # one of several bands lies between two bones that come this near to it (m); one that has less than this share of
TINY = 6e-5                         # the most any has of it only passes. A band smaller than this (m2, all round) has an end on either side, however
MEET, SMALL, WIDE = 0.25, 0.1, 0.5  # near both bones run to all of it; so has a larger one of several where its ends share this much of the smaller
                                    # one, or have less or more of it than this
PASSING = ('lig.superior_costotransverse',)     # each of its bands goes from a rib to the vertebra above; the twelfth rib's runs past the eleventh rib on its way
RIBS = {'radiate_head_of_rib': 0, 'intra_articular_costal': 0.005}      # from a rib to the two vertebrae beside its head: those that have a part of it
                                    # or lie this near (m; the one inside the joint is fastened to the disc between the two)
NO_BAND = re.compile('_disc|labrum|menisc|annular|membrane|sacroiliac|pubic|intercornual')      # from its end (or, if more)
STEP = {'muscle': 0.0009, 'lig': 0.0006}
PAGES, SHAPES = {}, {}
MEANS = {'zygomatic_arch': ('zygomatic_bone.temporal_process', 'temporal_bone.zygomatic_process')}      # (one name for places on two bones)
# Ends whose rows name less than the muscle is fastened to, or a wider place: all their places (a bone, a landmark on it).
WHERE = {
    'gastrocnemius.origin': ('femur',),
    'adductor_hallucis.origin': (*(f'metatarsal_{i}.{x}' for i in (2, 3, 4) for x in ('base',)), *(f'metatarsal_{i}.head' for i in (3, 4, 5)), 'cuboid', 'lateral_cuneiform'),
    'subclavius.origin': ('rib_1', 'cartilage.costal_1'),
    'brachioradialis.origin': ('humerus',), 'extensor_indicis.origin': ('ulna',),
    'obturator_internus.origin': ('hip_bone.obturator_foramen', 'lig.obturator_membrane'),
    'obturator_externus.origin': ('hip_bone.obturator_foramen', 'lig.obturator_membrane'),
    'vastus_medialis.origin': ('femur.intertrochanteric_line', 'femur.spiral_line', 'femur.linea_aspera', 'femur.medial_supracondylar_line'),
    'biceps_femoris.insertion': ('fibula.head',), 'short_head_of_biceps_femoris.insertion': ('fibula.head',),
    'thyrohyoid.origin': ('larynx.thyroid_cartilage.oblique_line',),
    'sternothyroid.insertion': ('larynx.thyroid_cartilage.oblique_line',),
    'rectus_capitis_posterior_major.insertion': ('occipital_bone',),
    'anconeus.insertion': ('ulna',),
    # (along one line from the first place to the last: what lies between them belongs to it as well)
    'masseter.origin': ('maxilla.zygomatic_process', 'zygomatic_bone', 'temporal_bone.zygomatic_process'),
    'vastus_lateralis.origin': ('femur.greater_trochanter', 'femur.gluteal_tuberosity', 'femur.linea_aspera'),
}
# How far along a bone (along the place on it that is named) a muscle arises or ends, as shares of its length from above.
SPAN = {
    'coracobrachialis.insertion': {'humerus': (0.30, 0.60)}, 'brachialis.origin': {'humerus': (0.33, 0.92)}, 'triceps_brachii.origin': {'humerus': (0, 0.92)},
    'teres_minor.origin': {'scapula.lateral_border': (0, 0.67)}, 'teres_major.origin': {'scapula.lateral_border': (0.5, 1)},
    'flexor_digitorum_superficialis.origin': {'radius.anterior_border': (0, 0.5)}, 'flexor_digitorum_profundus.origin': {'ulna': (0, 0.75)},
    'flexor_pollicis_longus.origin': {'radius': (0, 0.75)}, 'flexor_carpi_ulnaris.origin': {'ulna.posterior_border': (0, 0.67)},
    'brachioradialis.origin': {'humerus': (0, 0.88)}, 'supinator.insertion': {'radius': (0.08, 0.40)},
    'abductor_pollicis_longus.origin': {'radius': (0, 0.67), 'ulna': (0, 0.6)}, 'extensor_pollicis_longus.origin': {'ulna': (0, 0.67)}, 'extensor_indicis.origin': {'ulna': (0, 0.92)},
    'vastus_lateralis.origin': {'femur.linea_aspera': (0, 0.5)}, 'vastus_intermedius.origin': {'femur': (0, 0.70)}, 'plantaris.origin': {'femur.lateral_supracondylar_line': (0.5, 1)},
    'tibialis_anterior.origin': {'tibia.lateral_surface': (0, 0.67)}, 'extensor_hallucis_longus.origin': {'fibula': (0, 0.67)},
    'extensor_digitorum_longus.origin': {'fibula': (0, 0.75)}, 'fibularis_tertius.origin': {'fibula': (0, 0.95)}, 'fibularis_longus.origin': {'fibula.lateral_surface': (0, 0.67)},
    'fibularis_brevis.origin': {'fibula': (0, 0.95)}, 'soleus.origin': {'fibula.posterior_surface': (0, 0.33), 'tibia.medial_border': (0, 0.67)},
    'flexor_hallucis_longus.origin': {'fibula': (0, 0.93)}, 'flexor_digitorum_longus.origin': {'tibia': (0, 0.70)},
    'tibialis_posterior.origin': {'tibia': (0, 0.67), 'fibula': (0, 0.67)}, 'popliteus.insertion': {'tibia': (0, 0.30)},
}
# Sheets fastened along the edge of a bone or a tendon: what is drawn past its lower end lies free.
FREE = {'adductor_longus.insertion', 'vastus_medialis.insertion'}
# Fastened along its rim: tools/soft_landmarks/build.py paints it.
OTHERS = {'muscle.pectoralis_major'}
UP, DOWN, FRONT, BACK = np.array([0, 1.0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), np.array([0, 0, -1.0])
# Muscles that lie flat on the bone they come from, and those that begin at a part of it that has no landmark of its own.
RULES = {
    'corrugator_supercilii.origin': lambda V, m: abs(V.p[:, 0]) < 0.014,
    'levator_anguli_oris.origin': lambda V, m: furthest(V, UP, 0.0065),
    'depressor_septi_nasi.origin': lambda V, m: furthest(V, DOWN, 0.0045),
    'mentalis.origin': lambda V, m: furthest(V, UP, 0.006),
    'depressor_anguli_oris.origin': lambda V, m: edge(V, DOWN, 0.005),
    'zygomaticus_major.origin': lambda V, m: m & furthest(V, outward(V), 0.010),
    'zygomaticus_minor.origin': lambda V, m: m & furthest(V, outward(V), 0.010),
    'orbicularis_oculi.origin': lambda V, m: m & (abs(V.p[:, 0]) < 0.018),
    'orbicularis_oris.origin': lambda V, m: m & (abs(V.p[:, 0]) < 0.012) & (furthest(V, UP, 0.009) | furthest(V, DOWN, 0.007)),
    'inferior_oblique.origin': lambda V, m: furthest(V, -outward(V), 0.006),
    'occipitalis.origin': lambda V, m: edge(V, DOWN, 0.005),
    'flexor_digitorum_profundus.origin': lambda V, m: m | V.near(place('ulna_r', None, (0, 0.21)), 0.003),
    'vastus_lateralis.origin': lambda V, m: m | gap(V, 'femur_r', 'femur.gluteal_tuberosity', 'femur.greater_trochanter'),
    'subclavius.origin': lambda V, m: m & furthest(V, -outward(V), 0.022),                          # (where the first rib joins its cartilage: it lies on the rib for 3 cm more)
    'subclavius.insertion': lambda V, m: m & nearer(V, 'clavicle_r', 'rib_1_r'),                    # (squeezed in between the two there: only the side to the collarbone)
    'palmaris_longus.insertion': lambda V, m: furthest(V, DOWN, 0.07) & (breadth(V) > 0.011),       # (the palm's sinew sheet itself)
    'lumbricals_hand.insertion': lambda V, m: m & furthest(V, DOWN, 0.010, each=True),              # (these end in the back sinew of their
    'extensor_digitorum_brevis.insertion': lambda V, m: m & furthest(V, FRONT, 0.015, each=True),   # finger or toe and lie along it before)
    'flexor_pollicis_brevis.origin': lambda V, m: m & furthest(V, unit(0.55 * UP + 0.32 * BACK - 0.83 * outward(V)), 0.010, each=True),
    'risorius.origin': lambda V, m: m & furthest(V, unit(BACK + outward(V)), 0.012),
    'lateral_pterygoid.origin': lambda V, m: m & furthest(V, unit(FRONT - outward(V)), 0.022, each=True),
    'cricothyroid.origin': lambda V, m: m & furthest(V, unit(DOWN + FRONT), 0.005, each=True),
    'cricothyroid.insertion': lambda V, m: m & furthest(V, unit(UP + BACK), 0.005, each=True),
    'transverse_arytenoid.origin': lambda V, m: m & (abs(V.p[:, 0]) > 0.002), 'transverse_arytenoid.insertion': lambda V, m: m & (abs(V.p[:, 0]) > 0.002),
    'superior_pharyngeal_constrictor.origin': lambda V, m: edge(V, FRONT, 0.004) & furthest(V, FRONT, 0.016),
    # (muscles that stand off what they are fastened to in the model: their own ends)
    'superficial_transverse_perineal.insertion': lambda V, m: furthest(V, -outward(V), 0.004),
    'deep_transverse_perineal.insertion': lambda V, m: furthest(V, -outward(V), 0.004),
}


LIGAMENTS = {       # (where the bone that runs near a ligament says too much, or a drawn end stands off the bone it goes to)
    'iliofemoral.femur': lambda V, on: furthest(V, outward(V), 0.009) | furthest(V, DOWN, 0.016),               # the ends of both its arms
    'head_of_femur.hip_bone': lambda V, on: furthest(V, FRONT, 0.010) | furthest(V, DOWN, 0.007),               # either side of the notch
    'head_of_femur.femur': lambda V, on: furthest(V, unit(UP + BACK), 0.009),                                   # the fovea
    'arcuate_popliteal.femur': lambda V, on: furthest(V, UP, 0.010),                                            # the lateral condyle
    'arcuate_popliteal.tibia': lambda V, on: furthest(V, -outward(V), 0.006),                                   # the back of the intercondylar area
    'deltoid.talus': lambda V, on: on['talus'] & ~same(V, on['calcaneus']) & furthest(V, DOWN, 0.012, each=True),                                   # (the band to the calcaneus passes it)
    'tibial_collateral.tibia': lambda V, on: (low := furthest(V, DOWN, 0.020)) | on['tibia'] & ~same(V, low),
    'patellar.tibia': lambda V, on: V.p[:, 1] < place('tibia_r', 'tibia.tibial_tuberosity')[:, 1].max(),
    'medial_patellar_retinaculum.tibia': lambda V, on: edge(V, DOWN, 0.010) & V.near(place('tibia_r', None), 0.006),
    'lateral_patellar_retinaculum.tibia': lambda V, on: edge(V, DOWN, 0.010) & V.near(place('tibia_r', None), 0.006),
    'long_plantar.calcaneus': lambda V, on: furthest(V, BACK, 0.035),
    'medial_meniscus.tibia': lambda V, on: horns(V, outward(V)), 'lateral_meniscus.tibia': lambda V, on: horns(V, -outward(V)),
    'ulnar_collateral_elbow.humerus': lambda V, on: furthest(V, unit(UP + BACK - 2 * outward(V)), 0.010),
    'ulnar_collateral_elbow.ulna': lambda V, on: on['ulna'] | furthest(V, outward(V), 0.005),
    'sacrospinous.sacrum': lambda V, on: edge(V, -outward(V), 0.006) & nearer(V, 'sacrum', 'coccyx'),           # (their broad ends go on from the sacrum
    'sacrospinous.coccyx': lambda V, on: edge(V, -outward(V), 0.006) & nearer(V, 'coccyx', 'sacrum'),           # to the coccyx, Gray 1918)
    'sacrospinous.hip_bone': lambda V, on: one_end(V, on, 'hip_bone') & close(V, 'hip_bone', 0.005), 'sacrotuberous.hip_bone': lambda V, on: one_end(V, on, 'hip_bone'),
    'sacrotuberous.sacrum': lambda V, on: one_end(V, on, 'sacrum', 'coccyx') & nearer(V, 'sacrum', 'coccyx'),
    'sacrotuberous.coccyx': lambda V, on: one_end(V, on, 'sacrum', 'coccyx') & nearer(V, 'coccyx', 'sacrum'),
    'superior_tibiofibular_capsule.tibia': lambda V, on: belt(V, to_the_tibia()) > 0.65, 'superior_tibiofibular_capsule.fibula': lambda V, on: belt(V, to_the_tibia()) < 0.35,
    'conus_elasticus.larynx.thyroid_cartilage': lambda V, on: furthest(V, FRONT, 0.004), 'conus_elasticus.larynx.cricoid_cartilage': lambda V, on: (on['larynx.cricoid_cartilage'] | edge(V, DOWN, 0.003)) & ~furthest(V, FRONT, 0.0045),
    'median_cricothyroid.larynx.thyroid_cartilage': lambda V, on: furthest(V, UP, 0.002), 'median_cricothyroid.larynx.cricoid_cartilage': lambda V, on: furthest(V, DOWN, 0.002),
    'thyroepiglottic.larynx.epiglottis': lambda V, on: furthest(V, UP, 0.002), 'thyroepiglottic.larynx.thyroid_cartilage': lambda V, on: furthest(V, DOWN, 0.002),
    'cricotracheal.larynx.cricoid_cartilage': lambda V, on: belt(V, UP) > 0.65,             # the windpipe's first ring is not in the app
    # two capsules of 5 mm, whose rims are slits: the third of the wall next to each cartilage
    'cricothyroid_capsule.larynx.thyroid_cartilage': lambda V, on: belt(V, between(V, 'larynx.thyroid_cartilage', 'larynx.cricoid_cartilage')) > 0.67,
    'cricothyroid_capsule.larynx.cricoid_cartilage': lambda V, on: belt(V, between(V, 'larynx.thyroid_cartilage', 'larynx.cricoid_cartilage')) < 0.33,
    'cricoarytenoid_capsule.larynx.arytenoid_cartilage': lambda V, on: belt(V, between(V, 'larynx.arytenoid_cartilage', 'larynx.cricoid_cartilage')) > 0.67,
    'cricoarytenoid_capsule.larynx.cricoid_cartilage': lambda V, on: belt(V, between(V, 'larynx.arytenoid_cartilage', 'larynx.cricoid_cartilage')) < 0.33,
    'distal_radioulnar_disc.ulna': lambda V, on: furthest(V, -outward(V), 0.004),          # its tip, at the root of the styloid process (Gray)
    # from the styloid process of the ulna one bundle to the triquetrum's side, which it passes on its way, and one to the pisiform (Gray)
    'ulnar_collateral_wrist.ulna': lambda V, on: furthest(V, unit(UP + 0.5 * BACK - 0.8 * outward(V)), 0.005), 'ulnar_collateral_wrist.pisiform': lambda V, on: furthest(V, FRONT, 0.005),
    'ulnar_collateral_wrist.triquetrum': lambda V, on: furthest(V, DOWN, 0.004) & close(V, 'triquetrum', 0.003),
    # from the transverse ligament up to the occipital bone and down to the back of the axis: in the middle neither is fastened to bone
    'cruciform_longitudinal.occipital_bone': lambda V, on: furthest(V, UP, 0.005), 'cruciform_longitudinal.axis': lambda V, on: furthest(V, DOWN, 0.005),
    # the plate in the second rib's joint with the breastbone: from the tip of the costal cartilage to the joint between manubrium
    # (its upper face there) and body (its lower face) (Gray 1918; Kenhub, sternocostal joints)
    'intra_articular_sternocostal.cartilage.costal_2': lambda V, on: furthest(V, outward(V), 0.0028),
    'intra_articular_sternocostal.manubrium': lambda V, on: furthest(V, -outward(V), 0.0028) & facing(V, UP, 0.0015),
    'intra_articular_sternocostal.sternum_body': lambda V, on: furthest(V, -outward(V), 0.0028) & ~facing(V, UP, 0.0015),
    # the disc between clavicle and breastbone: above and behind on the clavicle, below on the first rib's cartilage and the breastbone
    # (Gray 1918; PMC8982694; GPnotebook); the other two: each face to the bone it looks at
    'sternoclavicular_disc.clavicle': lambda V, on: (r := rim_of_a_disc(V))[0] & (r[1] @ unit(UP + 0.7 * BACK) > 0.45),
    'sternoclavicular_disc.manubrium': lambda V, on: (r := rim_of_a_disc(V))[0] & (r[1] @ DOWN > 0.6) & ~on['cartilage.costal_1'],
    'acromioclavicular_disc.scapula': lambda V, on: facing(V, outward(V)), 'acromioclavicular_disc.clavicle': lambda V, on: ~facing(V, outward(V)),
    'tmj_disc.temporal_bone': lambda V, on: facing(V, UP), 'tmj_disc.mandible': lambda V, on: ~facing(V, UP),
}


def outward(V):
    """The way from the middle of the body to the side a part lies on."""
    return np.array([np.sign(V.p[:, 0].mean()), 0, 0])


def furthest(V, way, deep, each=False):
    """The end of a muscle that lies furthest this way, so deep (m); each: of each of its bodies."""
    x = V.p @ way; at = bodies(V) if each else np.zeros(len(x), int); top = np.full(at.max() + 1, -np.inf); np.maximum.at(top, at, x); return x > top[at] - deep


def nearer(V, bone, other):
    """Which points lie nearer to one bone than to another."""
    one, two = (cKDTree(place(b, None)).query(V.p)[0] for b in (bone, other)); return one < two


def close(V, bone, reach):
    """Which points lie no further than this from the bone of their own side."""
    return cKDTree(place(bone + ('_l' if V.p[:, 0].mean() > 0 else '_r'), None)).query(V.p)[0] < reach


def between(V, bone, other):
    """The way to one bone from another, where a part lies between the two."""
    a, b = (np.vstack([x for x in (place(k, None), place(k + ('_l' if V.p[:, 0].mean() > 0 else '_r'), None)) if x is not None]) for k in (bone, other))
    return unit((a[cKDTree(a).query(V.p)[1]] - b[cKDTree(b).query(V.p)[1]]).mean(0))


def breadth(V, wide=0.002):
    """How broad a muscle is at the height of each point."""
    t = cKDTree(V.p[:, 1:2]); return np.array([np.ptp(V.p[j, 0]) for j in t.query_ball_point(t.data, wide)])


def edge(V, way, deep, wide=0.003):
    """The same all along the edge of a sheet: at each place across it counted from the edge there."""
    across = np.array([abs(way[1]), 0, 0]) if way[1] else UP; x, t = V.p @ way, cKDTree((V.p @ across)[:, None])
    return x > np.array([x[j].max() for j in t.query_ball_point(t.data, wide)]) - deep


def gap(V, bone, one, other, deep=0.003):
    """The strip of a muscle along the shortest way from one place on a bone to another."""
    a, b = place(bone, one), place(bone, other); r, i = cKDTree(b).query(a); return V.near(V.onto(along(np.array([a[r.argmin()], b[i[r.argmin()]]]), 0.001)), deep)


def to_the_tibia():
    """The way the fibula's facet for the tibia looks."""
    V = Solid.of('lower_limb', 'fibula_r', 0.0012); return unit(V.n[V.painted(PAGES.setdefault('lower_limb', P.Page('lower_limb')).marks['fibula.head_articular_facet']['full'])].mean(0))


def horns(V, way, deep=0.008):
    """The two ends of a meniscus, which both point this way: one in the front half, one in the back half."""
    front = V.p[:, 2] > (V.p[:, 2].max() + V.p[:, 2].min()) / 2; x = V.p @ way; return np.where(front, x > x[front].max() - deep, x > x[~front].max() - deep)


def same(V, mask):
    """The whole of the bodies (bands) that carry some of these points."""
    at = bodies(V); return np.isin(at, np.unique(at[mask]))


def rim_of_a_disc(V, wide=0.003):
    """The rim of a thin disc and, for each point, which way it lies from the middle."""
    c = V.p.mean(0); x, y, _ = np.linalg.svd(V.p[::5] - c, full_matrices=False)[2]; q = V.p - c; way = np.outer(q @ x, x) + np.outer(q @ y, y); r = np.linalg.norm(way, axis=1); at = np.floor(np.arctan2(q @ y, q @ x) / np.pi * 18).astype(int) + 18
    most = np.zeros(37); np.maximum.at(most, at, r); return r > most[at] - wide, way / np.maximum(r, 1e-9)[:, None]


def facing(V, way, over=0.004):
    """Which face of a disc a point lies on: as most of its neighbourhood looks."""
    i = V.tree_of_places.query_ball_point(V.p, over, workers=-1); m = V.n @ way > 0; same = [k[(V.n[k] @ V.n[j]) > 0] for j, k in enumerate(map(np.asarray, i))]; return np.array([(V.n[k] @ way).mean() > 0 for k in same])


def pages_of(part):
    """The pages whose model has a part (not the joined views, nor the inside views: a part's name is there on its cut face)."""
    return [r for r in B.REG if 'view' not in r and not B.REG[r].get('cut_of') and part in B.meshes(r, 'full')]


def place(bone, mark, span=None):
    """Points on a bone (a cartilage, another soft part), narrowed to a landmark's own area where one is named, and to a share
    of its length."""
    home = B.bone_home(bone) or next(iter(pages_of(bone)), None)
    if home is None:
        return None
    V = Solid.of(home, bone, 0.0012); q = V.p; page = PAGES.setdefault(home, P.Page(home)); k = next((k for k in (f'{mark}@{bone}', mark) if k in page.marks), None)
    if k and 'curve' in page.by[k]:
        q = np.vstack([np.array(c) for c in page.by[k]['curve']['full']])
    elif k:
        m = page.marks[k]['full']; q = V.p[V.painted(m)] if 't' in m else np.vstack([np.array(x).reshape(-1, 6)[:, :3] for x in m.get('l') or [d[:6] for d in m['d']]])
    if span:
        down = (q[:, 1].max() - q[:, 1]) / np.ptp(q[:, 1]); q = q[(down >= span[0]) & (down <= span[1])]
    return q


def joined(a, b, n):
    """Which of n things hang together, each a joined to its b: a number for each."""
    return connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1]


def bodies(V):
    """Which of the separate bodies of a muscle (its bellies, its heads) each point lies on."""
    c = np.unique(np.round(V.v, 5), axis=0, return_inverse=True)[1].reshape(-1)[V.f]; return joined(np.r_[c[:, 0], c[:, 1]], np.r_[c[:, 1], c[:, 2]], c.max() + 1)[c[:, 0]][V.tri]


def named(part, kind):
    """The places a muscle's rows name for this end: [(bone, landmark or None)]; the tendon it ends in, where no bone is near."""
    entity = B.content_id(part); side = part[-1] if part[-2:] in ('_r', '_l') else 'r'; name = f'{entity.split(".", 1)[-1]}.{kind}'
    if name in WHERE:
        return [x for b in WHERE[name] for x in ([(f'{b}_{side}', None)] if b.startswith('lig.') else B.resolve(b, side))], []
    at = B.attachments(entity, part, [])[0][kind]
    if part[-2:] not in ('_r', '_l') and kind == 'insertion' and entity.endswith('sphincter'):      # (a ring of two halves)
        at = at + [(b[:-1] + 'l', m) for b, m in at if b.endswith('_r')]
    for r in B.RELS.get(entity, []):
        if r['type'] == kind and r['b'] in MEANS:
            at = at + [x for b in MEANS[r['b']] for x in B.resolve(b, side)]
    more = [(b if b[-2:] in ('_r', '_l') else f'{b}_{side}', None) if b.startswith(B.SOFT_ENDS) else x for b in B.EXTRA.get(entity, {}).get(kind, []) for x in ([None] if b.startswith(B.SOFT_ENDS) else B.resolve(b, side))]
    return at, more


def reached(V, part, kind):
    """Which points of a muscle lie on the places its rows name for this end (None: nothing near), and how near it comes to
    each of them. The bodies of a muscle that falls into several count one by one."""
    gaps, turn = {}, lambda b: [-1, 1, 1] if part.endswith('_l') and b.endswith('_r') else 1        # (the arm and the leg have a right side only)
    spans = SPAN.get(f'{B.content_id(part).split(".", 1)[-1]}.{kind}', {}); at = bodies(V); size = np.bincount(at, V.a); bellies = np.where(size > 0.05 * size.sum())[0]
    for places in named(part, kind):
        far = {}
        for bone, mark in places:
            c = re.sub('_[rl]$', '', bone); q = place(bone, mark, spans.get(mark) or (None if any('.' in k for k in spans if k.startswith(c)) else spans.get(c)))
            if q is not None and len(q):
                q = q * turn(bone); far[bone, mark] = cKDTree(q).query(V.p)[0], q
        gaps.update({k: d.min() for k, (d, _) in far.items()}); nearest = min((d.min() for d, _ in far.values()), default=np.inf); on = np.zeros(len(V.p), bool)
        if nearest > B.GAP_MAX:
            continue
        for one in bellies:
            here = at == one; near = {k: d[here].min() for k, (d, _) in far.items()}; least = min(near.values(), default=np.inf)
            for k, (d, q) in far.items():
                if least > max(FAR, nearest + NEXT) or near[k] > (max(FAR, least) if near[k] < d.min() + 1e-6 else least + NEXT):
                    continue
                m = here & next((d < near[k] + x for x in BANDS[:-1] if V.a[here & (d < near[k] + x)].sum() > LEAST), d < near[k] + BANDS[-1])
                if k[1] and LINES.search(k[1]):     # (drawn a little off the ridge in places: the muscle's nearest points there)
                    r, i = cKDTree(V.p[here]).query(q); i = i[r < near[k] + OFF]; m |= here & (cKDTree(V.p[here][i]).query(V.p)[0] < STRIP)
                on |= m
        if on.any():
            return on, gaps
    return None, gaps


def to_the_tip(V, on, other):
    """An end and what lies beyond it: a muscle that is drawn past the line it is fastened to ends there all the same."""
    at = bodies(V); out = on.copy(); middle = lambda m: np.average(V.p[m], axis=0, weights=V.a[m])
    for one in np.unique(at[on]):
        body = at == one; m = on & body; way = unit(middle(m) - middle(body)); x = V.p @ way; i = np.where(m | body & (x > np.quantile(x[m], TIP)))[0]
        pair = cKDTree(V.p[i]).query_pairs(2.5 * V.step, output_type='ndarray'); hang = joined(pair[:, 0], pair[:, 1], len(i)); over = np.zeros(len(on), bool); over[i[np.isin(hang, hang[m[i]])]] = True; over &= ~on & ~other
        if (middle(m) - middle(body)) @ way > SIDE * np.ptp(x[body]) and x[body].max() < x[m].max() + OUT and V.a[over].sum() < OVER * V.a[body].sum():
            out |= over
    return out


def ends(V, part):
    """A muscle's origin and insertion: {kind: its points}."""
    got = {k: reached(V, part, k)[0] for k in KINDS}; none = np.zeros(len(V.p), bool)
    for k in KINDS:
        rule = RULES.get(f'{B.content_id(part).split(".", 1)[-1]}.{k}')
        got[k] = rule(V, got[k]) if rule else got[k]
    if B.content_id(part) in B.REACH:       # (each body lies along what it arises from: the share of its length its origin can take)
        way, share = B.REACH[B.content_id(part)]; x = V.p @ np.array(way, float); at = bodies(V); low, top = (np.full(at.max() + 1, s * np.inf) for s in (1, -1)); np.minimum.at(low, at, x); np.maximum.at(top, at, x)
        first = x < (low + share * (top - low))[at]; got = {k: m if m is None else m & (first if k == 'origin' else ~first) for k, m in got.items()}
    one, two = (got[k] if got[k] is not None else none for k in KINDS); one = one & ~two; out = {}
    for k, m, x in (('origin', one, two), ('insertion', two, one)):
        if m.any():
            m = V.tidy(m if f'{B.content_id(part).split(".", 1)[-1]}.{k}' in FREE else to_the_tip(V, m, x), piece=3e-6, hole=2e-5); out[k] = V.even(m, 0.0012) if m.any() and not m.all() else m
    return {k: m for k, m in out.items() if m.any()}


def ground(at, part):
    """Points on the bone (the cartilage) a ligament's attachment is named for, of both sides for a ligament in the middle."""
    c = at.split('@')[0].split('.attachment_')[1]; sides = part[-2:] if part[-2:] in ('_r', '_l') else '_r _l'; q = [place(b, None) for b in (c, *(c + s for s in sides.split()))]
    return cKDTree(np.vstack([x for x in q if x is not None]))


def parted(V, part, marks):
    """A ligament's attachments: {attachment: its points}. Where two cover the same ground, each keeps the places that are nearer
    to its own bone than to the others, counted from where the ligament comes nearest to each. However near a bone runs to the
    rest of it, a capsule is fastened along its rims and a band by its ends. Some follow the books (LIGAMENTS)."""
    size = lambda m: V.a[m].sum(); names = [k for k, m in marks.items() if 't' in (m.get('full') or {})]; off = {k: ground(k, part).query(V.p)[0] for k in names}
    on = {k: next((d < d.min() + b for b in BANDS[:-1] if size(d < d.min() + b) > LEAST), d < d.min() + BANDS[-1]) for k, d in off.items()}; short = [k.split('@')[0].split('.attachment_')[1] for k in names]; was = [size(m) for m in on.values()]
    gap = np.array([(d := ground(k, part).query(V.p + FACING * V.n)[0]) - d.min() for k in names]); cut = list(on.values()); smooth = lambda m: V.even(m, 0.0006) if m.any() and not m.all() else m
    if any(size(cut[a] & cut[b]) > SHARED * min(was[a], was[b]) for a in range(len(names)) for b in range(a)):
        far = np.where(np.array(cut), gap, np.inf)
        for _ in range(40):
            own = np.where(np.isinf(far.min(0)), -1, far.argmin(0)); cut = [smooth(V.tidy(own == i, piece=2e-6, hole=3e-6)) for i in range(len(names))]; poor = [i for i, m in enumerate(cut) if size(m) < KEPT * was[i]]
            if not poor:
                break
            far[poor] -= 0.0002
    at = bodies(V); full = lambda own: [m if m is c else smooth(filled(V, at, m)) for m, c in zip(own, cut)]
    own = full(rims(V, part, names)) if '_capsule' in part else full(end_faces(V, cut)) if re.search('vertebral_disc|lig.sacrococcygeal', part) else cut if NO_BAND.search(part) else by_the_ends(V, at, cut, list(off.values()), short, part, smooth)
    plain = dict(zip(short, own)); entity = B.content_id(part)[4:]; cut = [smooth(filled(V, at, LIGAMENTS[r](V, plain))) if (r := f'{entity}.{k}') in LIGAMENTS else m for k, m in plain.items()]
    old = [V.painted(marks[k]['full']) for k in names]; mixed = any(size(old[a] & old[b]) > SHARED * min(size(old[a]), size(old[b])) for a in range(len(names)) for b in range(a))
    return {k: m for k, m, a in zip(names, cut, was) if m.any() and (mixed or size(m ^ on[k]) > 0.05 * a)}


def free_edge(part):
    """The points along the free edge of a capsule's wall, on both sides of its narrow face: tools/ligaments/refit/shapes says
    which points of a ligament are on its outer face. Known by how sharp it is, a fold in the wall would pass for an edge."""
    if not SHAPES:
        for f in glob.glob(os.path.join(HERE, '../ligaments/refit/shapes/[!f]*.npz')):
            s = np.load(f); SHAPES.update({k[5:-3]: s for k in s.files if k.startswith('full/') and k.endswith('__o')})
    v, f, o = (SHAPES[part]['full/%s__%s' % (part, k)] for k in 'vfo'); m = trimesh.Trimesh(np.round(v, 7), f, process=True)
    outer = o.astype(bool)[f].sum(1); narrow = ((outer > 0) & (outer < 3))[m.face_adjacency]
    return np.vstack([along(x, 0.0004) for x in m.vertices[m.face_adjacency_edges[narrow[:, 0] != narrow[:, 1]]]])


def rims(V, part, names):
    """The parts of a capsule's attachments that lie along its rims, the free edges of its thin sheet. A bone with a rim of its own
    gets no scraps of another, and no rim takes more than its share of the way to the next."""
    q = free_edge(part); pair = cKDTree(q).query_pairs(0.0008, output_type='ndarray'); loop = joined(pair[:, 0], pair[:, 1], len(q)); long = np.bincount(loop)
    of = bodies(V)[cKDTree(V.p).query(q)[1]][np.unique(loop, return_index=True)[1]]; loops = np.where((long > 0.15 * long.max()) | (long > 0.3 * np.array([long[of == b].max() for b in of])))[0]
    bone = np.argmin([(t := ground(k, part)).query(q)[0] - t.query(V.p)[0].min() for k in names], axis=0); new = [np.zeros(len(V.p), bool) for _ in names]; off, at = zip(*(cKDTree(q[loop == i]).query(V.p) for i in loops))
    share = np.array([np.bincount(bone[loop == i], minlength=len(names)) / (loop == i).sum() for i in loops]); has = (share > 0.75).any(0)
    for n, i in enumerate(loops):
        k = bone[loop == i]; k = np.where(has[k] & (share[n][k] < 0.25), share[n].argmax(), k); others = np.min([o for j, o in enumerate(off) if j != n] or [np.full(len(V.p), np.inf)], axis=0)
        zone = (off[n] < min(RIM[0], max(RIM[2], RIM[1] * np.ptp(q[loop == i], axis=0).max()))) & (off[n] < 0.4 * (off[n] + others))
        for j in range(len(names)):
            new[j] |= zone & (k[at[n]] == j)
    return new


def end_faces(V, cut):
    """The two ends of a disc that has grown together with the bones above and below it: its whole faces, hollow or not."""
    way = [V.n @ unit((V.n[m] * V.a[m, None]).sum(0)) for m in cut]; return [(m & (w > 0)) | (w > 0.5) for m, w in zip(cut, way)]


def filled(V, at, mask, hole=6e-6):
    """An end without holes smaller than this (m2). What it leaves of a small band is no hole: a tenth of the band at most, and
    nothing that goes on round the band's edge."""
    out = mask.copy()
    for b in np.unique(at[mask]):
        here = at == b; out |= here & V.tidy(mask & here, hole=min(hole, V.a[here].sum() / 10), inside=True)
    return out


def end_toward(V, here, near, other, least=0.0012):
    """The end of a band that points to one bone, away from another, as deep as END has it and so much (m) at least. near,
    other: how far each point is from the two."""
    i = np.where(here)[0]; a = V.a[i, None] / V.a[i].sum(); q = V.p[i] - (V.p[i] * a).sum(0); x = other[i] - near[i]; c = (q * a).T @ q; y = q @ unit(np.linalg.solve(c + 0.05 * np.trace(c) * np.eye(3), (q * a).T @ (x - (x * a[:, 0]).sum())))
    long = np.ptp(y); from_ = y.max() - min(max(least, min(END[0], END[1] * long), END[2] * long), 0.4 * long); out = np.zeros(len(here), bool)
    if V.a[i].sum() < TINY:         # (a corner is no end: of a small band each end has a fifth at least)
        o = np.argsort(-y); from_ = min(from_, y[o[np.searchsorted(np.cumsum(a[o, 0]), 0.2)]])
    out[i[y >= from_]] = True; return out


def rests(here, near, other):
    """How far a band's two ends are from two bones (m), both together, the end on each side being what is nearer to it."""
    x = (other - near)[here]; return near[here][x >= np.quantile(x, 0.85)].mean() + other[here][x <= np.quantile(x, 0.15)].mean()


def its_bones(V, here, cut, off, names, part):
    """The two attachments one of several bands runs between, those its ends rest on, and any others that have a part of it. A
    small band, all of which its bones run along, has the two only (RIBS: a rib and one or two vertebrae)."""
    size = np.array([V.a[m & here].sum() for m in cut]); near = np.array([d[here].min() for d in off]); order = np.argsort(near, kind='stable'); there = [i for i in np.argsort(-size, kind='stable') if size[i] > max(1e-6, SCRAP * size.max())]
    if (of := next((r for r in RIBS if r in part), None)):
        spine = [i for i in order if names[i].startswith('vertebra_') and (i in there or near[i] < RIBS[of])][:2]; return [i for i in order if names[i].startswith('rib_') and near[i] < BY][:1] + spine, []
    by = [i for i in order if near[i] < BY]
    if len(by) > 1:
        two = list(min(itertools.combinations(by, 2), key=lambda p: rests(here, off[p[0]], off[p[1]]))); return two, [] if V.a[here].sum() < TINY or part.startswith(PASSING) else [i for i in there if i not in two]
    return there[:2], there[2:]


def two_ends(V, here, off, there):
    """{attachment: its end} of a band between two bones; of one from a rib to two vertebrae, as if it were two, each part of
    it with the vertebra it lies nearer to; and of one that has a single bone: there it comes nearest to it."""
    if len(there) == 1:
        return {there[0]: end_toward(V, here, off[there[0]], np.zeros(len(here)))}
    one, *rest = there; own = np.argmin([off[i] for i in rest], axis=0); share = np.bincount(own[here], V.a[here], len(rest))
    if share.min() < 0.15 * share.sum():
        own = np.argmin([off[i] - np.median(off[i][here]) for i in rest], axis=0)
    parts = [here & (own == n) for n in range(len(rest))]; return {one: np.any([end_toward(V, m, off[one], off[i]) for i, m in zip(rest, parts)], axis=0), **{i: end_toward(V, m, off[i], off[one]) for i, m in zip(rest, parts)}}


def by_the_ends(V, at, cut, off, names, part, smooth):
    """The parts of a band's attachments that lie at its two ends, tips and all; the same for each of several bands. Of a strip
    along two bones that lie side by side each has the third next to it."""
    new = [m.copy() for m in cut]; count = len(np.unique(at)); size = lambda m: V.a[m].sum(); has = {}
    for b in np.unique(at):
        here = at == b; has[b] = two, more = its_bones(V, here, cut, off, names, part) if count > 1 else ([i for i, m in enumerate(cut) if size(m & here) > 1e-6], [])
        for k in set(range(len(cut))) - {*two, *more}:         # (a bone that one of several bands only runs by)
            new[k] &= ~here
        if len(two) == 2 and not more:
            i, j = two; one, other = cut[i] & here, cut[j] & here
            if one.any() and other.any():
                a, c = (np.average(V.p[m], axis=0, weights=V.a[m]) for m in (one, other))
                if np.linalg.norm(c - a) < 0.3 * np.ptp(V.p[here], axis=0).max():
                    x, y = ((off[k] - off[k][here].min()) / np.ptp(off[k][here]) for k in two); share = x / np.maximum(x + y, 1e-9); new[i] = new[i] & ~here | here & (share < 1 / 3); new[j] = new[j] & ~here | here & (share > 2 / 3)
                else:
                    for k, way in ((i, a - c), (j, c - a)):
                        x = V.p @ unit(way); top, long = x[here].max(), np.ptp(x[here]); end = here & (x > top - max(min(END[0], 0.4 * long), END[1] * long)); mine = end & cut[k]; tip = end & (x > (x[mine].min() if mine.any() else np.inf))
                        new[k] = new[k] & ~here | (tip if size(mine) > 0.6 * size(tip) else mine) | here & (x > top - max(min(END[0], 0.35 * long), END[2] * long))
    new = [smooth(filled(V, at, m)) for m in new]
    for b, (two, more) in has.items():
        here = at == b; whole = size(here); ends = sorted(size(new[i] & here) for i in two); meet = size(new[two[0]] & new[two[1]] & here) if len(two) == 2 else 0
        if len(two) == 3 or whole < TINY and len(two) > 1 or count > 1 and len(cut) > 1 and two and (ends[-1] > WIDE * whole or len(two) == 2 and not more and (ends[0] < SMALL * whole or meet > MEET * ends[0])):
            found = two_ends(V, here, off, two); new = [found[i] | new[i] & ~here if i in found else new[i] & ~np.any(list(found.values()), axis=0) for i in range(len(new))]
        if meet:
            i, j = two; new[i] &= ~(new[j] & here & (off[j] < off[i])); new[j] &= ~(new[i] & here)
    for k, m in enumerate(cut):         # (what a card names has a place, if only in passing)
        if m.any() and not new[k].any():
            new[k] = m & (at == max(np.unique(at[m]), key=lambda b: size(m & (at == b))))
    return new


def one_end(V, on, *bones):
    """One end of a band that goes to several bones side by side at one of its ends: what by_the_ends() gives, those bones taken as one."""
    this, that = (np.logical_or.reduce([m for k, m in on.items() if (k in bones) == x]) for x in (True, False))
    return by_the_ends(V, np.zeros(len(V.p), int), [this, that], np.zeros((2, len(V.p))), (), '', lambda m: m)[0]


def belt(V, axis):
    """Where a point of a belt round a joint lies between its two rims (0 to 1 along the axis), at its own place round the joint."""
    c = V.p.mean(0); x, y = np.linalg.svd(np.eye(3) - np.outer(axis, axis))[0].T[:2]; q = V.p - c; h = q @ axis; at = np.round(np.arctan2(q @ y, q @ x) / np.pi * 24).astype(int) % 48
    lo, hi = np.full(48, np.inf), np.full(48, -np.inf); np.minimum.at(lo, at, h); np.maximum.at(hi, at, h); return (h - lo[at]) / np.maximum(hi[at] - lo[at], 1e-6)


def along_the_spine(V, marks):
    """The two long ligaments of the vertebral bodies: what lies nearer to a vertebra than to the next one and to the discs."""
    G, K = B.meshes('vertebral_column_ligaments', 'full'), B.meshes('vertebral_column', 'full'); names = [n for n in K if n != 'coccyx']
    q = [Solid.of('vertebral_column', n, 0.0012).p for n in names] + [Solid.of('vertebral_column_ligaments', n, 0.0012).p for n in G if 'disc' in n]
    own = np.repeat(np.arange(len(q)), [len(x) for x in q])[cKDTree(np.vstack(q)).query(V.p)[1]]; out = {}
    for k in marks:
        m = V.tidy(own == names.index(k.split('.attachment_')[1]), piece=2e-5, hole=1e-5); out[k] = V.even(m, 0.0015)
    return out


def asked(rid, at):
    of, _, end = at.split('@')[0].rpartition('.')
    return rid in MUSCLES and at.startswith('muscle.') and end in KINDS and of not in OTHERS and (of, end) not in B.CLOSE and (of, end) not in B.FREE_END or rid.endswith('_ligaments') and '.attachment_' in at


def shapes(part, ids, marks, rid):
    if rid in MUSCLES:
        V = Solid.of(rid, part, STEP['muscle']); found = ends(V, part); return V, {k: (found[e], 0.0012) for k in ids if (e := k.split('@')[0].rsplit('.', 1)[1]) in found and not found[e].all()}
    V = Solid.of(rid, part, STEP['lig']); entity = B.content_id(part); own = {k: m for k, m in marks.items() if k.startswith(entity + '.attachment_') and k.partition('@')[2] in ('', part)}
    if part[-2:] in ('_r', '_l') and any('@' in k for k in own):        # (a pair: the plain names are the right one's)
        own = {k: m for k, m in own.items() if ('@' in k) == any('@' in i for i in ids)}
    found = along_the_spine(V, own) if entity in BANDS_OF_THE_SPINE else parted(V, part, own); return V, {k: (found[k], 0.0006) for k in ids if k in found}
