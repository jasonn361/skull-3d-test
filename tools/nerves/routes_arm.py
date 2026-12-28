"""Where the arm's nerves run, for tools/vessels/planes.py: the brachial plexus from the neck to the finger tips.
The tables are those of tools/vessels/routes_leg.py, where every one of them is explained: ROUTES (way points of a
stretch, metres, app axes), DRAWN (lines the source lacks), THROUGH (muscles a nerve may run inside), ORDER (what it runs
over and under), BESIDE and ROWS (relations the check measures), EXCEPT (what the check accepts, with the reason).

The relations: VTT pages 355 to 359 (13.2.10 "Thần kinh chi trên"); Y Hà Nội, "Thần kinh chi trên" (testyhoc.vn); where
those two are silent, the nerve's own sources in data_arm.py. The way points were read off cross sections of this model
with its bones, muscles, ligaments and the source's arteries and veins: for the plexus cut square to the axillary artery,
elsewhere level. (Those of the wrist and the hand went along when tools/wrist set the hand right on the forearm.)

Z-Anatomy has the roots, the three trunks and their six divisions, the posterior cord and every branch, but it runs the
roots behind scalenus medius, lets the lateral and the medial cord shrink to a point behind the clavicle, starts the median
nerve on the posterior cord, gives it no medial root and starts the musculocutaneous nerve loose in the arm."""

import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vessels'))
from fingers import lane  # noqa: E402

# points several lines share
UP, MID, LOW = (-.0440, 1.4515, -.0030), (-.0440, 1.4435, -.0022), (-.0450, 1.4350, -.0015)       # where the trunks begin
UP2, MID2, LOW2 = (-.0830, 1.4180, -.0112), (-.0829, 1.4160, -.0075), (-.0819, 1.4142, -.0050)   # where each divides
LAT, POST, MED = (-.1045, 1.4047, -.0038), (-.1040, 1.4040, -.0086), (-.0965, 1.4027, -.0110)    # where the cords begin
LAT2, POST2, MED2 = (-.1352, 1.3739, -.0091), (-.1310, 1.3720, -.0150), (-.1278, 1.3685, -.0100)  # and end
JOIN = (-.1440, 1.3560, -.0085)                                                                    # where the median nerve's roots meet
FORK = (-.2390, 1.1000, -.0222)                                                                    # where the radial nerve divides
SKIN = (-.1800, 1.1650, -.0165)                                                                    # where the medial cutaneous nerve of the forearm divides, under the skin
PECT = (-.1112, 1.3770, .0190)                                                                     # where the lateral pectoral nerve divides, behind pectoralis major
OUT_SUP = (-.2440, 1.0280, -.0335)                                                                 # its deep branch leaves supinator
PISI = (-.2576, .8472, .0397)                                                                      # where the ulnar nerve divides, on the thumb side of the pisiform, in front of the flexor retinaculum

ROUTES = {
    # ---------------------------------------------------------------- roots and trunks
    # The roots leave the spine one below the other and come out between scalenus anterior and scalenus medius; C5 and C6 make
    # the superior trunk, C7 the middle, C8 and T1 the inferior one. T1 passes beneath the neck of the first rib and up in
    # front of it. Z-Anatomy runs all of them behind scalenus medius
    'Roots of brachial plexus.r#0': {'on': {'end': ('Superior trunk of brachial plexus.r#0', UP)}, 'way': [
        (-.0134, 1.4898, -.0159), (-.0205, 1.4885, -.0128), (-.0262, 1.4850, -.0085), (-.0310, 1.4785, -.0062), (-.0340, 1.4700, -.0050), (-.0378, 1.4610, -.0028), UP, 'end']},
    'Roots of brachial plexus.r#1': {'on': {'end': ('Superior trunk of brachial plexus.r#0', UP)}, 'way': [
        (-.0173, 1.4731, -.0168), (-.0208, 1.4725, -.0170), (-.0245, 1.4705, -.0140), (-.0290, 1.4680, -.0085), (-.0335, 1.4630, -.0045), (-.0380, 1.4570, -.0025), UP, 'end']},
    'Roots of brachial plexus.r#2': {'on': {'end': ('Middle trunk of brachial plexus.r#0', MID)}, 'way': [
        (-.0155, 1.4583, -.0227), (-.0205, 1.4572, -.0200), (-.0258, 1.4556, -.0145), (-.0310, 1.4530, -.0082), (-.0350, 1.4495, -.0035), (-.0390, 1.4465, -.0018), MID, 'end']},
    'Roots of brachial plexus.r#3': {'on': {'end': ('Inferior trunk of brachial plexus.r#0', LOW)}, 'way': [
        (-.0144, 1.4485, -.0285), (-.0205, 1.4470, -.0252), (-.0268, 1.4445, -.0190), (-.0322, 1.4412, -.0115), (-.0366, 1.4383, -.0045), (-.0410, 1.4362, -.0012), LOW, 'end']},
    'Roots of brachial plexus.r#4': {'on': {'end': ('Inferior trunk of brachial plexus.r#0', LOW)}, 'way': [
        (-.0139, 1.4345, -.0347), (-.0167, 1.4339, -.0321), (-.0190, 1.4327, -.0291), (-.0205, 1.4315, -.0256), (-.0222, 1.4319, -.0221), (-.0250, 1.4333, -.0190), (-.0302, 1.4342, -.0139),
        (-.0350, 1.4342, -.0090), (-.0398, 1.4344, -.0045), LOW, 'end']},
    # The trunks run down and outward behind the lower belly of omohyoid and the clavicle, on the subclavian artery, the
    # inferior one behind it; behind the clavicle each splits into an anterior and a posterior division
    'Superior trunk of brachial plexus.r#0': {'way': [
        'start', UP, (-.0492, 1.4430, -.0065), (-.0540, 1.4352, -.0100), (-.0605, 1.4308, -.0115), (-.0665, 1.4275, -.0145), (-.0725, 1.4235, -.0150), UP2, 'end']},
    'Middle trunk of brachial plexus.r#0': {'way': [
        'start', MID, (-.0492, 1.4365, -.0048), (-.0537, 1.4300, -.0075), (-.0600, 1.4273, -.0085), (-.0660, 1.4250, -.0110), (-.0720, 1.4215, -.0110), MID2, 'end']},
    'Inferior trunk of brachial plexus.r#0': {'way': [
        'start', LOW, (-.0490, 1.4300, -.0030), (-.0534, 1.4255, -.0045), (-.0596, 1.4235, -.0058), (-.0670, 1.4222, -.0062), (-.0725, 1.4190, -.0056), LOW2, 'end']},
    # The anterior divisions of the superior and the middle trunk make the lateral cord, that of the inferior trunk the medial
    # cord, the three posterior ones the posterior cord. Z-Anatomy leads the inferior trunk's posterior division to the lateral cord
    'Anterior division of superior trunk of brachial plexus.r#0': {
        'on': {'start': ('built:lateral_cord#0', LAT), 'end': ('Superior trunk of brachial plexus.r#0', UP2)}, 'way': [
            'start', LAT, (-.1010, 1.4064, -.0075), (-.0980, 1.4076, -.0098), (-.0950, 1.4088, -.0120), (-.0920, 1.4108, -.0132), (-.0890, 1.4130, -.0140), (-.0860, 1.4153, -.0132), UP2, 'end'], 'r': .0010},
    'Posterior division of superior trunk of brachial plexus.r#0': {
        'on': {'start': ('Superior trunk of brachial plexus.r#0', UP2), 'end': ('Posterior cord of brachial plexus.r#0', POST)}, 'way': [
            'start', UP2, (-.0860, 1.4170, -.0145), (-.0890, 1.4150, -.0161), (-.0920, 1.4122, -.0162), (-.0950, 1.4093, -.0154), (-.0980, 1.4067, -.0134), (-.1010, 1.4052, -.0110), POST, 'end'], 'r': .0010},
    'Anterior division of middle trunk of brachial plexus.r#0': {
        'on': {'start': ('built:lateral_cord#0', LAT), 'end': ('Middle trunk of brachial plexus.r#0', MID2)}, 'way': [
            'start', LAT, (-.1010, 1.4056, -.0059), (-.0980, 1.4066, -.0080), (-.0950, 1.4077, -.0099), (-.0920, 1.4102, -.0112), (-.0890, 1.4122, -.0118), (-.0860, 1.4143, -.0100), MID2, 'end'], 'r': .0010},
    'Posterior division of middle trunk of brachial plexus.r#0': {
        'on': {'start': ('Middle trunk of brachial plexus.r#0', MID2), 'end': ('Posterior cord of brachial plexus.r#0', POST)}, 'way': [
            'start', MID2, (-.0860, 1.4135, -.0090), (-.0890, 1.4104, -.0105), (-.0920, 1.4081, -.0111), (-.0950, 1.4062, -.0113), (-.0980, 1.4050, -.0107), (-.1010, 1.4045, -.0096), POST, 'end'], 'r': .0010},
    'Anterior division of inferior trunk of brachial plexus.r#0': {
        'on': {'start': ('Inferior trunk of brachial plexus.r#0', LOW2), 'end': ('built:medial_cord#0', MED)}, 'way': ['start', LOW2, (-.0858, 1.4090, -.0059), (-.0904, 1.4050, -.0079), (-.0941, 1.4034, -.0097), MED, 'end'], 'r': .0010},
    'Posterior division of inferior trunk of brachial plexus.r#0': {
        'on': {'start': ('Inferior trunk of brachial plexus.r#0', LOW2), 'end': ('Posterior cord of brachial plexus.r#0', POST)}, 'way': ['start', LOW2, (-.0865, 1.4102, -.0083), (-.0912, 1.4064, -.0111), (-.0953, 1.4054, -.0104), (-.0996, 1.4049, -.0094), POST, 'end'], 'r': .0010},
    # ---------------------------------------------------------------- the posterior cord
    # above pectoralis minor lateral to the artery, behind the muscle behind the artery; at its lower border it divides into
    # the axillary and the radial nerve
    'Posterior cord of brachial plexus.r#0': {'way': [
        'start', POST, (-.1080, 1.4006, -.0094), (-.1118, 1.3968, -.0100), (-.1165, 1.3895, -.0112), (-.1233, 1.3829, -.0126), POST2, 'end']},
    # ---------------------------------------------------------------- branches above the clavicle
    # from the C5 root through scalenus medius, then beneath levator scapulae and the rhomboids
    'Dorsal scapular nerve.r#0': {'on': {'start': ('Roots of brachial plexus.r#0', (-.0262, 1.4850, -.0085))}, 'way': [
        'start', (-.0262, 1.4850, -.0085), (-.0282, 1.4795, -.0130), (-.0294, 1.4700, -.0185)]},
    # from the roots C5, C6 and C7, down behind the trunks, the cords and the axillary artery on the outer surface of
    # serratus anterior. Z-Anatomy has no root from C7 and leads the nerve down in front of the artery
    'Long thoracic nerve.r#0': {'on': {'start': ('Roots of brachial plexus.r#0', (-.0290, 1.4815, -.0070))}, 'way': [
        'start', (-.0290, 1.4815, -.0070), (-.0318, 1.4760, -.0140), (-.0345, 1.4680, -.0210), (-.0385, 1.4570, -.0255), (-.0440, 1.4460, -.0255), (-.0535, 1.4340, -.0215), (-.0640, 1.4275, -.0215),
        (-.0752, 1.4220, -.0212), (-.0835, 1.4165, -.0198), (-.0902, 1.4099, -.0170), (-.0967, 1.4032, -.0157), (-.1036, 1.3970, -.0157), (-.1084, 1.3890, -.0150), (-.1120, 1.3780, -.0135),
        (-.1170, 1.3650, -.0130), (-.1240, 1.3520, -.0135), (-.1316, 1.3400, -.0145)]},
    'Long thoracic nerve.r#1': {'on': {'start': ('Roots of brachial plexus.r#1', (-.0290, 1.4680, -.0085)), 'end': ('Long thoracic nerve.r#0', (-.0385, 1.4570, -.0255))}, 'way': [
        'start', (-.0290, 1.4680, -.0085), (-.0320, 1.4650, -.0150), (-.0350, 1.4610, -.0215), (-.0385, 1.4570, -.0255), 'end']},
    # from the superior trunk down in front of the plexus and the subclavian artery to the back of subclavius
    'Subclavian nerve.r#0': {'on': {'start': ('Superior trunk of brachial plexus.r#0', (-.0492, 1.4430, -.0065))}, 'way': [
        'start', (-.0492, 1.4430, -.0065), (-.0505, 1.4375, .0000), (-.0525, 1.4300, .0045), (-.0555, 1.4200, .0070), (-.0600, 1.4110, .0110), (-.0645, 1.4030, .0170), (-.0663, 1.3965, .0284), 'end']},
    # from the superior trunk, beneath trapezius and omohyoid, through the scapular notch, between supraspinatus and the bone,
    # round the base of the spine of the scapula into infraspinatus
    'Suprascapular nerve.r#0': {'on': {'start': ('Superior trunk of brachial plexus.r#0', (-.0540, 1.4352, -.0100))}, 'way': [
        'start', (-.0540, 1.4352, -.0100), (-.0600, 1.4330, -.0165), (-.0680, 1.4280, -.0240), (-.0790, 1.4210, -.0320), (-.0906, 1.4100, -.0388)]},
    # ---------------------------------------------------------------- branches of the cords
    # from the lateral cord forward in front of the axillary vessels, above pectoralis minor, to the back of pectoralis major
    # (Z-Anatomy runs it and all its branches over the front of the muscle, under the skin; see ORDER)
    'Lateral pectoral nerve.r#0': {'on': {'start': ('built:lateral_cord#0', (-.1067, 1.4032, -.0039))}, 'way': [
        'start', (-.1067, 1.4032, -.0039), (-.1090, 1.4000, .0005), (-.1105, 1.3955, .0040), (-.1108, 1.3900, .0060), (-.1110, 1.3840, .0110), PECT, (-.1095, 1.3680, .0310), (-.1060, 1.3550, .0362), (-.1010, 1.3420, .0447),
        (-.0950, 1.3310, .0538), (-.0870, 1.3220, .0624), (-.0780, 1.3140, .0708), (-.0690, 1.3080, .0784), (-.0600, 1.3040, .0839), (-.0500, 1.3010, .0889), (-.0400, 1.2990, .0920), 'end']},
    'Lateral pectoral nerve.r#1': {'on': {'start': ('Lateral pectoral nerve.r#0', PECT)}, 'way': [
        # (on the inner side of the pectoral branch of the thoracoacromial artery, which it goes along with)
        'start', PECT, (-.1125, 1.3660, .0275), (-.1130, 1.3560, .0325), (-.1138, 1.3480, .0375), (-.1148, 1.3380, .0427), (-.1160, 1.3320, .0443), (-.1165, 1.3260, .0463), (-.1170, 1.3200, .0487), (-.1178, 1.3120, .0517), (-.1180, 1.3040, .0540), (-.1183, 1.2980, .0558),
        (-.1195, 1.2900, .0575), (-.1202, 1.2780, .0612), (-.1185, 1.2680, .0674), (-.1150, 1.2600, .0738), 'end']},
    'Lateral pectoral nerve.r#2': {'on': {'start': ('Lateral pectoral nerve.r#1', (-.1165, 1.3260, .0463))}, 'way': [
        'start', (-.1165, 1.3260, .0463), (-.1135, 1.3180, .0513), (-.1090, 1.3090, .0588), (-.1000, 1.2980, .0671), (-.0910, 1.2920, .0756), (-.0810, 1.2870, .0831), 'end']},
    'Lateral pectoral nerve.r#3': {'on': {'start': ('Lateral pectoral nerve.r#1', (-.1183, 1.2980, .0558))}, 'way': [
        'start', (-.1183, 1.2980, .0558), (-.1235, 1.2830, .0565), (-.1250, 1.2700, .0615), (-.1240, 1.2550, .0660), (-.1220, 1.2420, .0722), (-.1190, 1.2320, .0791), 'end']},
    'Lateral pectoral nerve.r#4': {'on': {'start': ('Lateral pectoral nerve.r#0', (-.1105, 1.3955, .0040))}, 'way': [
        'start', (-.1105, 1.3955, .0040), (-.1050, 1.3935, .0045), (-.0975, 1.3915, .0095), (-.0900, 1.3890, .0165), 'end']},
    # from the medial cord forward between the axillary artery and vein into pectoralis minor, through it to pectoralis major.
    # Z-Anatomy takes it from the inferior trunk above the clavicle
    'Medial pectoral nerve.r#1': {'on': {'start': ('built:medial_cord#0', (-.1142, 1.3855, -.0098))}, 'way': [
        'start', (-.1142, 1.3855, -.0098), (-.1136, 1.3812, -.0040), (-.1115, 1.3762, .0030), (-.1088, 1.3700, .0110), (-.1050, 1.3630, .0220), (-.1030, 1.3560, .0320), (-.1035, 1.3500, .0401)]},
    'Medial pectoral nerve.r#0': {'on': {'start': ('Medial pectoral nerve.r#1', (-.1088, 1.3700, .0110))}, 'way': [
        'start', (-.1088, 1.3700, .0110), (-.1040, 1.3690, .0190), (-.0960, 1.3690, .0270), (-.0860, 1.3700, .0345), (-.0740, 1.3700, .0400), (-.0592, 1.3686, .0476), 'end']},
    # between serratus anterior and subscapularis into the upper part of the latter
    'Superior subscapular nerve.r#0': {'on': {'start': ('Posterior cord of brachial plexus.r#0', (-.1118, 1.3968, -.0100))}, 'way': [
        'start', (-.1118, 1.3968, -.0100), (-.1150, 1.3905, -.0185), (-.1168, 1.3840, -.0265), (-.1168, 1.3780, -.0340), (-.1155, 1.3720, -.0415), (-.1120, 1.3665, -.0520), (-.1023, 1.3628, -.0680),
        (-.0950, 1.3585, -.0765), (-.0867, 1.3550, -.0845), 'end']},
    'Inferior subscapular nerve.r#0': {'on': {'start': ('Posterior cord of brachial plexus.r#0', (-.1210, 1.3850, -.0120))}, 'way': ['start', (-.1210, 1.3850, -.0120), (-.1200, 1.3795, -.0210), (-.1180, 1.3735, -.0325), (-.1138, 1.3600, -.0502)]},
    'Inferior subscapular nerve.r#1': {'way': [(-.1115, 1.3050, -.0752), (-.1155, 1.2950, -.0785), (-.1200, 1.2880, -.0812), 'end']},     # (its branch to teres major)
    # with its artery down in front of subscapularis and teres major to the inner surface of latissimus dorsi. Z-Anatomy leads it
    # through the gap between the scapula and teres major to the back of that muscle
    'Thoracodorsal nerve.r#0': {'on': {'start': ('Posterior cord of brachial plexus.r#0', (-.1175, 1.3885, -.0114))}, 'way': [
        'start', (-.1175, 1.3885, -.0114), (-.1180, 1.3830, -.0190), (-.1193, 1.3740, -.0290), (-.1203, 1.3650, -.0372), (-.1225, 1.3550, -.0425), (-.1255, 1.3450, -.0470), (-.1290, 1.3350, -.0505),
        (-.1340, 1.3200, -.0545), (-.1395, 1.3050, -.0602), (-.1400, 1.2900, -.0640), (-.1395, 1.2800, -.0680), (-.1375, 1.2700, -.0755), (-.1330, 1.2600, -.0790), (-.1270, 1.2500, -.0815),
        (-.1200, 1.2400, -.0830), (-.1110, 1.2300, -.0865), (-.0988, 1.2187, -.0910), 'end']},
    'Thoracodorsal nerve.r#1': {'on': {'start': ('Thoracodorsal nerve.r#0', (-.1398, 1.3000, -.0612))}, 'way': ['start', (-.1398, 1.3000, -.0612), (-.1462, 1.2900, -.0580), (-.1487, 1.2790, -.0565)]},
    'Thoracodorsal nerve.r#2': {'on': {'start': ('Thoracodorsal nerve.r#0', (-.1330, 1.2600, -.0790))}, 'way': [
        'start', (-.1330, 1.2600, -.0790), (-.1250, 1.2535, -.0840), (-.1160, 1.2490, -.0925), (-.1060, 1.2450, -.0985)]},
    # ---------------------------------------------------------------- musculocutaneous nerve
    # from the lateral cord at the lower border of pectoralis minor, through coracobrachialis, down and outward between biceps
    # and brachialis; beside the biceps tendon it pierces the fascia and runs on as the lateral cutaneous nerve of the forearm
    # along the outer border of the forearm to the wrist. Z-Anatomy starts it loose in the arm and leads it out medially, behind
    # the tendon
    'Musculocutaneous nerve.r#0': {'on': {'start': ('built:lateral_cord#0', LAT2)}, 'way': [
        'start', LAT2, (-.1398, 1.3650, -.0102), (-.1455, 1.3550, -.0115), (-.1525, 1.3450, -.0130), (-.1595, 1.3350, -.0155), (-.1660, 1.3250, -.0172), (-.1718, 1.3150, -.0185), (-.1775, 1.3050, -.0192),
        (-.1828, 1.2950, -.0195), (-.1882, 1.2850, -.0190), (-.1932, 1.2750, -.0183), (-.1978, 1.2650, -.0183), (-.2015, 1.2550, -.0193), (-.2045, 1.2450, -.0207), (-.2068, 1.2350, -.0220),
        (-.2087, 1.2250, -.0235), (-.2103, 1.2150, -.0250), (-.2116, 1.2050, -.0262), (-.2128, 1.1950, -.0271), (-.2142, 1.1850, -.0276), (-.2162, 1.1750, -.0273), (-.2190, 1.1650, -.0260),
        (-.2222, 1.1550, -.0236), (-.2252, 1.1450, -.0207), (-.2275, 1.1350, -.0183), (-.2288, 1.1250, -.0165), (-.2297, 1.1150, -.0148), (-.2302, 1.1050, -.0130), 'end']},
    'Lateral antebrachial cutaneous nerve.r#0': {'on': {'start': ('Musculocutaneous nerve.r#0', (-.2302, 1.1050, -.0130))}, 'way': [
        'start', (-.2302, 1.1050, -.0130), (-.2310, 1.0950, -.0105), (-.2335, 1.0850, -.0065), (-.2410, 1.0750, -.0008), (-.2488, 1.0650, .0055)]},
    'Lateral antebrachial cutaneous nerve.r#0+': {'way': [
        (-.2740, .9550, .0010), (-.2768, .9350, .0040), (-.2790, .9150, .0085), (-.2815, .8950, .0140), (-.2860, .8775, .0209), (-.2900, .8639, .0281), 'end']},
    # ---------------------------------------------------------------- median nerve
    # its two roots meet lateral to the axillary artery; it runs down lateral to the brachial artery, crosses in front of it
    # near the insertion of coracobrachialis and goes on medial to it to the bend of the elbow, behind the bicipital
    # aponeurosis, in front of brachialis; between the heads of pronator teres, then behind flexor digitorum superficialis on
    # profundus. Z-Anatomy runs it inside coracobrachialis and biceps, medial to the artery all the way
    'Median nerve.r#1': {'way': [
        'start', JOIN, (-.1478, 1.3450, -.0075), (-.1508, 1.3350, -.0085), (-.1535, 1.3250, -.0105), (-.1565, 1.3150, -.0120), (-.1605, 1.3050, -.0135), (-.1645, 1.2950, -.0165), (-.1700, 1.2860, -.0193),
        (-.1730, 1.2740, -.0215), (-.1755, 1.2620, -.0243), (-.1758, 1.2550, -.0250), (-.1746, 1.2450, -.0245), (-.1740, 1.2350, -.0258), (-.1753, 1.2250, -.0264), (-.1764, 1.2150, -.0264),
        (-.1772, 1.2050, -.0252), (-.1787, 1.1950, -.0234), (-.1815, 1.1850, -.0215), (-.1820, 1.1750, -.0200)]},
    # about 5 cm above the wrist it comes out at the lateral border of superficialis, then runs behind the retinaculum in front
    # of the tendons through the carpal tunnel. Z-Anatomy runs it inside the muscle and its tendons
    'Median nerve.r#1+': {'way': [
        (-.2262, .9850, .0037), (-.2310, .9700, .0078), (-.2375, .9560, .0118), (-.2440, .9430, .0140), (-.2505, .9310, .0130), (-.2560, .9200, .0133), (-.2585, .9100, .0170), (-.2580, .9000, .0210),
        (-.2580, .8889, .0244), (-.2601, .8776, .0282),
        (-.2632, .8672, .0316), (-.2659, .8599, .0338), (-.2686, .8526, .0359), (-.2699, .8465, .0372), (-.2701, .8404, .0381), (-.2688, .8344, .0374), 'end']},
    # it leaves behind the nerve as it comes out of pronator teres and runs down on the front of the interosseous membrane
    # between flexor digitorum profundus and flexor pollicis longus into pronator quadratus. Z-Anatomy starts it above the
    # muscle and runs it inside profundus
    'Anterior interosseous nerve of forearm.r#0': {'on': {'start': ('Median nerve.r#1', (-.2252, 1.0600, -.0135))}, 'way': [
        'start', (-.2252, 1.0600, -.0135), (-.2270, 1.0510, -.0165), (-.2320, 1.0430, -.0200), (-.2360, 1.0350, -.0212), (-.2385, 1.0250, -.0210), (-.2408, 1.0150, -.0200), (-.2422, 1.0000, -.0154),
        (-.2436, .9850, -.0118), (-.2448, .9700, -.0088), (-.2458, .9550, -.0059), (-.2468, .9400, -.0020), (-.2478, .9300, .0009), (-.2488, .9200, .0044)]},
    # from the median nerve in the upper forearm inward between flexor digitorum superficialis and profundus into the ulnar
    # nerve. Z-Anatomy draws it from the carpal tunnel through the flexor retinaculum
    '(Communicating branch of median nerve with ulnar nerve).r#0': {
        'on': {'start': ('Median nerve.r#1', (-.2198, 1.0251, -.0093)), 'end': ('Ulnar nerve.r#1', (-.2121, .9950, -.0153))}, 'way': [
        'start', (-.2198, 1.0251, -.0093), (-.2186, 1.0190, -.0097), (-.2169, 1.0137, -.0104), (-.2157, 1.0080, -.0113), (-.2150, 1.0024, -.0132), (-.2121, .9950, -.0153), 'end']},
    # to the skin of the ball of the thumb and the middle of the palm: it leaves above the retinaculum and runs over it
    'Palmar branch of median nerve.r#0': {'on': {'start': ('Median nerve.r#1', (-.2570, .9000, .0212))}, 'way': [
        'start', (-.2570, .9000, .0212), (-.2600, .8899, .0276), (-.2635, .8776, .0333), (-.2679, .8640, .0385), (-.2749, .8515, .0449), (-.2826, .8384, .0488), 'end']},
    # ---------------------------------------------------------------- ulnar nerve
    # between the axillary artery and vein, medial to the brachial artery to the middle of the arm, through the medial
    # intermuscular septum, in front of the medial head of triceps, behind the medial epicondyle, between the heads of flexor
    # carpi ulnaris, beneath this muscle on flexor digitorum profundus, medial to the ulnar artery in the lower two thirds.
    # Z-Anatomy runs it through coracobrachialis, over the tip of the epicondyle and outside flexor carpi ulnaris
    'Ulnar nerve.r#1': {'on': {'start': ('built:medial_cord#0', MED2)}, 'way': [
        'start', MED2, (-.1305, 1.3640, -.0087), (-.1364, 1.3550, -.0092), (-.1407, 1.3450, -.0102), (-.1438, 1.3350, -.0125), (-.1463, 1.3250, -.0152), (-.1495, 1.3150, -.0178), (-.1537, 1.3050, -.0205),
        (-.1580, 1.2950, -.0222), (-.1618, 1.2850, -.0212), (-.1640, 1.2760, -.0195), (-.1656, 1.2680, -.0190), (-.1672, 1.2620, -.0202), (-.1680, 1.2560, -.0230), (-.1692, 1.2500, -.0262),
        (-.1712, 1.2440, -.0295), (-.1745, 1.2350, -.0332), (-.1766, 1.2250, -.0347), (-.1775, 1.2150, -.0350), (-.1778, 1.2050, -.0350), (-.1780, 1.1950, -.0355), (-.1785, 1.1850, -.0365)]},
    'Ulnar nerve.r#1+': {'way': [
        (-.1815, 1.1350, -.0428), (-.1860, 1.1250, -.0442), (-.1905, 1.1150, -.0452), (-.1960, 1.1050, -.0445), (-.2000, 1.0950, -.0402), (-.1988, 1.0850, -.0395), (-.1965, 1.0750, -.0385),
        (-.1963, 1.0650, -.0360), (-.1978, 1.0550, -.0327), (-.1985, 1.0450, -.0300), (-.2005, 1.0350, -.0277), (-.2030, 1.0250, -.0262), (-.2065, 1.0150, -.0235), (-.2110, 1.0000, -.0168),
        (-.2140, .9850, -.0120), (-.2185, .9700, -.0072), (-.2225, .9550, -.0040), (-.2285, .9400, .0005), (-.2320, .9250, .0045), (-.2355, .9130, .0092), (-.2382, .9010, .0145), (-.2400, .8890, .0190),
        (-.2450, .8778, .0220), (-.2486, .8700, .0250), (-.2513, .8640, .0277), (-.2537, .8595, .0304), (-.2561, .8550, .0342), (-.2571, .8520, .0372), PISI, 'end']},
    # one of the two for flexor carpi ulnaris, near the elbow, one for profundus
    'Muscular branches of ulnar nerve.r#0': {'on': {'start': ('Ulnar nerve.r#1', (-.1978, 1.0550, -.0327))}, 'way': ['start', (-.1978, 1.0550, -.0327), (-.1955, 1.0510, -.0305), (-.1930, 1.0470, -.0270), (-.1915, 1.0430, -.0230), 'end']},
    # halfway down the forearm, in front of the ulnar artery, through the fascia to the skin of the little finger's ball.
    # Z-Anatomy ends it in the middle of the palm
    'Palmar branch of ulnar nerve.r#0': {'on': {'start': ('Ulnar nerve.r#1', (-.2285, .9400, .0005))}, 'way': [
        'start', (-.2285, .9400, .0005), (-.2325, .9250, .0075), (-.2370, .9100, .0145), (-.2405, .8950, .0205), (-.2437, .8798, .0269), (-.2484, .8641, .0342), (-.2516, .8485, .0413), (-.2515, .8334, .0456),
        (-.2498, .8184, .0476), 'end']},
    # about 5 cm above the wrist, down and backward beneath the tendon of flexor carpi ulnaris to the back of the hand.
    # Z-Anatomy lets it leave at the wrist
    'Dorsal branch of ulnar nerve.r#1': {'on': {'start': ('Ulnar nerve.r#1', (-.2355, .9130, .0092))}, 'way': [
        'start', (-.2355, .9130, .0092), (-.2352, .9020, .0095), (-.2348, .8900, .0092), (-.2352, .8780, .0112), (-.2370, .8680, .0138), (-.2388, .8600, .0142)]},
    # (its branch to the ring and the little finger: under the skin, on the inner side of the dorsal metacarpal artery)
    'Dorsal branch of ulnar nerve.r#1+': {'way': [(-.2503, .8098, .0228), (-.2503, .7984, .0257), (-.2505, .7914, .0276), (-.2508, .7864, .0293), (-.2513, .7819, .0314), 'end']},
    # beside the pisiform it divides: the superficial branch goes on to the fingers, the deep one with the deep branch of the
    # ulnar artery between abductor and flexor digiti minimi, through opponens, along the deep palmar arch behind the tendons.
    # Z-Anatomy calls the nerve so from 4 cm further up
    'Superficial branch of ulnar nerve.r#0': {'on': {'start': ('Ulnar nerve.r#1', PISI)}, 'way': ['start', PISI, (-.2570, .8430, .0400), (-.2556, .8384, .0393), (-.2553, .8314, .0401), 'end']},
    'Deep branch of ulnar nerve.r#0': {'on': {'start': ('Ulnar nerve.r#1', PISI)}, 'way': [
        'start', PISI, (-.2564, .8430, .0385), (-.2548, .8384, .0362), (-.2545, .8334, .0336), (-.2588, .8289, .0316), (-.2653, .8274, .0309), (-.2723, .8274, .0316), (-.2793, .8279, .0333), (-.2853, .8289, .0353), (-.2907, .8293, .0368), 'end']},
    'Common palmar digital branches of ulnar nerve.r#0': {'on': {'start': ('Superficial branch of ulnar nerve.r#0', (-.2553, .8314, .0401))}, 'way': ['start', (-.2553, .8314, .0401), (-.2556, .8214, .0403), (-.2553, .8116, .0403)]},
    'Proper palmar digital branches of ulnar nerve.r#1': {'on': {'start': ('Superficial branch of ulnar nerve.r#0', (-.2553, .8314, .0401))}, 'way': ['start', (-.2553, .8314, .0401), (-.2523, .8234, .0416), (-.2478, .8134, .0431), (-.2438, .8034, .0441)]},
    # ---------------------------------------------------------------- radial nerve
    # behind the axillary artery, in front of subscapularis, teres major and latissimus dorsi, round their lower border with the
    # deep brachial artery between the long and the medial head of triceps, in its groove on the back of the humerus, through
    # the lateral intermuscular septum, deep between brachialis and brachioradialis to the front of the lateral epicondyle.
    # Z-Anatomy runs it through the tendons of teres major and latissimus and on the surface of the last groove
    'Radial nerve.r#0': {'on': {'start': ('Posterior cord of brachial plexus.r#0', POST2)}, 'way': [
        'start', POST2, (-.1355, 1.3650, -.0195), (-.1420, 1.3550, -.0225), (-.1480, 1.3450, -.0245), (-.1535, 1.3350, -.0285), (-.1560, 1.3250, -.0305), (-.1570, 1.3150, -.0302), (-.1620, 1.3050, -.0303),
        (-.1670, 1.2980, -.0300), (-.1720, 1.2930, -.0340), (-.1755, 1.2880, -.0400), (-.1800, 1.2830, -.0440), (-.1860, 1.2760, -.0452), (-.1920, 1.2680, -.0448), (-.1985, 1.2600, -.0455),
        (-.2035, 1.2450, -.0461), (-.2075, 1.2350, -.0467), (-.2115, 1.2250, -.0465), (-.2160, 1.2150, -.0448), (-.2195, 1.2050, -.0418), (-.2210, 1.1950, -.0407), (-.2215, 1.1850, -.0404),
        (-.2230, 1.1750, -.0392), (-.2255, 1.1650, -.0375), (-.2278, 1.1550, -.0365), (-.2310, 1.1450, -.0358), (-.2343, 1.1350, -.0342), (-.2368, 1.1200, -.0310), (-.2378, 1.1100, -.0262), FORK, 'end']},
    # its branches to triceps and anconeus leave behind the humerus, those to brachioradialis and extensor carpi radialis longus
    # in front of the lateral septum. Z-Anatomy takes the former from the bend of the elbow, too, and up again to triceps
    'Muscular branches of radial nerve.r#0': {'on': {'start': ('Radial nerve.r#0', (-.1860, 1.2760, -.0452))}, 'way': [
        'start', (-.1860, 1.2760, -.0452), (-.1895, 1.2600, -.0520), (-.1935, 1.2350, -.0550), (-.1990, 1.2050, -.0560), (-.2060, 1.1750, -.0560), (-.2140, 1.1450, -.0555), (-.2220, 1.1200, -.0555), (-.2290, 1.1000, -.0565), 'end']},
    'Muscular branches of radial nerve.r#1': {'on': {'start': ('Radial nerve.r#0', (-.1985, 1.2600, -.0455))}, 'way': [
        'start', (-.1985, 1.2600, -.0455), (-.2025, 1.2520, -.0520), (-.2070, 1.2420, -.0580), (-.2110, 1.2280, -.0620), (-.2130, 1.2120, -.0640), 'end']},
    'Muscular branches of radial nerve.r#4': {'on': {'start': ('Radial nerve.r#0', (-.1620, 1.3050, -.0303))}, 'way': [
        'start', (-.1620, 1.3050, -.0303), (-.1645, 1.2980, -.0400), (-.1660, 1.2880, -.0490), (-.1670, 1.2760, -.0560), (-.1680, 1.2620, -.0600), 'end']},
    'Muscular branches of radial nerve.r#2': {'on': {'start': ('Radial nerve.r#0', (-.2310, 1.1450, -.0358))}, 'way': [
        'start', (-.2310, 1.1450, -.0358), (-.2360, 1.1380, -.0352), (-.2420, 1.1280, -.0330), (-.2470, 1.1160, -.0290), (-.2510, 1.1040, -.0240), 'end']},
    'Muscular branches of radial nerve.r#3': {'on': {'start': ('Radial nerve.r#0', (-.2368, 1.1200, -.0310))}, 'way': [
        'start', (-.2368, 1.1200, -.0310), (-.2430, 1.1150, -.0335), (-.2500, 1.1080, -.0365), (-.2550, 1.0980, -.0385), (-.2586, 1.0880, -.0400), 'end']},
    # both skin nerves leave the radial nerve in its groove; the posterior cutaneous nerve of the forearm comes through the
    # lateral head of triceps, passes behind the lateral epicondyle and runs down the middle of the back of the forearm.
    # Z-Anatomy starts it in the bend of the elbow
    'Posterior antebrachial cutaneous nerve.r#0': {'on': {'start': ('Radial nerve.r#0', (-.2075, 1.2350, -.0467))}, 'way': [
        'start', (-.2075, 1.2350, -.0467), (-.2150, 1.2250, -.0490), (-.2225, 1.2130, -.0490), (-.2290, 1.1980, -.0475), (-.2335, 1.1800, -.0480), (-.2370, 1.1600, -.0505), (-.2410, 1.1400, -.0530),
        (-.2455, 1.1200, -.0555), (-.2490, 1.1000, -.0580), (-.2520, 1.0800, -.0565), (-.2520, 1.0650, -.0540)]},
    # it runs beneath brachioradialis, on supinator and then on pronator teres, lateral to the radial artery; where the middle and the lower third of the forearm meet it
    # turns backward beneath the tendon of brachioradialis and divides over the tendons of the thumb. Z-Anatomy runs it in
    # front of the tendon with the artery to the wrist
    'Superficial branch of radial nerve.r#0': {'on': {'start': ('Radial nerve.r#0', FORK)}, 'way': [
        # (between brachioradialis and pronator teres: the two lie wall to wall in this model, and it goes round the outer edge of
        # pronator teres onto its front)
        'start', FORK, (-.2400, 1.0920, -.0180), (-.2362, 1.0864, -.0132), (-.2380, 1.0815, -.0131), (-.2407, 1.0765, -.0126), (-.2434, 1.0718, -.0115), (-.2452, 1.0680, -.0100), (-.2463, 1.0645, -.0086),
        (-.2469, 1.0610, -.0070), (-.2474, 1.0570, -.0052), (-.2481, 1.0525, -.0038), (-.2492, 1.0480, -.0023), (-.2507, 1.0430, -.0014), (-.2524, 1.0380, -.0015), (-.2541, 1.0335, -.0019), (-.2559, 1.0285, -.0024),
        (-.2576, 1.0235, -.0032), (-.2591, 1.0180, -.0041), (-.2603, 1.0120, -.0047), (-.2613, 1.0055, -.0052), (-.2622, .9985, -.0062), (-.2632, .9915, -.0073), (-.2645, .9845, -.0082), (-.2668, .9700, -.0068), (-.2700, .9550, -.0065), (-.2738, .9440, -.0058), (-.2788, .9330, -.0045),
        (-.2815, .9200, -.0030), (-.2832, .9050, -.0008), (-.2855, .8900, .0040), (-.2880, .8774, .0095), (-.2912, .8680, .0155), (-.2947, .8598, .0234), (-.3002, .8510, .0340), (-.3049, .8424, .0431), (-.3072, .8354, .0486), 'end']},
    'Superficial branch of radial nerve.r#1': {'on': {'start': ('Superficial branch of radial nerve.r#0', (-.2880, .8774, .0095))}, 'way': ['start', (-.2880, .8774, .0095), (-.2892, .8690, .0110), (-.2896, .8610, .0133), (-.2903, .8534, .0184), 'end']},
    # it winds round the radius between the two layers of supinator, comes out at the muscle's lower border and gives branches to
    # the superficial extensors (the line drawn on); what is left is the posterior interosseous nerve, which runs with its
    # artery between the two extensor layers, then beneath extensor pollicis longus on the membrane to the wrist joint.
    # Z-Anatomy leads two nerves side by side down to the wrist, both inside the muscles
    'Deep branch of radial nerve.r#0': {'on': {'start': ('Radial nerve.r#0', FORK)}, 'way': [
        'start', FORK, (-.2455, 1.0920, -.0222), (-.2500, 1.0840, -.0272), (-.2518, 1.0750, -.0310), (-.2512, 1.0650, -.0332), (-.2490, 1.0550, -.0345), (-.2465, 1.0450, -.0338), (-.2450, 1.0350, -.0325),
        OUT_SUP, (-.2442, 1.0200, -.0365), (-.2455, 1.0100, -.0400), (-.2470, .9980, -.0420), 'end']},
    'Posterior interosseous nerve of forearm.r#0': {'on': {'start': ('Deep branch of radial nerve.r#0', OUT_SUP)}, 'way': [
        'start', OUT_SUP, (-.2430, 1.0150, -.0325), (-.2445, 1.0000, -.0300), (-.2455, .9850, -.0285), (-.2455, .9700, -.0265), (-.2455, .9550, -.0232), (-.2458, .9400, -.0172), (-.2470, .9300, -.0105),
        (-.2490, .9220, -.0040), (-.2508, .9130, -.0005), (-.2522, .9010, .0008), (-.2550, .8890, .0022), (-.2578, .8780, .0035), (-.2612, .8680, .0045), (-.2645, .8600, .0065), (-.2687, .8447, .0141), 'end']},
    # ---------------------------------------------------------------- axillary nerve
    # first lateral to the radial nerve behind the artery on subscapularis, then back through the quadrangular space, between
    # the long head of triceps and the humerus, and round the surgical neck beneath deltoid with the posterior circumflex
    # humeral vessels. Z-Anatomy starts it on the lateral cord
    'Axillary nerve.r#0': {'on': {'start': ('Posterior cord of brachial plexus.r#0', POST2)}, 'way': [
        'start', POST2, (-.1400, 1.3650, -.0200), (-.1480, 1.3560, -.0268), (-.1560, 1.3500, -.0335), (-.1640, 1.3465, -.0398), 'end']},
    'Muscular branches of axillary nerve.r#0': {'on': {'start': ('Axillary nerve.r#0', (-.1640, 1.3465, -.0398))}, 'way': [
        'start', (-.1640, 1.3465, -.0398), (-.1720, 1.3475, -.0432), (-.1800, 1.3520, -.0415), (-.1880, 1.3570, -.0395), (-.1950, 1.3580, -.0345), (-.1990, 1.3580, -.0260), (-.1985, 1.3590, -.0170), (-.1945, 1.3600, -.0100), 'end']},
    # ---------------------------------------------------------------- skin nerves of the inner side
    # medial to the axillary and the brachial artery; at the middle of the arm it comes through the fascia with the basilic vein.
    # Z-Anatomy runs it inside biceps
    'Medial antebrachial cutaneous nerve.r#0': {'on': {'start': ('built:medial_cord#0', MED2)}, 'way': [
        'start', MED2, (-.1292, 1.3630, -.0068), (-.1342, 1.3550, -.0066), (-.1388, 1.3450, -.0076), (-.1420, 1.3350, -.0097), (-.1445, 1.3250, -.0124), (-.1474, 1.3150, -.0150), (-.1512, 1.3050, -.0176),
        (-.1553, 1.2950, -.0190), (-.1598, 1.2850, -.0170), (-.1630, 1.2760, -.0148), (-.1650, 1.2680, -.0142), (-.1662, 1.2600, -.0148), (-.1672, 1.2500, -.0195), (-.1688, 1.2400, -.0238),
        (-.1708, 1.2300, -.0255), (-.1735, 1.2150, -.0250), (-.1762, 1.2000, -.0228), (-.1788, 1.1850, -.0200), (-.1800, 1.1750, -.0185), SKIN, 'end']},
    # its front branch in front of the median cubital vein to the front of the forearm, its back branch behind the basilic vein
    # in front of the medial epicondyle to the inner side of the forearm. Z-Anatomy divides it between artery and median nerve
    'Anterior branch of medial antebrachial cutaneous nerve.r#0': {'on': {'start': ('Medial antebrachial cutaneous nerve.r#0', SKIN)}, 'way': [
        'start', SKIN, (-.1835, 1.1520, -.0150), (-.1880, 1.1380, -.0125), (-.1930, 1.1250, -.0108), (-.1985, 1.1120, -.0088), (-.2030, 1.0950, -.0062)]},
    'Posterior branch of medial antebrachial cutaneous nerve.r#0': {'on': {'start': ('Medial antebrachial cutaneous nerve.r#0', SKIN)}, 'way': [
        'start', SKIN, (-.1785, 1.1520, -.0215), (-.1790, 1.1380, -.0250), (-.1810, 1.1250, -.0280), (-.1830, 1.1120, -.0305)]},
    # the smallest branch of the plexus: medial to the vein, down the inner side of the arm to the skin above the elbow.
    # Z-Anatomy runs it across the front of coracobrachialis
    'Medial brachial cutaneous nerve.r#0': {'on': {'start': ('built:medial_cord#0', (-.1199, 1.3790, -.0101))}, 'way': [
        'start', (-.1199, 1.3790, -.0101), (-.1225, 1.3700, -.0145), (-.1270, 1.3580, -.0160), (-.1325, 1.3450, -.0172), (-.1378, 1.3300, -.0190), (-.1432, 1.3150, -.0206), (-.1482, 1.3000, -.0216),
        (-.1530, 1.2850, -.0218), (-.1572, 1.2700, -.0198), (-.1598, 1.2560, -.0178), (-.1622, 1.2450, -.0205), (-.1655, 1.2350, -.0265), (-.1672, 1.2250, -.0340), (-.1690, 1.2130, -.0430), (-.1708, 1.2000, -.0525)]},
}

# The fingers. In front: level with the flexor tendons, in front of the arteries, to the finger tip ("tại bờ các ngón tay, các
# thần kinh ngón tay riêng nằm trước các động mạch", Y Hà Nội; so Gray's and eMedicine, see tools/vessels/fingers.py). At the
# back: the nerves end where the palmar ones take over the back of the finger, past its middle joint, in the thumb at the root of
# the nail, in the little finger at the last joint ("trừ ngón cái, các thần kinh mu ngón tay chỉ chi phối cho phần gần của mu các
# ngón tay", Y Hà Nội; Gray's). Z-Anatomy leads all of them to the nail.
# object -> the finger (1 = thumb) and the side of it that each of its lines runs along
PALMAR = {
    'Proper palmar digital branches of median nerve.r': [(2, 'radial'), (1, 'radial'), (1, 'ulnar'), (2, 'ulnar'), (3, 'radial'), (3, 'ulnar'), (4, 'radial')],
    'Proper palmar digital branches of ulnar nerve.r': [(5, 'radial'), (5, 'ulnar'), (4, 'ulnar')],
}
DORSAL = {
    'Dorsal digital branches of radial nerve.r': [(1, 'ulnar'), (2, 'radial'), (2, 'ulnar'), (3, 'radial'), (3, 'ulnar'), (4, 'radial'), (1, 'radial')],
    'Dorsal digital branches of ulnar nerve.r': [(5, 'radial'), (5, 'ulnar'), (4, 'ulnar')],
}
# (where a nerve comes to its finger past the artery: at the back of the hand it lies under the skin, the artery on the
# interossei; in front it crosses from behind the artery to the front of it)
BEFORE = {
    'Dorsal digital branches of radial nerve.r#5': [(-.2715, .7882, .0251), (-.2701, .7834, .0267), (-.2689, .7784, .0295), (-.2677, .7729, .0343), (-.2663, .7675, .0392)],
    'Proper palmar digital branches of ulnar nerve.r#0': [(-.2527, .7784, .0459), (-.2511, .7749, .0488)],
}
for group, what in ((PALMAR, 'nerve'), (DORSAL, 'dorsal nerve')):
    for obj, lines in group.items():
        for k, (digit, side) in enumerate(lines):
            first = 1 if (digit, side, what) == (1, 'radial', 'nerve') else 0          # (it crosses the thumb's tendon first)
            last = {'nerve': None, 'dorsal nerve': 7 if digit == 5 else 5}[what]
            line = f'{obj}#{k}'
            ROUTES[line + '+' if line in ROUTES else line] = {'way': BEFORE.get(line, []) + lane(digit, side, what, 1 if line in BEFORE else first, last) + ['end']}

DRAWN = {
    # the anterior divisions of the superior and middle trunk joined: above pectoralis minor and behind it on the outer side of
    # the axillary artery, to the muscle's lower border
    'built:lateral_cord': {'r': .0015, 'lines': [[LAT, (-.1088, 1.4016, -.0041), (-.1132, 1.3981, -.0045), (-.1195, 1.3918, -.0058), (-.1272, 1.3851, -.0073), LAT2]]},
    # the inferior trunk's anterior division: above pectoralis minor behind the artery, behind the muscle on its inner side
    'built:medial_cord': {'r': .0015, 'lines': [[MED, (-.1034, 1.3975, -.0114), (-.1095, 1.3915, -.0112), (-.1142, 1.3855, -.0098), (-.1199, 1.3790, -.0101), MED2]]},
    # the median nerve's roots, either side of the axillary artery below pectoralis minor, the medial one across its front
    'built:median_lateral_root': {'r': .0012, 'lines': [[LAT2, (-.1388, 1.3645, -.0082), JOIN]]},
    'built:median_medial_root': {'r': .0012, 'lines': [[MED2, (-.1322, 1.3650, -.0068), (-.1380, 1.3603, -.0064), JOIN]]},
    # the long thoracic nerve's root from C7, in front of scalenus medius
    'Long thoracic nerve.r': {'lines': [[(-.0405, 1.4457, -.0020), (-.0455, 1.4425, -.0050), (-.0490, 1.4390, -.0110), (-.0512, 1.4360, -.0170), (-.0535, 1.4335, -.0215)]]},
}

THROUGH = {
    'Dorsal scapular nerve.r#0': (('scalenus_medius', 1.490, 1.440), ('scalenus_posterior', 1.480, 1.430)),
    'Long thoracic nerve.r': (('scalenus_medius', 1.490, 1.435), ('scalenus_posterior', 1.480, 1.430)),
    'Medial pectoral nerve.r': ('pectoralis_minor',),
    # it enters the muscle it supplies
    'Superior subscapular nerve.r': (('subscapularis', 1.383, 1.340),),
    # it pierces coracobrachialis
    'Musculocutaneous nerve.r#0': (('coracobrachialis', 1.360, 1.300),),
    # between the two heads of pronator teres, which are one body in this model
    'Median nerve.r#1': (('pronator_teres', 1.105, 1.055),),
    'Muscular branches of median nerve.r': ('*',),
    # (profundus reaches through the interosseous membrane in this model, so in front of the membrane is inside the muscle)
    'Anterior interosseous nerve of forearm.r': (('flexor_digitorum_profundus', 1.030, .925), ('flexor_pollicis_longus', 1.030, .925), ('pronator_quadratus', .945, .880), ('pronator_teres', 1.075, 1.050)),
    'Muscular branches of ulnar nerve.r': ('*',),
    # it comes round the lower border of latissimus dorsi, whose tendon coracobrachialis overlaps in this model
    'Radial nerve.r#0': (('coracobrachialis', 1.312, 1.285), ('latissimus_dorsi', 1.312, 1.285), ('triceps_brachii', 1.295, 1.190)),
    'Muscular branches of radial nerve.r': ('*',),
    'Posterior antebrachial cutaneous nerve.r#0': (('triceps_brachii', 1.240, 1.180),),
    'Inferior lateral brachial cutaneous nerve.r': (('triceps_brachii', 1.240, 1.190),),
    'Deep branch of radial nerve.r': (('supinator', 1.090, 1.020), ('extensor_digitorum', 1.025, .990)),
    'Muscular branches of axillary nerve.r': ('deltoid',),
}

PALM = (0, -.25, .97)        # the palm looks forward
AHEAD, REAR = (0, 0, 1), (0, 0, -1)

ORDER = {
    # on the deep surface of pectoralis major
    'Lateral pectoral nerve.r': {'skin': (-.35, 0, .94), 'under': ['pectoralis_major']},
}

BESIDE = [
    ('Suprascapular nerve.r#0', (1.394, 1.391), 'lig.superior_transverse_scapular', 5.0, 'it passes through the scapular notch beneath this ligament'),
    ('nerve.long_thoracic', (1.325, 1.240), 'muscle.serratus_anterior', 4.0, 'it runs down on the outer surface of serratus anterior'),
    ('Thoracodorsal nerve.r#0', (1.262, 1.225), 'muscle.latissimus_dorsi', 4.0, 'it runs down on the inner surface of latissimus dorsi'),
    ('Radial nerve.r#0', (1.262, 1.222), 'humerus', 5.0, 'it runs in its groove on the back of the humerus'),
    ('Ulnar nerve.r#1', (1.112, 1.102), 'humerus', 6.5, 'it passes behind the medial epicondyle, in its groove'),
    ('Anterior interosseous nerve of forearm.r#0', (1.000, .945), 'lig.interosseous_membrane_forearm', 4.5, 'it runs down on the front of the interosseous membrane'),
    ('Ulnar nerve.r#1', (.850, .846), 'pisiform', 6.0, 'it passes on the outer side of the pisiform'),
]

OUT, IN, UP = (-1, 0, 0), (1, 0, 0), (0, 1, 0)
ROWS = [
    (('x', -.038), AHEAD, ['muscle.scalenus_medius', 'nerve.brachial_plexus_roots', 'muscle.scalenus_anterior'], 'the roots come out between scalenus medius and scalenus anterior'),
    (('x', -.056), UP, ['rib_1', 'nerve.inferior_trunk', 'nerve.middle_trunk', 'nerve.superior_trunk'], 'the three trunks lie one above the other on the first rib'),
    (('x', -.109), UP, ['scapula', 'Suprascapular nerve.r#0', 'lig.superior_transverse_scapular'], 'the suprascapular nerve passes beneath the superior transverse scapular ligament'),
    (('y', 1.345), OUT, ['nerve.ulnar', 'nerve.median', 'nerve.musculocutaneous'], 'below pectoralis minor: ulnar, median and musculocutaneous nerve from inside out'),
    (('y', 1.345), REAR, ['nerve.median', 'nerve.radial', 'nerve.axillary'], 'the radial and the axillary nerve lie behind'),
    (('z', -.037), UP, ['muscle.teres_major', 'Axillary nerve.r#0', 'muscle.teres_minor'], 'the axillary nerve leaves the armpit between teres major and teres minor'),
    (('y', 1.290), AHEAD, ['muscle.teres_major', 'Thoracodorsal nerve.r#0'], 'the thoracodorsal nerve runs down in front of teres major'),
    (('y', 1.225), REAR, ['muscle.biceps_brachii', 'nerve.musculocutaneous', 'muscle.brachialis'], 'the musculocutaneous nerve runs between biceps and brachialis'),
    (('y', 1.200), REAR, ['nerve.median', 'nerve.ulnar'], 'in the lower half of the arm the ulnar nerve goes to the back'),
    (('y', 1.145), OUT, ['muscle.brachialis', 'Radial nerve.r#0', 'muscle.brachioradialis'], 'the radial nerve comes forward between brachialis and brachioradialis'),
    (('y', 1.120), OUT, ['nerve.median', 'muscle.biceps_brachii', 'nerve.musculocutaneous'], 'in the bend of the elbow: median nerve, biceps tendon, lateral cutaneous nerve of the forearm'),
    (('y', .985), REAR, ['muscle.flexor_digitorum_superficialis', 'nerve.median', 'muscle.flexor_digitorum_profundus', 'Anterior interosseous nerve of forearm.r#0'], 'the median nerve runs between the two finger flexors, the anterior interosseous nerve behind both'),
    (('y', .970), REAR, ['nerve.median', 'Anterior interosseous nerve of forearm.r#0', 'lig.interosseous_membrane_forearm', 'Posterior interosseous nerve of forearm.r#0'], 'the membrane lies between the two interosseous nerves'),
    (('y', .940), REAR, ['Anterior interosseous nerve of forearm.r#0', 'lig.interosseous_membrane_forearm'], 'the anterior interosseous nerve stays in front of the membrane'),
    (('y', 1.000), REAR, ['muscle.brachioradialis', 'Superficial branch of radial nerve.r#0'], 'the superficial branch of the radial nerve runs beneath brachioradialis'),
    (('y', 1.045), AHEAD, ['muscle.pronator_teres', 'Superficial branch of radial nerve.r#0'], 'the superficial branch of the radial nerve runs down in front of pronator teres'),
    (('y', 1.020), AHEAD, ['muscle.pronator_teres', 'Superficial branch of radial nerve.r#0'], 'the superficial branch of the radial nerve runs down in front of pronator teres'),
    (('y', .970), AHEAD, ['muscle.extensor_digitorum', 'Posterior interosseous nerve of forearm.r#0', 'muscle.abductor_pollicis_longus'], 'the posterior interosseous nerve runs between the two layers of extensors'),
    (('y', .850), AHEAD, ['muscle.flexor_digitorum_profundus', 'Median nerve.r#1'], 'in the carpal tunnel the median nerve lies in front of the tendons'),
    (('y', .850), OUT, ['pisiform', 'Ulnar nerve.r#1', 'Median nerve.r#1'], 'the ulnar nerve passes between the pisiform and the carpal tunnel'),
]

# these courses were read off sections: a small error of reading must not show as a wave (planes.smooth, planes.BEND)
STIFF, BEND = 200, 25.0
# They lie on the ligaments and joint capsules, not in them. The digital nerves pass this one on its palm side; the ulnar nerve
# lies in the groove behind the medial epicondyle, so it passes the capsule of the elbow on its inner side, not behind it.
BANDS = {'deep_transverse_metacarpal': (0, .37, .93), ('Ulnar nerve.r#1', 'elbow_capsule'): (.94, 0, -.34)}
BENDS = [
    ('Suprascapular nerve.r#0', (-.1416, 1.3834, -.0561), 14, 60, 'it turns round the base of the spine of the scapula'),
    ('Anterior division of middle trunk of brachial plexus.r#0', (-.0906, 1.4106, -.0125), 14, 40, 'it finds its way between the clavicle and the first two ribs'),
    ('Anterior division of superior trunk of brachial plexus.r#0', (-.0906, 1.4106, -.0135), 14, 40, 'it finds its way between the clavicle and the first two ribs'),
]

EXCEPT = []
