"""Where the arm's vessels run, for tools/vessels/planes.py. The tables are those of routes_leg.py, where every one of them is
explained (ROUTES, DRAWN, THROUGH, ORDER, BESIDE, ROWS, BENDS, EXCEPT).

The relations: VTT pages 167 to 173; Y Hà Nội, "Mạch máu chi trên và mạch máu chi dưới" (testyhoc.vn), 1.1 to 1.6; Gray's 1918
through Wikipedia; TeachMeAnatomy; Elsevier's anatomy pages. The way points were read off cross sections of this model with its
bones, muscles, ligaments and nerves (level cuts at the heights given; below the clavicle also cuts from front to back, in the
hand frontal ones, in the fingers square to the bone: fingers.py)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fingers import lane  # noqa: E402

# points several lines share
ACROMIAL = (-.1125, 1.3935, .0035)                                # where the thoracoacromial artery divides, above pectoralis minor
SCAPULAR = (-.1335, 1.3300, -.0445)                               # where the subscapular artery divides
PROFUNDA = (-.2095, 1.2200, -.0485)                               # where the deep brachial artery divides, behind the humerus
FORK = (-.2215, 1.0770, -.0180)                                   # where the brachial artery divides, in front of brachialis
EPICONDYLE = (-.2440, 1.1080, -.0245)                             # radial collateral and radial recurrent artery meet
BEHIND = (-.2028, 1.0920, -.0425)                                 # superior ulnar collateral and posterior ulnar recurrent artery meet
INNER = (-.1985, 1.1195, -.0258)                                  # inferior ulnar collateral and anterior ulnar recurrent artery meet
INTEROSSEOUS = (-.2350, 1.0370, -.0262)                           # where the common interosseous artery divides
SUPINATOR = (-.2408, 1.0180, -.0330)                              # the recurrent interosseous artery leaves at supinator's lower border
ARCH = (-.2530, .8400, .0385)                                     # the ulnar artery turns into the superficial palmar arch
SPACE = (-.2845, .8340, .0275)                                    # the radial artery comes into the palm through the first space
INDEX = (-.2859, .8284, .0300)                                    # the radialis indicis leaves the princeps pollicis
THUMB = (-.3055, .8110, .0425)                                    # the princeps pollicis divides

ROUTES = {
    # ---------------------------------------------------------------- armpit
    # behind the middle of the clavicle on the first rib, behind pectoralis minor with the cords around it, then in front of
    # subscapularis, latissimus dorsi and teres major, coracobrachialis on its outer side
    'Axillary artery.r#0': {'way': [(-.0967, 1.4026, -.0053), (-.1034, 1.3983, -.0054), (-.1099, 1.3937, -.0055), (-.1163, 1.3889, -.0060), (-.1234, 1.3820, -.0074), (-.1291, 1.3741, -.0094)]},
    # it leaves above pectoralis minor and comes forward through the clavipectoral fascia; its pectoral branch runs down between
    # the two pectoral muscles
    'Thoraco-acromial artery.r#0': {'on': {'start': ('Axillary artery.r#0', (-.1120, 1.3922, -.0056))}, 'way': [
        'start', (-.1120, 1.3922, -.0056), (-.1130, 1.3932, -.0010), ACROMIAL, 'end']},
    'Pectoral branches of thoraco-acromial artery.r#0': {'on': {'start': ('Thoraco-acromial artery.r#0', ACROMIAL)}, 'way': [
        'start', ACROMIAL, (-.1165, 1.3840, .0085), (-.1185, 1.3770, .0130), (-.1190, 1.3700, .0215), (-.1175, 1.3580, .0315), (-.1170, 1.3500, .0350), (-.1180, 1.3400, .0385), (-.1200, 1.3300, .0425),
        (-.1220, 1.3150, .0475), (-.1230, 1.3000, .0510), (-.1245, 1.2870, .0535)]},
    # behind pectoralis minor, along its outer border to the side of the chest
    'Lateral thoracic artery.r#0': {'on': {'start': ('Axillary artery.r#0', (-.1300, 1.3725, -.0097))}, 'way': [
        'start', (-.1300, 1.3725, -.0097), (-.1285, 1.3700, -.0140), (-.1245, 1.3665, -.0135), (-.1200, 1.3620, -.0085), (-.1190, 1.3570, -.0010), (-.1165, 1.3520, .0060), (-.1160, 1.3460, .0120), (-.1170, 1.3400, .0170)]},
    # the largest branch: from the third part along the lower border of subscapularis; it divides into the circumflex scapular
    # artery, through the triangular space round the outer border of the scapula into infraspinatus' fossa, and the thoracodorsal
    # artery, down with its nerve to latissimus dorsi
    'Subscapular artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1415, 1.3520, -.0117))}, 'way': [
        'start', (-.1415, 1.3520, -.0117), (-.1395, 1.3480, -.0185), (-.1370, 1.3420, -.0270), (-.1345, 1.3360, -.0370), SCAPULAR, 'end']},
    'Circumflex scapular artery.r#0': {'on': {'start': ('Subscapular artery.r#0', SCAPULAR)}, 'way': [
        'start', SCAPULAR, (-.1365, 1.3290, -.0520), (-.1395, 1.3300, -.0600), (-.1380, 1.3325, -.0675), (-.1330, 1.3365, -.0695), (-.1300, 1.3420, -.0660), (-.1315, 1.3490, -.0597),
        (-.1360, 1.3560, -.0560), (-.1395, 1.3615, -.0533), (-.1405, 1.3640, -.0520), 'end']},
    'Thoracodorsal artery.r#0': {'on': {'start': ('Subscapular artery.r#0', SCAPULAR)}, 'way': [
        'start', SCAPULAR, (-.1335, 1.3213, -.0510), (-.1383, 1.3089, -.0557), (-.1402, 1.2956, -.0595), (-.1396, 1.2823, -.0640), (-.1377, 1.2708, -.0716), (-.1324, 1.2589, -.0764), (-.1250, 1.2472, -.0790), 'end']},
    # both round the surgical neck of the humerus: the anterior one behind coracobrachialis and the biceps' two heads, with a
    # branch up along the long head's tendon; the posterior one with the axillary nerve through the quadrangular space, beneath
    # deltoid; they meet on the outer side
    'Anterior circumflex humeral artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1440, 1.3450, -.0122)), 'end': ('Posterior circumflex humeral artery.r#0', (-.1950, 1.3560, -.0120))}, 'r': .0010, 'way': [
        'start', (-.1440, 1.3450, -.0122), (-.1475, 1.3445, -.0185), (-.1535, 1.3445, -.0232), (-.1610, 1.3460, -.0205), (-.1660, 1.3475, -.0155), (-.1730, 1.3490, -.0135), (-.1800, 1.3500, -.0135),
        (-.1950, 1.3560, -.0120), 'end']},
    'Anterior circumflex humeral artery.r#1': {'on': {'start': ('Anterior circumflex humeral artery.r#0', (-.1810, 1.3500, -.0130))}, 'way': [
        'start', (-.1810, 1.3500, -.0130), (-.1862, 1.3580, -.0140), (-.1862, 1.3680, -.0122), (-.1870, 1.3770, -.0118), (-.1868, 1.3840, -.0108), (-.1858, 1.3900, -.0093), (-.1855, 1.3920, -.0095), 'end']},
    'Posterior circumflex humeral artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1428, 1.3500, -.0118))}, 'way': [
        'start', (-.1428, 1.3500, -.0118), (-.1490, 1.3515, -.0215), (-.1520, 1.3490, -.0285), (-.1575, 1.3455, -.0345), (-.1640, 1.3425, -.0395), (-.1715, 1.3435, -.0435), (-.1795, 1.3500, -.0425),
        (-.1880, 1.3530, -.0400), (-.1950, 1.3545, -.0350), (-.1995, 1.3545, -.0265), (-.1985, 1.3555, -.0175), (-.1950, 1.3560, -.0120), 'end']},
    # ---------------------------------------------------------------- arm
    # on the inner side of the arm on the long and the medial head of triceps, then on brachialis, along the inner border of
    # biceps, the median nerve crossing it from the outer to the inner side; in the bend of the elbow between the biceps tendon
    # and the median nerve behind the bicipital aponeurosis; it divides level with the neck of the radius
    'Brachial artery.r#0': {'way': [
        (-.1636, 1.2900, -.0214), (-.1730, 1.2500, -.0288), (-.1775, 1.2300, -.0293), (-.1800, 1.2100, -.0233), (-.1836, 1.1900, -.0234), (-.1895, 1.1700, -.0194), (-.1955, 1.1500, -.0145),
        (-.2035, 1.1300, -.0130), (-.2120, 1.1100, -.0140), (-.2175, 1.1000, -.0145), (-.2185, 1.0900, -.0170), (-.2205, 1.0830, -.0178), FORK, 'end']},
    # from just below teres major back between the long and the medial head of triceps into the groove of the radial nerve;
    # behind the humerus it divides into the radial collateral artery, which goes on with the nerve through the lateral septum
    # to the front of the lateral epicondyle, and the middle collateral artery, down in the medial head to the back of it
    'Deep brachial artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1660, 1.2860, -.0216))}, 'way': [
        'start', (-.1660, 1.2860, -.0216), (-.1700, 1.2845, -.0300), (-.1760, 1.2800, -.0400), (-.1830, 1.2725, -.0468), (-.1905, 1.2630, -.0475), (-.1975, 1.2510, -.0480), (-.2030, 1.2400, -.0490), PROFUNDA, 'end']},
    'Radial collateral artery.r#0': {'on': {'start': ('Deep brachial artery.r#0', PROFUNDA), 'end': ('Radial artery.r#0', (-.2340, 1.0712, -.0148))}, 'way': [
        'start', PROFUNDA, (-.2150, 1.2130, -.0470), (-.2190, 1.2050, -.0445), (-.2215, 1.1950, -.0435), (-.2230, 1.1850, -.0430), (-.2252, 1.1750, -.0415), (-.2280, 1.1650, -.0397), (-.2303, 1.1550, -.0387),
        (-.2335, 1.1450, -.0378), (-.2368, 1.1350, -.0362), (-.2395, 1.1250, -.0340), (-.2420, 1.1160, -.0290), EPICONDYLE,
        # (and as the radial recurrent artery down in front of supinator, between brachioradialis and brachialis)
        (-.2455, 1.0980, -.0215), (-.2440, 1.0900, -.0205), (-.2435, 1.0790, -.0185), (-.2395, 1.0725, -.0160), (-.2340, 1.0712, -.0148), 'end']},
    'Middle collateral artery.r#0': {'on': {'start': ('Deep brachial artery.r#0', PROFUNDA)}, 'way': [
        'start', PROFUNDA, (-.2105, 1.2050, -.0500), (-.2150, 1.1800, -.0510), (-.2210, 1.1500, -.0520), (-.2283, 1.1178, -.0538), 'end']},
    # with the ulnar nerve through the medial septum to the back of the medial epicondyle, where it meets the posterior ulnar
    # recurrent artery, which comes up beside the nerve between the two heads of flexor carpi ulnaris
    'Superior ulnar collateral artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1742, 1.2450, -.0290))}, 'way': [
        'start', (-.1742, 1.2450, -.0290), (-.1765, 1.2380, -.0335), (-.1793, 1.2250, -.0362), (-.1805, 1.2150, -.0367), (-.1808, 1.2050, -.0372), (-.1810, 1.1950, -.0380), (-.1815, 1.1850, -.0390),
        (-.1825, 1.1600, -.0425), (-.1845, 1.1350, -.0453), (-.1890, 1.1250, -.0467), (-.1935, 1.1150, -.0477), (-.1990, 1.1050, -.0465), BEHIND, 'end']},
    '(Ulnar recurrent artery).r#0': {'on': {'start': ('Superior ulnar collateral artery.r#0', BEHIND), 'end': ('Ulnar artery.r#0', (-.2222, 1.0500, -.0195))}, 'way': [
        'start', BEHIND, (-.1998, 1.0800, -.0410), (-.1995, 1.0700, -.0390), (-.2003, 1.0600, -.0360), (-.2030, 1.0530, -.0310), (-.2100, 1.0490, -.0245), (-.2160, 1.0485, -.0205), (-.2222, 1.0500, -.0195), 'end']},
    # on the front of brachialis behind the median nerve to the inner side, where it meets the anterior ulnar recurrent artery in
    # front of the medial epicondyle (its branch to the back: DRAWN)
    'Inferior ulnar collateral artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1975, 1.1450, -.0137))}, 'way': [
        'start', (-.1975, 1.1450, -.0137), (-.1955, 1.1400, -.0165), (-.1935, 1.1340, -.0195), (-.1940, 1.1270, -.0228), INNER, 'end']},
    # ---------------------------------------------------------------- forearm
    # beneath brachioradialis on supinator, pronator teres, the flexors of thumb and fingers and the radius, the superficial
    # branch of the radial nerve on its outer side in the middle third; above the wrist only skin and fascia cover it
    'Radial artery.r#0': {'on': {'start': ('Brachial artery.r#0', FORK)}, 'way': [
        'start', FORK, (-.2280, 1.0735, -.0158), (-.2340, 1.0712, -.0148), (-.2375, 1.0690, -.0140), (-.2405, 1.0640, -.0108), (-.2428, 1.0600, -.0080), (-.2435, 1.0550, -.0075), (-.2445, 1.0500, -.0045),
        (-.2495, 1.0400, .0005), (-.2520, 1.0300, .0010), (-.2540, 1.0200, -.0010), (-.2570, 1.0100, -.0020)]},
    # obliquely down and inward behind pronator teres and flexor digitorum superficialis on brachialis and flexor digitorum
    # profundus; in the lower two thirds beneath flexor carpi ulnaris, the ulnar nerve on its inner side; in front of the
    # flexor retinaculum past the pisiform into the palm. Z-Anatomy runs it inside flexor digitorum profundus and through the
    # carpal tunnel
    'Ulnar artery.r#0': {'on': {'start': ('Brachial artery.r#0', FORK)}, 'way': [
        'start', FORK, (-.2195, 1.0690, -.0178), (-.2215, 1.0620, -.0185), (-.2225, 1.0550, -.0212), (-.2220, 1.0480, -.0185), (-.2185, 1.0400, -.0155), (-.2160, 1.0300, -.0145), (-.2145, 1.0200, -.0165),
        (-.2125, 1.0100, -.0190), (-.2150, 1.0000, -.0115), (-.2183, .9850, -.0075), (-.2220, .9700, -.0030), (-.2265, .9550, .0005), (-.2315, .9400, .0045), (-.2352, .9250, .0085), (-.2388, .9130, .0128),
        (-.2416, .9010, .0180), (-.2436, .8890, .0225), (-.2464, .8780, .0250), (-.2483, .8680, .0282), (-.2498, .8610, .0313), (-.2512, .8540, .0343), (-.2527, .8470, .0368), ARCH, 'end']},
    'Common interosseous artery.r#0': {'on': {'start': ('Ulnar artery.r#0', (-.2225, 1.0540, -.0212))}, 'way': [
        'start', (-.2225, 1.0540, -.0212), (-.2280, 1.0480, -.0225), (-.2330, 1.0410, -.0255), INTEROSSEOUS, 'end']},
    # up between supinator and anconeus to the middle collateral artery. Z-Anatomy lets it start in front of the membrane
    'Recurrent interosseous artery.r#0': {'on': {'end': ('built:posterior_interosseous_artery#0', SUPINATOR)}, 'way': [
        (-.2350, 1.0550, -.0425), (-.2375, 1.0480, -.0405), (-.2375, 1.0410, -.0395), (-.2385, 1.0340, -.0378), (-.2400, 1.0270, -.0345), SUPINATOR, 'end']},
    # ---------------------------------------------------------------- wrist and hand
    # the palmar carpal branches run across behind the flexor tendons; the ulnar artery's dorsal one round the ulna's side of the
    # carpus beneath flexor carpi ulnaris and the extensor tendons
    'Palmar carpal branch of radial artery.r#0': {'on': {'start': ('Radial artery.r#0', (-.2760, .8728, .0228)), 'end': ('Ulnar artery.r#0', (-.2483, .8680, .0282))}, 'way': [
        'start', (-.2760, .8728, .0228), (-.2720, .8690, .0240), (-.2660, .8670, .0252), (-.2600, .8665, .0258), (-.2545, .8665, .0252), (-.2505, .8675, .0262), (-.2483, .8680, .0282), 'end']},
    'Dorsal carpal branch of ulnar artery.r#0': {'on': {'end': ('Ulnar artery.r#0', (-.2498, .8610, .0313))}, 'way': [
        (-.2389, .8486, .0167), (-.2405, .8545, .0215), (-.2440, .8575, .0245), (-.2480, .8600, .0275), (-.2498, .8610, .0313), 'end']},
    # right behind the palmar aponeurosis, in front of the flexor tendons and the nerves, its lowest point level with the lower
    # border of the outstretched thumb; the radial artery's superficial palmar branch joins it out of the muscles of the thumb.
    # Z-Anatomy runs both behind the tendons
    'Superficial palmar arch.r#0': {'on': {'start': ('Ulnar artery.r#0', ARCH), 'end': ('Radial artery.r#0', (-.2815, .8680, .0240))}, 'way': [
        'start', ARCH, (-.2515, .8300, .0395), (-.2545, .8180, .0400), (-.2620, .8105, .0400), (-.2700, .8085, .0395), (-.2770, .8125, .0385), (-.2805, .8200, .0375), (-.2790, .8300, .0420), (-.2780, .8400, .0420),
        (-.2795, .8500, .0375), (-.2790, .8600, .0300), (-.2815, .8680, .0240), 'end']},
    'Common palmar digital arteries.r#1': {'on': {'start': ('Superficial palmar arch.r#0', (-.2735, .8098, .0392))}, 'way': [
        'start', (-.2735, .8098, .0392), (-.2775, .8040, .0400), (-.2805, .7960, .0410), (-.2826, .7880, .0425), (-.2833, .7815, .0432), 'end']},
    'Common palmar digital arteries.r#2': {'on': {'start': ('Superficial palmar arch.r#0', (-.2640, .8100, .0402))}, 'way': [
        'start', (-.2640, .8100, .0402), (-.2636, .8020, .0405), (-.2640, .7980, .0395), (-.2634, .7940, .0415), (-.2631, .7818, .0448), 'end']},
    'Common palmar digital arteries.r#3': {'on': {'start': ('Superficial palmar arch.r#0', (-.2560, .8155, .0402))}, 'way': [
        'start', (-.2560, .8155, .0402), (-.2525, .8080, .0410), (-.2500, .8000, .0425), (-.2488, .7920, .0428), (-.2466, .7850, .0460), 'end']},
    # the deep branch of the ulnar artery sinks between the muscles of the little finger with the nerve's deep branch; the arch
    # lies on the bases of the metacarpals and the interossei, behind the flexor tendons, a little above the superficial one; the
    # radial artery reaches it through the first space, between the heads of the first dorsal interosseous and of adductor pollicis
    'Deep palmar arch.r#0': {'on': {'start': ('Ulnar artery.r#0', (-.2529, .8425, .0378)), 'end': ('Radial artery.r#0', (-.2859, .8444, .0149))}, 'way': [
        'start', (-.2529, .8425, .0378), (-.2510, .8375, .0345), (-.2505, .8325, .0310), (-.2540, .8285, .0283), (-.2560, .8277, .0275), (-.2600, .8265, .0262), (-.2665, .8262, .0275), (-.2725, .8270, .0297),
        (-.2785, .8290, .0318), SPACE, (-.2863, .8355, .0229), (-.2876, .8390, .0184), (-.2859, .8444, .0149), 'end']},
    # one in each of the last three spaces, on the interossei, to the common palmar digital arteries near the base joints of the
    # fingers
    'Palmar metacarpal arteries.r#0': {'on': {'start': ('Common palmar digital arteries.r#3', (-.2488, .7920, .0428)), 'end': ('Deep palmar arch.r#0', (-.2540, .8285, .0283))}, 'way': [
        'start', (-.2488, .7920, .0428), (-.2492, .7985, .0370), (-.2497, .8050, .0310), (-.2505, .8120, .0275), (-.2520, .8200, .0262), (-.2540, .8285, .0283), 'end']},
    'Palmar metacarpal arteries.r#1': {'on': {'start': ('Common palmar digital arteries.r#2', (-.2634, .7940, .0415)), 'end': ('Deep palmar arch.r#0', (-.2630, .8262, .0268))}, 'way': [
        'start', (-.2634, .7940, .0415), (-.2630, .8000, .0340), (-.2627, .8060, .0270), (-.2626, .8120, .0235), (-.2626, .8200, .0238), (-.2630, .8262, .0268), 'end']},
    'Palmar metacarpal arteries.r#2': {'on': {'start': ('Common palmar digital arteries.r#1', (-.2815, .7930, .0415)), 'end': ('Deep palmar arch.r#0', (-.2740, .8275, .0300))}, 'way': [
        'start', (-.2815, .7930, .0415), (-.2800, .7990, .0360), (-.2788, .8050, .0300), (-.2775, .8120, .0268), (-.2757, .8200, .0275), (-.2740, .8275, .0300), 'end']},
    # from the radial artery as it comes into the palm, between the first dorsal interosseous and adductor pollicis along the
    # thumb's metacarpal; near the thumb's base joint it divides, its outer branch passing behind the tendon of flexor pollicis
    # longus; the radialis indicis leaves it at its beginning for the outer side of the index finger
    'Palmar metacarpal arteries.r#3': {'on': {'start': ('Proper palmar digital arteries.r#1', INDEX), 'end': ('Deep palmar arch.r#0', SPACE)}, 'way': ['start', INDEX, (-.2852, .8312, .0288), SPACE, 'end']},
    'Proper palmar digital arteries.r#1': {'on': {'start': ('Palmar metacarpal arteries.r#3', INDEX)}, 'way': [
        'start', INDEX, (-.2921, .8275, .0321), (-.2973, .8246, .0327), (-.3012, .8206, .0347), (-.3036, .8162, .0380), THUMB, *lane(1, 'ulnar', 'artery', 1), 'end']},
    'Proper palmar digital arteries.r#0': {'on': {'start': ('Proper palmar digital arteries.r#1', THUMB)}, 'way': [
        'start', THUMB, (-.3105, .8050, .0497), (-.3160, .8000, .0560), *lane(1, 'radial', 'artery', 3), 'end']},
    'Common palmar digital arteries.r#0': {'on': {'start': ('Proper palmar digital arteries.r#1', INDEX)}, 'way': [
        'start', INDEX, (-.2871, .8226, .0293), (-.2880, .8167, .0300), (-.2888, .8116, .0329), (-.2900, .8060, .0375), (-.2924, .7981, .0422), (-.2945, .7926, .0429)]},
    # the second one leaves the dorsal carpal arch between the insertions of the two radial extensors
    'Dorsal metacarpal arteries.r#2': {'on': {'start': ('Dorsal carpal anastomosis.r#0', (-.2785, .8450, .0132))}, 'way': [
        'start', (-.2785, .8450, .0132), (-.2788, .8400, .0128), (-.2788, .8350, .0118), (-.2778, .8300, .0140), (-.2765, .8260, .0150), (-.2757, .8200, .0160)]},
    # from the radial artery just before it dives, on the first dorsal interosseous; it divides for the facing sides of thumb and
    # index finger
    'Dorsal digital arteries of hand.r#7': {'way': [
        'start', *lane(2, 'radial', 'dorsal artery', 0, 4)[::-1], (-.2994, .7843, .0287), (-.2973, .7893, .0263), (-.2946, .7944, .0245), (-.2931, .7997, .0222), (-.2939, .8050, .0197), (-.2956, .8107, .0192),
        (-.2990, .8153, .0207), (-.3026, .8172, .0249), (-.3047, .8176, .0305), (-.3070, .8140, .0370), *lane(1, 'ulnar', 'dorsal artery', 0, 4), 'end']},
}

# The fingers (fingers.py): the palmar arteries behind their nerves to the finger tip, the dorsal ones to the middle joint of
# the finger (Elsevier's and Radiopaedia's pages on the dorsal digital arteries).
# object -> line -> the finger (1 = thumb) and the side of it that the line runs along
FINGERS = {
    'Proper palmar digital arteries.r': ('artery', 0, None, {2: (2, 'radial'), 3: (2, 'ulnar'), 4: (3, 'ulnar'), 5: (4, 'ulnar'), 7: (3, 'radial'), 8: (4, 'radial'), 9: (5, 'radial')}),
    'Dorsal digital arteries of hand.r': ('dorsal artery', 0, 4, {0: (5, 'ulnar'), 1: (5, 'radial'), 2: (4, 'radial'), 3: (3, 'radial'), 4: (3, 'ulnar'), 5: (2, 'ulnar'), 6: (4, 'ulnar')}),
}
for obj, (what, first, last, lines) in FINGERS.items():
    for k, (digit, side) in lines.items():
        ROUTES[f'{obj}#{k}'] = {'way': lane(digit, side, what, first, last) + ['end']}
# (the one for the inner side of the little finger comes from the arch itself)
ROUTES['Proper palmar digital arteries.r#6'] = {'on': {'start': ('Superficial palmar arch.r#0', (-.2518, .8270, .0396))}, 'way': [
    'start', (-.2518, .8270, .0396), (-.2470, .8200, .0412), (-.2425, .8110, .0428), (-.2385, .8020, .0440), *lane(5, 'ulnar', 'artery', 1), 'end']}

DRAWN = {
    # the first branch, small: forward and inward along the upper border of pectoralis minor to the first spaces between the ribs
    'built:superior_thoracic_artery': {'r': (.0010, .0006), 'lines': [[
        (-.0960, 1.4030, -.0053), (-.0905, 1.4045, -.0045), (-.0860, 1.4040, -.0035), (-.0815, 1.4020, .0005), (-.0775, 1.3990, .0070), (-.0740, 1.3950, .0130), (-.0705, 1.3910, .0190)]]},
    # the other three branches of the thoracoacromial artery: along the clavicle to the sternoclavicular joint and subclavius;
    # over the coracoid process beneath deltoid to the acromion; down with the cephalic vein between deltoid and pectoralis major
    'built:clavicular_branch': {'r': (.0008, .0005), 'lines': [[
        ACROMIAL, (-.1060, 1.3990, .0045), (-.0980, 1.4040, .0045), (-.0880, 1.4045, .0105), (-.0750, 1.3945, .0240), (-.0650, 1.3935, .0310), (-.0550, 1.3950, .0400), (-.0320, 1.3955, .0395), (-.0295, 1.3970, .0400)]]},
    'built:acromial_branch': {'r': (.0010, .0005), 'lines': [[
        ACROMIAL, (-.1160, 1.3945, -.0005), (-.1220, 1.3945, -.0065), (-.1265, 1.3985, -.0080), (-.1300, 1.4020, -.0085), (-.1340, 1.4030, -.0100), (-.1378, 1.4040, -.0112), (-.1428, 1.4063, -.0145),
        (-.1478, 1.4089, -.0179), (-.1529, 1.4115, -.0213), (-.1579, 1.4140, -.0235), (-.1605, 1.4165, -.0225), (-.1630, 1.4190, -.0262), (-.1650, 1.4185, -.0305)]]},
    'built:deltoid_branch': {'r': (.0010, .0005), 'lines': [[
        ACROMIAL, (-.1180, 1.3915, .0058), (-.1300, 1.3868, .0068), (-.1378, 1.3840, .0090), (-.1445, 1.3780, .0125), (-.1525, 1.3720, .0135), (-.1605, 1.3650, .0125), (-.1675, 1.3580, .0105), (-.1735, 1.3500, .0085), (-.1800, 1.3400, .0040), (-.1860, 1.3300, -.0025)]]},
    # up between the long and the lateral head of triceps to the posterior circumflex humeral artery
    'built:deltoid_branch_of_deep_brachial_artery': {'r': (.0008, .0006), 'lines': [[
        (-.1760, 1.2800, -.0400), (-.1780, 1.2950, -.0450), (-.1790, 1.3150, -.0450), (-.1790, 1.3350, -.0430), (-.1760, 1.3465, -.0424)]]},
    # through the medial septum behind the humerus: beneath triceps to the middle collateral artery, an arch above the olecranon
    # fossa, and down behind the medial epicondyle to the superior ulnar collateral artery
    'built:posterior_branches_of_inferior_ulnar_collateral_artery': {'r': (.0008, .0006), 'lines': [
        [(-.1940, 1.1290, -.0220), (-.1922, 1.1295, -.0285), (-.1925, 1.1300, -.0370), (-.1985, 1.1300, -.0445), (-.2080, 1.1300, -.0478), (-.2170, 1.1300, -.0505), (-.2245, 1.1300, -.0528)],
        [(-.1925, 1.1300, -.0370), (-.1905, 1.1250, -.0415), (-.1890, 1.1180, -.0478)]]},
    # from the start of the ulnar artery up between brachialis and pronator teres to the inferior ulnar collateral artery
    'built:anterior_ulnar_recurrent_artery': {'r': (.0009, .0006), 'lines': [[
        (-.2215, 1.0620, -.0185), (-.2170, 1.0660, -.0195), (-.2125, 1.0740, -.0195), (-.2090, 1.0850, -.0192), (-.2095, 1.0980, -.0195), (-.2080, 1.1050, -.0200), (-.2050, 1.1110, -.0220), INNER]]},
    # on the front of the interosseous membrane with its nerve between flexor digitorum profundus and flexor pollicis longus;
    # behind pronator quadratus one branch goes on to the front of the wrist, the other through the membrane to the arch at its back
    'built:anterior_interosseous_artery': {'r': (.0010, .0006), 'lines': [
        [INTEROSSEOUS, (-.2350, 1.0340, -.0243), (-.2360, 1.0270, -.0245), (-.2383, 1.0180, -.0213), (-.2394, 1.0050, -.0175), (-.2416, .9850, -.0125), (-.2428, .9700, -.0093), (-.2438, .9550, -.0064),
         (-.2448, .9400, -.0025), (-.2458, .9300, .0004), (-.2468, .9200, .0040), (-.2485, .9050, .0085), (-.2505, .8900, .0140), (-.2535, .8780, .0190), (-.2560, .8680, .0245)],
        [(-.2468, .9200, .0040), (-.2474, .9150, .0010), (-.2485, .9050, -.0012), (-.2500, .8950, -.0010), (-.2520, .8800, .0010), (-.2550, .8650, .0060), (-.2575, .8580, .0095), (-.2600, .8500, .0100),
         (-.2640, .8420, .0090)]]},
    # backward over the upper border of the membrane, beneath supinator, then between the two layers of the extensors down to the
    # other one's branch at the back of the wrist
    'built:posterior_interosseous_artery': {'r': (.0010, .0006), 'lines': [[
        INTEROSSEOUS, (-.2372, 1.0330, -.0290), (-.2405, 1.0270, -.0290), (-.2418, 1.0200, -.0300), SUPINATOR, (-.2415, 1.0050, -.0315), (-.2432, .9850, -.0295), (-.2432, .9700, -.0275), (-.2432, .9550, -.0245),
        (-.2435, .9400, -.0190), (-.2440, .9250, -.0130), (-.2455, .9120, -.0070), (-.2475, .9000, -.0035), (-.2500, .8950, -.0010)]]},
    # straight back between the heads of the second to fourth dorsal interosseous to the dorsal metacarpal arteries
    'built:perforating_branches_of_deep_palmar_arch': {'r': .0005, 'lines': [
        [(-.2725, .8270, .0297), (-.2735, .8265, .0230), (-.2745, .8260, .0140)],
        [(-.2625, .8262, .0268), (-.2625, .8260, .0200), (-.2628, .8255, .0125)],
        [(-.2540, .8285, .0283), (-.2525, .8280, .0215), (-.2510, .8270, .0140)]]},
}

THROUGH = {
    'built:acromial_branch': ('deltoid',),
    # the deep brachial artery and its branches run between and inside the heads of triceps, one body in this model
    'Deep brachial artery.r': ('triceps_brachii',),
    'built:deltoid_branch_of_deep_brachial_artery': ('triceps_brachii',),
    'Middle collateral artery.r': ('triceps_brachii', 'anconeus'),
    'Radial collateral artery.r': (('triceps_brachii', 1.230, 1.150),),
    # (profundus reaches through the interosseous membrane in this model, so in front of the membrane is inside the muscle)
    'built:anterior_interosseous_artery': (('flexor_digitorum_profundus', 1.040, .925), ('flexor_pollicis_longus', 1.040, .925), ('pronator_quadratus', .945, .860)),
    'built:posterior_interosseous_artery': (('supinator', 1.040, 1.015),),
    'built:posterior_branches_of_inferior_ulnar_collateral_artery': ('triceps_brachii',),
    # out of the muscles of the thumb's ball
    'Superficial palmar arch.r#0': (('abductor_pollicis_brevis', .880, .820), ('flexor_pollicis_brevis', .880, .820), ('opponens_pollicis', .880, .820)),
    # between the heads of the first dorsal interosseous and of adductor pollicis; its ulnar end through the muscles of the little finger
    'Deep palmar arch.r#0': ('adductor_pollicis', 'dorsal_interossei_hand', 'opponens_digiti_minimi', 'flexor_digiti_minimi_brevis_hand'),
    'Palmar metacarpal arteries.r#3': ('adductor_pollicis', 'dorsal_interossei_hand'),
    'Proper palmar digital arteries.r#0': (('flexor_pollicis_longus', .812, .790),),
    'built:perforating_branches_of_deep_palmar_arch': ('dorsal_interossei_hand', 'palmar_interossei'),
}

PALM, BACK = (0, .37, .93), (0, -.37, -.93)
EXTENSORS = ['extensor_digitorum', 'extensor_indicis', 'extensor_digiti_minimi', 'extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'extensor_carpi_ulnaris', 'extensor_pollicis_longus']
FLEXORS = ['flexor_digitorum_superficialis', 'flexor_digitorum_profundus', 'lumbricals_hand', 'flexor_pollicis_longus']

ORDER = {
    # the back of the hand: on the bones and the dorsal interossei, beneath the tendons
    'Dorsal carpal anastomosis.r': {'skin': BACK, 'under': EXTENSORS},
    'Dorsal metacarpal arteries.r': {'skin': BACK, 'over': ['dorsal_interossei_hand'], 'under': EXTENSORS},
    # the palm: the deep arch's branches on the interossei, beneath the tendons and adductor pollicis
    'Palmar metacarpal arteries.r#0': {'skin': PALM, 'over': ['dorsal_interossei_hand', 'palmar_interossei'], 'under': FLEXORS, 'y': (.795, .835)},
    'Palmar metacarpal arteries.r#1': {'skin': PALM, 'over': ['dorsal_interossei_hand', 'palmar_interossei'], 'under': FLEXORS + ['adductor_pollicis'], 'y': (.795, .835)},
    'Palmar metacarpal arteries.r#2': {'skin': PALM, 'over': ['dorsal_interossei_hand', 'palmar_interossei'], 'under': FLEXORS + ['adductor_pollicis'], 'y': (.795, .835)},
}

# these courses were read off sections: a small error of reading must not show as a wave (planes.smooth, planes.BEND)
STIFF, BEND = 120, 30.0

BESIDE = []
ROWS = []
BENDS = []
EXCEPT = []
