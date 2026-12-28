"""The joint-surface (articular) cartilage of the arm: member region upper_limb_joint_cartilages, shown with the
ligament layer (the person's choice of 2026-12-21: "beside menisci and discs"), listed in the joints' own groups of
the ligament tree.

Which parts: the VTT book lists the surfaces of the shoulder, elbow, distal radioulnar and radiocarpal joints under
"Mặt khớp" (book pages 80-83). One part is one sheet of cartilage on one bone at those joints, named "sụn khớp" + the
surface in the words the app's own landmark of it carries. The acromioclavicular joint and the joints of the hand,
whose surfaces the book does not list, get one part each (the cartilage of all their surfaces), named for the joint
as the ligament tree names it. "sụn khớp ..." is a pattern name, so vi_draft.

The sternoclavicular joint is a joint of the upper limb (its capsule, disc and ligaments are in the arm's ligament
tree). Only the clavicle's surface of it is marked in the source, so its part is that one sheet; the manubrium and
the first costal cartilage (thorax model) are read only as what the clavicle faces.

Thickness (mm, the mean of the surface) and where it comes from: THICKNESS_SOURCES. Where no pair of measurements
was found (the acromioclavicular joint, the wrist and the hand) the layer takes the room the model's bones
leave, at most 1 mm."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'wrist')]
from surface_rules import across, against, between, comp, face, flat, rough, side, strip, under  # noqa: E402
from moved import moved  # noqa: E402

MEMBER = 'upper_limb_joint_cartilages'
REGION = 'upper_limb'
BONES = ['models/upper_limb/upper_limb_{level}.glb', ('models/thorax/thorax_{level}.glb', ['manubrium', 'cartilage.costal_1_r'])]
BONE_MANIFESTS = ['models/upper_limb/manifest.json', 'models/thorax/manifest.json']
SOFT = ['models/upper_limb_ligaments/ligaments_{level}.glb']        # what can lie on or cover a joint surface
CONFORM = ['lig.glenoid_labrum_r', 'lig.sternoclavicular_disc_r', 'lig.acromioclavicular_disc_r', 'lig.distal_radioulnar_disc_r']   # the cartilage ends under these
SOURCE = 'Z-Anatomy Startup.blend: the faces of each bone that carry its "Cartilage" material (CC BY-SA 4.0); the shell on them is made by tools/cartilage/articular.py'

PROX = ('scaphoid_r', 'lunate_r', 'triquetrum_r', 'pisiform_r')
DIST = ('trapezium_r', 'trapezoid_r', 'capitate_r', 'hamate_r')
CARPALS = PROX + DIST
MC = tuple(f'metacarpal_{i}_r' for i in range(1, 6))
PP = tuple(f'proximal_phalanx_hand_{i}_r' for i in range(1, 6))
MP = tuple(f'middle_phalanx_hand_{i}_r' for i in range(2, 6))
DP = tuple(f'distal_phalanx_hand_{i}_r' for i in range(1, 6))
FOREARM = ('radius_r', 'ulna_r')


def placed(bone, places):
    """The source's marks lie on its own bones, whose wrist and hand stand wrong on the forearm: they go with the bones
    (tools/wrist). The places below are those of the app's bones, which stand right."""
    return moved(places, bone)


# how far a triangle may look for the bone it faces (m): the small bones of the hand lie side by side. The triquetrum
# looks further: the articular disc is between it and the ulna.
REACH = {'default': 0.025, **{b: 0.006 for b in CARPALS}, 'triquetrum_r': 0.025, **{b: 0.004 for b in MC + PP + MP + DP}}

THICKNESS_SOURCES = {
    'shoulder, head of the humerus': '1.42 mm (PMC6055107); 1.74 mm (Zumstein et al.); 1.2 mm (Graichen et al.); 1.21 mm at the centre (Fox et al.), as collected in PMC6055107',
    'shoulder, glenoid': '2.08 mm (PMC6055107); 1.93 mm (Zumstein et al.); 1.7 mm (Graichen et al.)',
    'elbow': 'mean 1.00 mm, range 0.62-1.83, at the trochlear notch (Giannicola et al. 2016, Musculoskelet Surg 100 Suppl 1:89, MRI of 78 elbows); 0.4-1.8 mm on the distal humerus (Giannicola et al. 2017, J Shoulder Elbow Surg 26:e128). A cadaver study gives more at the rim of the radial head and the capitellum (2.5 and 2.2 mm: Adams et al. 2024, JSES Int 8:1157); the model takes the MRI mean',
    'sternoclavicular joint, clavicle': '0.5 mm (0.5 +/- 0.1 mm on both sides of the joint, by ultrasound; PMC8982694)',
}

# Where the cartilage of the elbow ends, as the living joint has it. The source's marks leave out one strip that is joint
# surface and cover two that are not (the numbers are the published means; the places are measured on the model):
#   humerus  the groove between the capitulum and the trochlea is joint surface: the rim of the radial head runs in it
#            all through bending (Fornalski et al. 2003; Morrey's chapter, musculoskeletalkey.com/anatomy-of-the-elbow-joint;
#            Gray 1918, "a shallow groove, in which is received the medial margin of the head of the radius").
#   ulna     a bare strip crosses the middle of the trochlear notch and parts the olecranon's cartilage from the coronoid
#            process's (in all 38 elbows of Ao et al. 2017, J Hand Surg Am 42:471.e1, complete in 60 % of the 273 bones of
#            Totlis et al. 2019, Surg Radiol Anat 41:1333; Fornalski et al. 2003). It is 4.0 mm wide on average (Ao) or
#            4.9 mm (Hackl et al. 2016, Orthopaede 45:887): 4.5 here, where the model's notch is narrowest, 19 mm below the
#            tip of the olecranon (Ao: 19.0 mm).
#   radius   the side of the head carries cartilage round 240 of its 360 degrees (Fornalski et al. 2003; Open Orthop J 2020,
#            14:95). The bare part, 113 degrees on average (Caputo et al. 1998, J Hand Surg Am 23:1082), lies between the
#            directions of the radial styloid and the dorsal tubercle, at the back and outer side when the palm faces
#            forward; the top of the head and its rounded rim are covered all round. 116 degrees here.
# And the socket of the shoulder: its rim, the glenoid labrum, is fixed round the margin of the cavity (Gray 1918, "a
# fibrocartilaginous rim attached around the margin of the glenoid cavity"), so the rim has a seat on the bone and no
# cartilage lies outside it. The source's marks run out under the whole width of the rim; here the cartilage ends under its
# middle.
# And the first row of the wrist, where the source runs the joint surfaces together over the rough sides of the bone. The
# edges of those sides show on the model's bones, and the outlines follow them:
#   scaphoid the "narrow, rough groove, which runs the entire length of the bone" at the back, the rough and narrow outer
#            side and the front with its tubercle carry none (Gray 1918; Elsevier, "Palmar surface of scaphoid bone": rough,
#            non-articular). The source takes the front of the lower end for the trapezium's facet and leaves a part of the
#            real one bare, which lies below and to the outside. Three real wrists, held against the bone (tools/wrist),
#            show which neighbour each side of it faces, and the outlines follow them. The groove is 4 to 9 mm wide in 43
#            bones (Ahrend et al. 2021, J Orthop Surg Res 16:216), 3 to 6 mm here until it runs out at its inner end,
#            and cartilage covers 70 to 80 % of the bone (the same paper), 66 % here, where the source marks 84.
#   lunate   its front and its back are rough, for ligaments, the front the larger one (Gray; Elsevier, "Palmar surface of
#            lunate bone", "Dorsal surface of lunate bone")
_ELBOW = {'point': (-0.2150, 1.1026, -0.0343), 'axis': (0.980, -0.145, 0.136)}         # through the middles of the trochlea and the capitulum
EDITS = {
    'humerus_r': [between(a=(-0.2401, 1.1044, -0.0268), b=(-0.2168, 1.0988, -0.0270), width=0.0085, degrees=150)],
    'ulna_r': [strip(**_ELBOW, toward=(-0.033, -0.792, -0.610), width=0.0045)],
    'radius_r': [side(point=(-0.2384, 1.0873, -0.0313), axis=(-0.014, 0.996, 0.083), toward=(-0.758, -0.015, -0.652), degrees=116,
                      edge=((-0.23890, 1.08998, -0.02905), (0.057, 0.967, -0.249)), corner=0.002)],
    'scapula_r': [under('lig.glenoid_labrum_r')],
    'scaphoid_r': [rough((-0.2826, 0.8551, 0.0197), (-0.2833, 0.8561, 0.0235), (-0.2837, 0.8575, 0.0302), (-0.2820, 0.8585, 0.0339),       # the groove, outer side
                         (-0.2831, 0.8571, 0.0325), (-0.2838, 0.8550, 0.0291), (-0.2835, 0.8528, 0.0251), (-0.2807, 0.8517, 0.0217)),
                   rough((-0.2826, 0.8551, 0.0197), (-0.2807, 0.8517, 0.0217), (-0.2774, 0.8505, 0.0217), (-0.2775, 0.8498, 0.0196), (-0.2778, 0.8518, 0.0152)),    # its middle, at the back
                   rough((-0.2771, 0.8503, 0.0159), (-0.2762, 0.8486, 0.0170), (-0.2739, 0.8487, 0.0168), (-0.2719, 0.8498, 0.0153),       # its inner end
                         (-0.2713, 0.8506, 0.0136), (-0.2723, 0.8506, 0.0131), (-0.2742, 0.8496, 0.0141)),
                   rough((-0.2828, 0.8575, 0.0331), (-0.2822, 0.8590, 0.0230), (-0.2791, 0.8600, 0.0252), (-0.2762, 0.8593, 0.0263), (-0.2742, 0.8586, 0.0258), (-0.2786, 0.8558, 0.0344)),    # the tubercle
                   rough((-0.2742, 0.8586, 0.0258), (-0.2735, 0.8551, 0.0282), (-0.2748, 0.8499, 0.0316), (-0.2768, 0.8515, 0.0332), (-0.2786, 0.8558, 0.0344), (-0.2772, 0.8596, 0.0317)),    # the front below it
                   rough((-0.2744, 0.8598, 0.0246), (-0.2744, 0.8562, 0.0294), (-0.2767, 0.8580, 0.0336), (-0.2810, 0.8582, 0.0348),       # the hollow above it
                         (-0.2835, 0.8576, 0.0311), (-0.2836, 0.8549, 0.0266), (-0.2830, 0.8578, 0.0243)),
                   rough((-0.2831, 0.8557, 0.0216), (-0.2811, 0.8594, 0.0249), (-0.2826, 0.8592, 0.0284), (-0.2824, 0.8589, 0.0323),       # its outer side
                         (-0.2826, 0.8578, 0.0333), (-0.2835, 0.8552, 0.0260), (-0.2826, 0.8547, 0.0230))],
    'lunate_r': [rough((-0.2692, 0.8595, 0.0234), (-0.2607, 0.8596, 0.0274), (-0.2572, 0.8585, 0.0260), (-0.2637, 0.8521, 0.0266), (-0.2690, 0.8514, 0.0267), (-0.2713, 0.8551, 0.0265)),
                 rough((-0.2542, 0.8598, 0.0206), (-0.2583, 0.8577, 0.0157), (-0.2621, 0.8561, 0.0137), (-0.2619, 0.8497, 0.0145), (-0.2613, 0.8497, 0.0147)),
                 rough((-0.2599, 0.8569, 0.0148), (-0.2670, 0.8553, 0.0134), (-0.2670, 0.8494, 0.0136), (-0.2597, 0.8498, 0.0152))],
}
# Facets that the source leaves out (surface_rules.py; the check that both bones of a joint carry a facet found them):
#   scaphoid    its lower surface for the trapezium and, inside of it, the trapezoid (Gray 1918; Elsevier, "Trapezoid
#               articular facet of scaphoid bone"), and the narrow one for the lunate on its inner side (Gray)
#   lunate      the flat crescent on its outer side for the scaphoid (Gray; Wikipedia, "Lunate bone")
#   triquetrum  the outer, rounded part of its upper surface, for the articular disc of the wrist (Gray 1918, "a lateral convex
#               articular portion which articulates with the triangular articular disk of the wrist"; Wikipedia, "Wrist",
#               "Radiocarpal joint": scaphoid, lunate and triquetrum below, the radius and the disc above)
#   trapezium   the small oval one for the second metacarpal, on its inner side below the trapezoid's (Gray; Wikipedia, "Trapezium")
#   second to fifth metacarpal   the bases carry facets for each other (VTT page 79: "Trừ xương đốt bàn tay I, mỗi xương
#               đều khớp với xương đốt bàn tay bên cạnh"): one long one between the second and the third, two oval ones
#               between the third and the fourth, one between the fourth and the fifth (Gray; Kenhub, "Metacarpal bones").
#               On the model they are where the bases lie against each other
MORE = {
    'scaphoid_r': [across('trapezoid_r', 0.005), against('trapezium_r', 0.005), flat((-0.2772, 0.8488, 0.0306), 35), against('lunate_r', 0.004)],
    'lunate_r': [flat((-0.2686, 0.8574, 0.0197), 28)],
    'triquetrum_r': [against('lig.distal_radioulnar_disc_r', 0.010)],
    'trapezium_r': [against('metacarpal_2_r', 0.002)],
    'metacarpal_2_r': [against('trapezium_r', 0.002), against('metacarpal_3_r', 0.0015)],
    'metacarpal_3_r': [against('metacarpal_2_r', 0.002), against('metacarpal_4_r', 0.0015)],
    'metacarpal_4_r': [against('metacarpal_3_r', 0.0015), against('metacarpal_5_r', 0.0015)],
    'metacarpal_5_r': [against('metacarpal_4_r', 0.0015)],
}

PARTS = [
    # (names: "sụn khớp" + the surface, in the words the app's own landmark of that surface carries, so that a card's
    # name and its text say one thing; a joint's own name where the part is a joint's whole cartilage. Pattern names: draft.)
    # --- the two joints of the clavicle (the book does not list their surfaces)
    {'id': 'cart.sternal_end_of_clavicle_r', 'group': 'lgg_sternoclavicular', 't': 0.5,
     'pieces': [comp('clavicle_r', ('manubrium', 'cartilage.costal_1_r', None))],
     'vi': 'sụn khớp đầu ức xương đòn', 'en': 'articular cartilage of the sternal end of the clavicle'},
    {'id': 'cart.acromioclavicular_r', 'group': 'lgg_acromioclavicular', 't': 1.0,
     'pieces': [comp('clavicle_r', 'scapula_r'), comp('scapula_r', 'clavicle_r')],
     'vi': 'sụn khớp của khớp cùng vai – đòn', 'en': 'articular cartilage of the acromioclavicular joint'},
    # --- shoulder (VTT 4.2.1.7.1: chỏm xương cánh tay "có sụn khớp che phủ", ổ chảo xương vai, sụn viền)
    {'id': 'cart.head_of_humerus_r', 'group': 'lgg_glenohumeral', 't': 1.4, 'pieces': [comp('humerus_r', 'scapula_r')],
     'vi': 'sụn khớp chỏm xương cánh tay', 'en': 'articular cartilage of the head of the humerus'},
    {'id': 'cart.glenoid_cavity_r', 'group': 'lgg_glenohumeral', 't': 1.9, 'pieces': [comp('scapula_r', 'humerus_r')],
     'vi': 'sụn khớp ổ chảo', 'en': 'articular cartilage of the glenoid cavity'},
    # --- elbow (VTT 4.2.1.8.1: đầu dưới xương cánh tay: chỏm con và ròng rọc; đầu trên xương trụ: khuyết ròng rọc và
    #     khuyết quay; mặt trên chỏm xương quay và diện khớp vòng của chỏm)
    {'id': 'cart.distal_humerus_r', 'group': 'lgg_elbow', 't': 1.0, 'pieces': [comp('humerus_r', FOREARM)],
     'vi': 'sụn khớp đầu dưới xương cánh tay', 'en': 'articular cartilage of the distal end of the humerus'},
    {'id': 'cart.proximal_ulna_r', 'group': 'lgg_elbow', 't': 1.0, 'pieces': [comp('ulna_r', 'humerus_r')],
     'vi': 'sụn khớp đầu trên xương trụ', 'en': 'articular cartilage of the proximal end of the ulna'},
    {'id': 'cart.head_of_radius_r', 'group': 'lgg_elbow', 't': 1.0, 'pieces': [comp('radius_r', 'humerus_r')],
     'vi': 'sụn khớp chỏm xương quay', 'en': 'articular cartilage of the head of the radius'},
    # --- distal radioulnar joint (VTT 4.2.1.9.1: chỏm xương trụ, hai diện khớp; khuyết trụ của đầu dưới xương quay)
    {'id': 'cart.head_of_ulna_r', 'group': 'lgg_distal_radioulnar', 't': 1.0, 'pieces': [comp('ulna_r', ('radius_r',) + CARPALS)],
     'vi': 'sụn khớp chỏm xương trụ', 'en': 'articular cartilage of the head of the ulna'},
    {'id': 'cart.ulnar_notch_of_radius_r', 'group': 'lgg_distal_radioulnar', 't': 1.0, 'pieces': [face('radius_r', 'ulna_r', within=CARPALS)],
     'vi': 'sụn khớp khuyết trụ xương quay', 'en': 'articular cartilage of the ulnar notch of the radius'},
    # --- radiocarpal joint (VTT 4.2.1.10.1: mặt dưới của đầu dưới xương quay, hai diện cho xương thuyền và xương nguyệt; đĩa khớp)
    {'id': 'cart.carpal_surface_of_radius_r', 'group': 'lgg_radiocarpal', 't': 1.0, 'pieces': [face('radius_r', 'ulna_r', within=CARPALS, invert=True)],
     'vi': 'sụn khớp của diện khớp cổ tay xương quay', 'en': 'articular cartilage of the carpal articular surface of the radius'},
    {'id': 'cart.proximal_carpal_row_r', 'group': 'lgg_radiocarpal', 't': 1.0,
     'pieces': [face(b, FOREARM) for b in ('scaphoid_r', 'lunate_r', 'triquetrum_r')],
     'vi': 'sụn khớp hàng trên xương cổ tay', 'en': 'articular cartilage of the proximal row of carpal bones'},
    # --- the joints of the hand (named only)
    {'id': 'cart.intercarpal_r', 'group': 'lg_intercarpal', 't': 1.0,
     'pieces': [face(b, tuple(x for x in CARPALS if x != b)) for b in CARPALS],
     'vi': 'sụn khớp của các khớp gian cổ tay', 'en': 'articular cartilage of the intercarpal joints'},
    {'id': 'cart.carpometacarpal_r', 'group': 'lgg_carpometacarpal', 't': 1.0,
     'pieces': [face(b, MC) for b in CARPALS] + [comp('metacarpal_1_r', CARPALS)] + [face(b, CARPALS + MC[:1], within=CARPALS + MC) for b in MC[1:]],     # (what looks past the trapezium at the thumb's bone is the trapezium's)
     'vi': 'sụn khớp của khớp cổ tay – bàn tay', 'en': 'articular cartilage of the carpometacarpal joints'},
    {'id': 'cart.intermetacarpal_r', 'group': 'lg_intermetacarpal', 't': 1.0,
     'pieces': [face(b, tuple(x for x in MC[1:] if x != b), within=CARPALS + MC) for b in MC[1:]],
     'vi': 'sụn khớp của các khớp gian đốt bàn tay', 'en': 'articular cartilage of the intermetacarpal joints'},
    {'id': 'cart.metacarpophalangeal_r', 'group': 'lgg_metacarpophalangeal', 't': 1.0,
     'pieces': [comp(b, PP) for b in MC] + [comp(b, MC) for b in PP],
     'vi': 'sụn khớp của khớp đốt bàn – đốt ngón tay', 'en': 'articular cartilage of the metacarpophalangeal joints'},
    {'id': 'cart.interphalangeal_hand_r', 'group': 'lgg_interphalangeal_hand', 't': 1.0,
     'pieces': [comp(b, PP + MP + DP) for b in PP + MP + DP],
     'vi': 'sụn khớp của khớp gian đốt ngón tay', 'en': 'articular cartilage of the interphalangeal joints of the hand'},
]

# joint surfaces of these bones that belong to another member (each with the reason)
SKIP = [
    ('the manubrium is here only as the bone the clavicle faces: its own joint surfaces are the trunk member\'s', [face('manubrium', (), invert=True)]),
    ('a costal cartilage is cartilage all through: a part of the ribcage', [face('cartilage.costal_1_r', (), invert=True)]),
]
