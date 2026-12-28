"""The joint-surface (articular) cartilage of the leg: member region lower_limb_joint_cartilages, shown with the
ligament layer (the person's choice of 2026-12-21: "beside menisci and discs"), listed in the joints' own groups of
the ligament tree.

Which parts: the VTT book lists every joint's surfaces under "Mặt khớp" (book pages 108-111). One part is one sheet of
cartilage on one bone at the hip, knee, tibiofibular and ankle joints, named "sụn khớp" + the book's name of the
surface; the joints of the foot, which the book only names, get one part each (the cartilage of all their surfaces).
"sụn khớp ..." is a pattern name (the book says "sụn khớp" and names the surfaces, not the sheets), so vi_draft.

Thickness (mm, the mean of the surface) and where it comes from: THICKNESS_SOURCES. Where no measurement was found
(the tibiofibular joint and the joints of the foot) the layer takes the room the model's bones leave, at most 1 mm."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surface_rules import across, against, agree, beyond, comp, face, flat, rough, tip  # noqa: E402

MEMBER = 'lower_limb_joint_cartilages'
REGION = 'lower_limb'
BONES = ['models/lower_limb/lower_limb_{level}.glb']
BONE_MANIFESTS = ['models/lower_limb/manifest.json']
SOFT = ['models/lower_limb_ligaments/ligaments_{level}.glb']        # what can lie on or cover a joint surface
CONFORM = ['lig.medial_meniscus_r', 'lig.lateral_meniscus_r', 'lig.acetabular_labrum_r']   # the cartilage ends under these
SOURCE = 'Z-Anatomy Startup.blend: the faces of each bone that carry its "Cartilage" material (CC BY-SA 4.0); the shell on them is made by tools/cartilage/articular.py'

CUN = ('medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r')
MT = tuple(f'metatarsal_{i}_r' for i in range(1, 6))
PP = tuple(f'proximal_phalanx_{i}_r' for i in range(1, 6))
MP = tuple(f'middle_phalanx_{i}_r' for i in range(2, 6))
DP = tuple(f'distal_phalanx_{i}_r' for i in range(1, 6))
SES = ('sesamoids_foot_r',)
TARSAL_D = CUN + ('cuboid_r',)

# how far a triangle may look for the bone it faces (m): the small bones of the foot lie side by side
REACH = {'default': 0.025, 'navicular_r': 0.006, 'cuboid_r': 0.006, **{b: 0.006 for b in CUN},
         **{b: 0.004 for b in MT + PP + MP + DP + SES}}

THICKNESS_SOURCES = {
    'hip': 'mean 1.3 mm (Adam et al. 1998, J Anat 193:203); 1.35-2.0 mm (Shepherd & Seedhom 1999, Ann Rheum Dis 58:27)',
    'knee, femur': '2.15 mm (Shepherd & Seedhom 1999); 2.08 mm (Cohen et al. 1999, as quoted in Front Med 2024, 10.3389/fmed.2024.1337993)',
    'knee, tibia': '2.01 mm under the meniscus, 2.59 mm uncovered (Shepherd & Seedhom 1999); 2.32 mm (Cohen et al. 1999)',
    'ankle': 'mean 1.0 mm (Adam et al. 1998); 1.0-1.62 mm (Shepherd & Seedhom 1999)',
}

# Where the source marks more than the living joint covers (surface_rules.py):
#   patella  the source marks the whole back of the bone. Only its upper three quarters are joint surface, about 12 cm2
#            (Platzer, as quoted in Wikipedia, "Patella"); below them the back of the apex is rough and bare (Gray 1918).
#            The app's own landmark of the articular surface ends there too, at the same height (12.1 cm2). And it leaves
#            81 % of the area the source marks: VTT has the joint surface take four fifths of the back (book page 102).
#   talus    the facet for the outer malleolus is a triangle whose point lies on the lateral process, 25.7 +/- 2.6 mm high
#   fibula   (Ilgaz and Ulkir 2022, 87 bones, doi 10.30934/kusbed.1020790), 25.3 +/- 3.3 mm in men (Ha et al. 2016, 44
#            bodies, doi 10.14193/jkfas.2016.20.4.163), 26.2 and 23.0 mm (Garg et al. 2021, doi 10.3126/ajms.v12i10.37766).
#            The source stops it at 18 mm. The one it meets on the fibula is a triangle too, its base above, its point down
#            and forwards (Sarrafian, Anatomy of the Foot and Ankle, "Osteology"), 19.6 +/- 2.2 mm high (Biswas et al. 2026,
#            300 bones, doi 10.3329/cbmj.v15i1.87614), 20.6 mm (Labbai and Tapiyawala 2019), 17.5 mm (Mukhia et al. 2022).
#            The source stops it at 11 mm. Here they are 25 and 19 mm, and the pits of the two bones keep their places: the
#            fibula's point passes in front of the malleolar fossa.
#   intermediate and lateral cuneiform   the source marks the whole side where each looks at its outer neighbour. The books
#            give the intermediate one a facet for the lateral one at the back of that side only, and the lateral one an oval
#            facet for the cuboid in the upper back part and a small one for the fourth metatarsal at the upper front corner,
#            with rough ground between (Gray 1918; Kenhub, "Cuneiform bones"; Bone and Spine, "Tarsal bones"). On the
#            facing bones the source marks those facets as the books have them, so they give the shape here.
#   fifth metatarsal   one facet for the fourth: the part of the marked side that lies against the fourth's (below)
EDITS = {
    'patella_r': [beyond(point=(-0.0885, 0.4350, 0.0007), normal=(0.0, -1.0, 0.0))],
    'talus_r': [tip(a=(-0.0923, 0.0710, -0.0345), b=(-0.0805, 0.0690, -0.0570), apex=(-0.0957, 0.0583, -0.0470))],
    'fibula_r': [tip(a=(-0.0935, 0.0800, -0.0378), b=(-0.0902, 0.0750, -0.0545), apex=(-0.0948, 0.0643, -0.0415))],
    'intermediate_cuneiform_r': [agree('lateral_cuneiform_r', 0.008)],
    'lateral_cuneiform_r': [agree('cuboid_r', 0.008), rough((-0.0985, 0.0480, 0.0095), (-0.0965, 0.0478, 0.0133), (-0.0915, 0.0410, 0.0138), (-0.0910, 0.0410, 0.0085)), beyond(point=(-0.0900, 0.0425, 0.0040), normal=(0.0, -0.973, -0.229))],
    'metatarsal_5_r': [agree('metatarsal_4_r', 0.008)],
}
# Facets that the source leaves out, each on one of two bones of which it marks the other, or on both (found with the check
# that both bones of a joint carry a facet; the bones of the model have them, as smooth faces with an edge round them):
#   medial cuneiform    a small one at the front of its outer side, along the upper border, for the second metatarsal (Gray;
#                       Kenhub, "Cuneiform bones")
#   second metatarsal   one at the upper part of the inner side of its base, for the medial cuneiform (Gray; Elsevier, "Second
#                       metatarsal bone", landmark "medial cuneiform articular facet")
#   intermediate cuneiform   an L along the upper and back borders of its inner side, for the medial one (Gray; Bone and Spine)
#   lateral cuneiform   a strip along the front border of its inner side, for the second metatarsal (Kenhub, "Cuneiform
#                       bones": two small facets there for the outer side of the second metatarsal's base; Elsevier, "Lateral
#                       cuneiform bone", landmark "second metatarsal articular facet")
#   third metatarsal    two on the inner side for the second, one on the outer side for the fourth, "at the dorsal angle of
#                       the base" (Gray; Wikipedia, "Third metatarsal bone")
#   fourth metatarsal   on the inner side one that a ridge divides, in front for the third metatarsal, behind for the lateral
#                       cuneiform; on the outer side one for the fifth (Gray; Wikipedia, "Fourth metatarsal bone")
MORE = {
    'medial_cuneiform_r': [against('metatarsal_2_r', 0.0015, ((-0.0823, 0.0598, 0.0245), 0.006))],
    'metatarsal_2_r': [against('medial_cuneiform_r', 0.0015, ((-0.0826, 0.0597, 0.0262), 0.006))],
    'lateral_cuneiform_r': [across('metatarsal_2_r', 0.003)],
    'intermediate_cuneiform_r': [across('medial_cuneiform_r', 0.003)],
    'metatarsal_3_r': [across('metatarsal_2_r', 0.003), flat((-0.1031, 0.0460, 0.0187), 16)],
    'metatarsal_4_r': [flat((-0.1091, 0.0378, 0.0087), 27), against('metatarsal_3_r', 0.0015, ((-0.1033, 0.0463, 0.0180), 0.006)), against('lateral_cuneiform_r', 0.0025, ((-0.1025, 0.0500, 0.0120), 0.005))],
}

PARTS = [
    # (names: "sụn khớp" + the surface, in the words the app's own landmark of that surface carries ("diện khớp trên";
    # VTT's joint chapter writes "diện khớp trên", which the landmark keeps as its "còn gọi"), so that a card's name
    # and its text say one thing; a joint's own name where the part is a joint's whole cartilage. Pattern names: draft.)
    # --- hip (VTT 5.2.1.8.1: ổ cối, chỏm xương đùi)
    {'id': 'cart.acetabulum_r', 'group': 'l_hip_joint', 't': 1.4, 'pieces': [comp('hip_bone_r', 'femur_r')],
     'vi': 'sụn khớp ổ cối', 'en': 'articular cartilage of the acetabulum'},
    {'id': 'cart.femoral_head_r', 'group': 'l_hip_joint', 't': 1.4, 'pieces': [comp('femur_r', 'hip_bone_r')],
     'vi': 'sụn khớp chỏm xương đùi', 'en': 'articular cartilage of the head of the femur'},
    # --- knee (VTT 5.2.1.9.1: lồi cầu trong và lồi cầu ngoài xương đùi, diện khớp trên xương chày, diện khớp xương bánh chè)
    {'id': 'cart.femoral_condyles_r', 'group': 'l_knee_joint', 't': 2.1, 'pieces': [comp('femur_r', ('tibia_r', 'patella_r'))],
     'vi': 'sụn khớp lồi cầu xương đùi', 'en': 'articular cartilage of the condyles of the femur'},
    {'id': 'cart.tibial_plateau_r', 'group': 'l_knee_joint', 't': 2.2, 'pieces': [comp('tibia_r', 'femur_r')],
     'vi': 'sụn khớp của diện khớp trên xương chày', 'en': 'articular cartilage of the superior articular surfaces of the tibia'},
    {'id': 'cart.patella_r', 'group': 'l_knee_joint', 't': 3.0, 'pieces': [comp('patella_r', 'femur_r')],
     'vi': 'sụn khớp xương bánh chè', 'en': 'articular cartilage of the patella'},
    # --- superior tibiofibular joint (VTT 5.2.1.10.1 khớp động chày mác: diện khớp mác của xương chày, diện khớp chỏm xương mác)
    {'id': 'cart.fibular_facet_of_tibia_r', 'group': 'l_superior_tibiofibular', 't': 1.0, 'pieces': [comp('tibia_r', 'fibula_r')],
     'vi': 'sụn khớp của diện khớp mác xương chày', 'en': 'articular cartilage of the fibular articular facet of the tibia'},
    {'id': 'cart.head_of_fibula_r', 'group': 'l_superior_tibiofibular', 't': 1.0, 'pieces': [comp('fibula_r', 'tibia_r', pick='highest')],
     'vi': 'sụn khớp chỏm mác', 'en': 'articular cartilage of the head of the fibula'},
    # --- ankle (VTT 5.2.1.11.1.1: diện khớp dưới và diện khớp mắt cá xương chày, diện khớp mắt cá xương mác, ròng rọc xương sên)
    {'id': 'cart.distal_tibia_r', 'group': 'l_ankle_joint', 't': 1.1, 'pieces': [face('tibia_r', 'fibula_r', within='talus_r', invert=True)],   # (all of the sheet but what looks at the fibula: see SKIP)
     'vi': 'sụn khớp đầu dưới xương chày', 'en': 'articular cartilage of the distal end of the tibia'},
    {'id': 'cart.lateral_malleolus_r', 'group': 'l_ankle_joint', 't': 1.1, 'pieces': [face('fibula_r', 'talus_r')],
     'vi': 'sụn khớp mắt cá ngoài', 'en': 'articular cartilage of the lateral malleolus'},
    {'id': 'cart.trochlea_of_talus_r', 'group': 'l_ankle_joint', 't': 1.1, 'pieces': [comp('talus_r', ('tibia_r', 'fibula_r'))],
     'vi': 'sụn khớp ròng rọc xương sên', 'en': 'articular cartilage of the trochlea of the talus'},
    # --- the joints of the foot (VTT 5.2.1.11.2 to 5.2.1.11.6: named only)
    {'id': 'cart.subtalar_r', 'group': 'l_foot_joints', 't': 1.0,
     'pieces': [comp('talus_r', 'calcaneus_r'), comp('calcaneus_r', 'talus_r', rank=0)],
     'vi': 'sụn khớp của khớp dưới sên', 'en': 'articular cartilage of the subtalar joint'},
    {'id': 'cart.talocalcaneonavicular_r', 'group': 'l_talocalcaneonavicular', 't': 1.0,
     'pieces': [comp('talus_r', 'navicular_r'), face('navicular_r', 'talus_r'), comp('calcaneus_r', 'talus_r', rank=(1, 2))],
     'vi': 'sụn khớp của khớp sên – gót – ghe', 'en': 'articular cartilage of the talocalcaneonavicular joint'},
    {'id': 'cart.calcaneocuboid_r', 'group': 'l_calcaneocuboid', 't': 1.0,
     'pieces': [comp('calcaneus_r', 'cuboid_r'), face('cuboid_r', 'calcaneus_r')],
     'vi': 'sụn khớp của khớp gót – hộp', 'en': 'articular cartilage of the calcaneocuboid joint'},
    {'id': 'cart.cuneonavicular_r', 'group': 'l_cuneonavicular', 't': 1.0,
     'pieces': [face('navicular_r', CUN + ('cuboid_r',))] + [face(b, 'navicular_r') for b in CUN],   # (a 3 mm2 corner of the navicular's surface looks at the cuboid)
     'vi': 'sụn khớp của khớp chêm – ghe', 'en': 'articular cartilage of the cuneonavicular joint'},
    {'id': 'cart.intercuneiform_r', 'group': 'l_intercuneiform', 't': 1.0,
     'pieces': [face(b, tuple(x for x in CUN if x != b)) for b in CUN],
     'vi': 'sụn khớp của khớp gian chêm', 'en': 'articular cartilage of the intercuneiform joints'},
    {'id': 'cart.cuneocuboid_r', 'group': 'l_cuneocuboid', 't': 1.0,
     'pieces': [face('lateral_cuneiform_r', 'cuboid_r'), face('cuboid_r', CUN)],
     'vi': 'sụn khớp của khớp chêm – hộp', 'en': 'articular cartilage of the cuneocuboid joint'},
    {'id': 'cart.tarsometatarsal_r', 'group': 'l_tarsometatarsal', 't': 1.0,
     # (the first metatarsal has no facet for the second on the source's bone: all of its base is this joint's,
     # also the few triangles of the light model's base that look past the cuneiform at the second metatarsal)
     'pieces': [face(b, MT) for b in TARSAL_D] + [face('metatarsal_1_r', TARSAL_D + MT[1:], within=TARSAL_D + MT)]
               + [face(b, TARSAL_D, within=TARSAL_D + MT) for b in MT[1:]],
     'vi': 'sụn khớp của các khớp cổ chân – đốt bàn chân', 'en': 'articular cartilage of the tarsometatarsal joints'},
    {'id': 'cart.intermetatarsal_r', 'group': 'l_intermetatarsal', 't': 1.0,
     'pieces': [face(b, tuple(x for x in MT if x != b), within=TARSAL_D + MT) for b in MT[1:]],
     'vi': 'sụn khớp của các khớp gian đốt bàn chân', 'en': 'articular cartilage of the intermetatarsal joints'},
    {'id': 'cart.metatarsophalangeal_r', 'group': 'l_metatarsophalangeal', 't': 1.0,
     'pieces': [comp(b, PP + SES) for b in MT] + [comp(b, MT) for b in PP] + [comp('sesamoids_foot_r', MT)],
     'vi': 'sụn khớp của các khớp đốt bàn chân – đốt ngón chân', 'en': 'articular cartilage of the metatarsophalangeal joints'},
    {'id': 'cart.interphalangeal_foot_r', 'group': 'l_interphalangeal_foot', 't': 1.0,
     'pieces': [comp(b, PP + MP + DP) for b in PP + MP + DP],
     'vi': 'sụn khớp của các khớp gian đốt ngón chân', 'en': 'articular cartilage of the interphalangeal joints of the foot'},
]

# joint surfaces of these bones that belong to another member (each with the reason)
SKIP = [
    ('the sacroiliac joint and the pubic symphysis are the pelvis member\'s', [comp('hip_bone_r', None)]),
    # Z-Anatomy also gives its cartilage material to the fibular notch of the tibia and to the fibula's surface in it.
    # That joint is a syndesmosis: the two bones are bound by ligaments, with no cartilage between them (VTT 5.2.1.10.2
    # "khớp sợi chày mác"; Wikipedia "Inferior tibiofibular joint": "a syndesmosis"; TeachMeAnatomy "Tibiofibular
    # joints": the distal joint is fibrous). Only what looks at the talus is the ankle joint's cartilage.
    ('the fibrous joint between tibia and fibula above the ankle has no cartilage', [face('tibia_r', 'fibula_r', within='talus_r'), face('fibula_r', 'tibia_r')]),
]
