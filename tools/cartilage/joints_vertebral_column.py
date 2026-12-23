"""The joint-surface (articular) cartilage of the vertebral column: member region vertebral_column_joint_cartilages,
shown with the ligament layer, listed in the joints' own groups of the ligament tree.

Which parts: the VTT book has two kinds of joint between the vertebrae (3.2.2, book page 56), the ones between the
articular processes ("khớp động") and the ones between the bodies ("khớp bán động"). The cartilage of the second kind
is the intervertebral disc, which the app has: it fills the whole room between two bodies, so there is no sheet on the
bodies' end faces. The first kind gets one part a side, for all of its joints from C2 and C3 down to the sacrum. The
joints of the first two vertebrae, which the book does not list, follow Terminologia Anatomica (A03.1.08, A03.2.04,
A03.2.05): the atlanto-occipital, the median and the lateral atlanto-axial joint. The facets that the thoracic
vertebrae have for the ribs lie on the vertebrae, so their cartilage is here, in the ribs' own two joint groups; the
ribs' side of those joints is the thorax member's, and the skull's side of the atlanto-occipital joint the skull's.

Where the source marks no joint surface: the seventh cervical vertebra has none at all, the tenth thoracic vertebra
lacks the facet for its rib's tubercle, the third has its body's facets for the ribs on the left only. The first are
taken from the marked surfaces of the two bones that face it (opposite), the second from the app's own landmark of it
(painted), the third from the bone's other side (mirrored).
Round the dens the source marks a band all the way; joint surface is only what lies against the arch of the atlas in
front and against the transverse ligament behind (against), and the same on the arch."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surface_rules import across, against, alike, comp, drop, face, mirrored, opposite, painted  # noqa: E402

MEMBER = 'vertebral_column_joint_cartilages'
REGION = 'vertebral_column'
BONES = ['models/vertebral_column/vertebral_column_{level}.glb', ('models/skull_{level}.glb', ['occipital_bone']),
         ('models/thorax/thorax_{level}.glb', [f'rib_{i}_{s}' for i in range(1, 13) for s in 'rl'])]
BONE_MANIFESTS = ['models/vertebral_column/manifest.json', 'models/manifest.json', 'models/thorax/manifest.json']
SOFT = ['models/vertebral_column_ligaments/ligaments_{level}.glb', 'models/thorax_ligaments/ligaments_{level}.glb']
CONFORM = []
PAINTED = 'models/vertebral_column/landmark_regions.json'
SOURCE = 'Z-Anatomy Startup.blend: the faces of each bone that carry its "Cartilage" material (CC BY-SA 4.0), and where it marks none the surface that faces the neighbouring bone\'s; the shell on them is made by tools/cartilage/articular.py'

C = [f'vertebra_c{i}' for i in range(3, 8)]
T = [f'vertebra_t{i}' for i in range(1, 13)]
L = [f'vertebra_l{i}' for i in range(1, 6)]
COLUMN = ['atlas', 'axis'] + C + T + L + ['sacrum']
RIBS = {s: tuple(f'rib_{i}_{s}' for i in range(1, 13)) for s in 'rl'}

REACH = {'default': 0.012}

THICKNESS_SOURCES = {
    'atlas and axis': '0.9 mm a side in men (Yoganandan et al. 2003, Spine 28:2317, C1 and C2). The atlanto-occipital joint, for which no measurement was found, is given the same',
    'articular processes, neck': '0.5 mm a side in men, C3 to C7 (Yoganandan et al. 2003)',
    'articular processes, back': 'no measurement found: 0.6 mm, between those of the neck and the loins; the model leaves 0.4 to 0.6 mm a side',
    'articular processes, loins': 'half of the joint space, which the two layers fill: 1.58 mm at L1/L2, 1.84, 1.88, 1.95 and 1.63 mm at L5/S1 in people without back pain (Simon et al. 2012, PMC3685171)',
    'facets for the ribs': 'no measurement found: the room the bones of the model leave, at most 1 mm',
}
_T = {**{b: 0.5 for b in ['axis'] + C}, **{b: 0.6 for b in T[:-1]}, 'vertebra_t12': 0.8, 'vertebra_l1': 0.8, 'vertebra_l2': 0.9, 'vertebra_l3': 0.95, 'vertebra_l4': 1.0, 'vertebra_l5': 0.8}

MARKED = {'vertebra_c7': [opposite('vertebra_c6', 0.006), opposite('vertebra_t1', 0.006)]}
_DENS = ((0, 1.5465, -0.0085), 0.0115)         # the joint of the dens: round this point
ADDED = {
    'atlas': [against('axis', 0.0015, _DENS)],
    'axis': [against('atlas', 0.0015, _DENS), against('lig.transverse_atlas', 0.0015, _DENS)],
    'vertebra_t3': [mirrored()],
    'vertebra_t10': [painted('vertebra_t10.transverse_costal_facet')],
}
# The upper facets of the sacrum and of the fifth lumbar vertebra: the source marks them 23 by 16 mm (323 mm2) and 20 by
# 14 mm (220 mm2), the facets they lie against 18 by 12 mm (181 mm2) and 15 by 12 mm (149 mm2). The two of a joint are
# alike, and a lumbar facet is 15 mm high and 13 to 14 mm wide at L5 (Satoskar et al. 2014, J Craniovertebr Junction
# Spine 5:157), 15.7 to 17.5 mm high at any level (Spine 2009;34(11), PubMed 19444051).
EDITS = {
    'axis': [drop((0, 1.5450, -0.0045))],
    'sacrum': [alike('vertebra_l5', (x, 0.9722, -0.0436), 0.0015) for x in (-0.0222, 0.0222)],
    'vertebra_l5': [alike('vertebra_l4', (x, 1.0004, -0.0380), 0.0012) for x in (-0.0220, 0.0220)],
}
# Upper facets that the source marks only half as large as the lower ones that lie on them (38 to 91 mm2 under 71 to
# 129 mm2): what lies against the neighbour's facet belongs to them too. In the back both are 11 to 13 mm high and 10 to
# 11 mm wide (Kunkel et al. 2011, J Anat 218:191, from the bones of Panjabi et al. 1993), in the neck 7 to 12 mm high and
# 8 to 12 mm wide (Shah 2014, J Craniovertebr Junction Spine 5:9).
MORE = {low: [across(up, 0.004)] for up, low in (('vertebra_c5', 'vertebra_c6'), ('vertebra_t2', 'vertebra_t3'), ('vertebra_t4', 'vertebra_t5'),
                                                 ('vertebra_t5', 'vertebra_t6'), ('vertebra_t6', 'vertebra_t7'), ('vertebra_t11', 'vertebra_t12'))}

BODY = (0, 0.005)               # how far out from the midline (m) the middle lies of an end face of a body,
SIDE = (0.005, 1)               # of a facet of an articular process,
RIB_HEAD, RIB_TUBERCLE = (0.005, 0.026), (0.026, 1)       # and of the facets for a rib's head and its tubercle
APART = ('vertebra_t3', 'vertebra_t7')       # (here the upper facet is a piece of its own on some levels, not one with the end face)

PARTS = [
    # (names: "sụn khớp" + the surface in the words of the app's own landmark, or the joint's own name; pattern names: draft)
    {'id': 'cart.dens', 'group': 'lgg_atlanto_axial_median', 't': 0.9, 'pieces': [comp('axis', ('atlas', None), half=None, out=BODY)],
     'vi': 'sụn khớp răng đốt trục', 'en': 'articular cartilage of the dens'},
    {'id': 'cart.facet_for_dens', 'group': 'lgg_atlanto_axial_median', 't': 0.9, 'pieces': [comp('atlas', 'axis', out=BODY)],
     'vi': 'sụn khớp hố răng đốt đội', 'en': 'articular cartilage of the facet for the dens'},
]
for _s in 'rl':
    PARTS += [
        {'id': f'cart.superior_articular_surface_of_atlas_{_s}', 'group': 'lgg_atlanto_occipital', 't': 0.9,
         'pieces': [comp('atlas', ('occipital_bone', None), half=_s, out=SIDE)],
         'vi': 'sụn khớp của hố khớp trên đốt đội', 'en': 'articular cartilage of the superior articular surface of the atlas'},
        {'id': f'cart.lateral_atlanto_axial_{_s}', 'group': 'lgg_atlanto_axial_lateral', 't': 0.9,
         'pieces': [comp('atlas', 'axis', half=_s, out=SIDE), comp('axis', 'atlas', half=_s, out=SIDE)],
         'vi': 'sụn khớp của khớp đội – trục bên', 'en': 'articular cartilage of the lateral atlanto-axial joint'},
        {'id': f'cart.zygapophysial_{_s}', 'group': 'lg_vertebral_arches', 't': 0.6,
         'pieces': [comp(a, b, half=_s, out=SIDE, t=_T[up]) for up, low in zip(COLUMN[1:], COLUMN[2:]) for a, b in ((up, low), (low, up))],
         'vi': 'sụn khớp của các khớp giữa các mỏm khớp', 'en': 'articular cartilage of the zygapophysial joints'},
        {'id': f'cart.costal_facets_{_s}', 'group': 'lgg_costovertebral', 't': 1.0,
         'pieces': [comp(b, RIBS[_s], half=_s, out=RIB_HEAD, maybe=b in APART) for b in ('vertebra_t1', 'vertebra_t12') + APART] + [face(b, RIBS[_s], half=_s, out=BODY) for b in T[:-1]],
         'vi': 'sụn khớp hố sườn thân đốt sống ngực', 'en': 'articular cartilage of the costal facets of the thoracic vertebral bodies'},
        {'id': f'cart.transverse_costal_facets_{_s}', 'group': 'lgg_costotransverse', 't': 1.0,
         # (on the rough level the facet may look past the rib, and the ninth vertebra's process has lost it)
         'pieces': [comp(b, RIBS[_s] + (None, *T), half=_s, out=RIB_TUBERCLE, maybe=('low',) if b == 'vertebra_t9' else False) for b in T[:10]],
         'vi': 'sụn khớp hố sườn ngang', 'en': 'articular cartilage of the transverse costal facets'},
    ]

# joint surfaces of these bones that make no part (each with the reason)
SKIP = [
    ('the end faces of the vertebral bodies: the discs fill the whole room between them', [face(b, (), invert=True, out=BODY) for b in ['axis'] + C + T + L + ['sacrum']]),
    ('the auricular surfaces of the sacrum are the pelvis member\'s', [comp('sacrum', None)]),
    ('the eleventh thoracic vertebra has no facet on its transverse process (book page 54: the eleventh rib has no tubercle)', [face('vertebra_t11', (), invert=True)]),
    ('the skull\'s side of the atlanto-occipital joint is the skull member\'s', [face('occipital_bone', (), invert=True)]),
    ('the ribs\' side of their joints is the thorax member\'s', [face(b, (), invert=True) for s in 'rl' for b in RIBS[s]]),
]
