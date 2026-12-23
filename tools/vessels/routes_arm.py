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
RECURRENT = (-.2174, 1.0607, -.0217)                              # where the ulnar recurrent artery divides
INNER = (-.1985, 1.1195, -.0258)                                  # inferior ulnar collateral and anterior ulnar recurrent artery meet
INTEROSSEOUS = (-.2350, 1.0370, -.0262)                           # where the common interosseous artery divides
SUPINATOR = (-.2408, 1.0180, -.0330)                              # the recurrent interosseous artery leaves at supinator's lower border
ARCH = (-.2530, .8400, .0385)                                     # the ulnar artery turns into the superficial palmar arch
SPACE = (-.2845, .8340, .0275)                                    # the radial artery comes into the palm through the first space
THUMB = (-.2877, .8325, .0280)                                    # and the deep venous arch goes out through it as the radial veins
INDEX = (-.2832, .8322, .0290)                                    # the radialis indicis leaves the radial artery as this comes into the palm
BALL = (-.2859, .8284, .0300)                                     # the princeps pollicis turns into the ball of the thumb
THUMB = (-.3055, .8110, .0425)                                    # the princeps pollicis divides
SNUFFBOX = (-.2859, .8444, .0149)                                 # the radial artery between the tendons behind the thumb
VEINS = (-.1545, 1.2900, -.0140)                                  # basilic and brachial veins become the axillary vein, level with teres major's lower border
ELBOW = (-.2302, 1.0650, -.0150)                                  # radial and ulnar veins become the brachial veins, just below the place where the radial artery crosses behind them
RADIAL_END = (-.2880, .8330, .0125)                               # the outer end of the venous network of the hand: here the cephalic vein begins,
ULNAR_END = (-.2385, .8420, .0125)                                # and the basilic vein at the inner end
WEB2, WEB3, WEB4 = (-.2822, .7799, .0237), (-.2641, .7742, .0275), (-.2446, .7782, .0335)       # the dorsal veins of two fingers meet behind the knuckles
BASE2, BASE3, BASE4 = (-.2835, .7747, .0428), (-.2647, .7705, .0406), (-.2463, .7789, .0495)    # and the palmar ones in front of them

ROUTES = {
    # ---------------------------------------------------------------- armpit
    # behind the middle of the clavicle on the first rib, behind pectoralis minor with the cords around it, then in front of
    # subscapularis, latissimus dorsi and teres major, coracobrachialis on its outer side
    'Axillary artery.r#0': {'way': [(-.0967, 1.4026, -.0053), (-.1034, 1.3983, -.0054), (-.1099, 1.3937, -.0055), (-.1163, 1.3889, -.0060), (-.1234, 1.3820, -.0074), (-.1291, 1.3741, -.0094)]},
    # it leaves behind the upper edge of pectoralis minor (the second part of the axillary artery), turns forward round that edge
    # and comes through the clavipectoral fascia; its pectoral branch runs down between the two pectoral muscles
    'Thoraco-acromial artery.r#0': {'on': {'start': ('Axillary artery.r#0', (-.1200, 1.3851, -.0070))}, 'way': [
        'start', (-.1200, 1.3851, -.0070), (-.1165, 1.3885, -.0030), (-.1140, 1.3918, .0008), ACROMIAL, 'end']},
    'Pectoral branches of thoraco-acromial artery.r#0': {'on': {'start': ('Thoraco-acromial artery.r#0', ACROMIAL)}, 'way': [
        'start', ACROMIAL, (-.1165, 1.3840, .0085), (-.1185, 1.3770, .0130), (-.1190, 1.3700, .0215), (-.1175, 1.3580, .0315), (-.1170, 1.3500, .0350), (-.1180, 1.3400, .0385), (-.1200, 1.3300, .0425),
        (-.1220, 1.3150, .0475), (-.1230, 1.3000, .0510), (-.1245, 1.2870, .0535)]},
    # behind pectoralis minor, along its outer border to the side of the chest
    'Lateral thoracic artery.r#0': {'on': {'start': ('Axillary artery.r#0', (-.1289, 1.3750, -.0095))}, 'way': [
        'start', (-.1289, 1.3750, -.0095), (-.1282, 1.3710, -.0138), (-.1245, 1.3665, -.0135), (-.1200, 1.3620, -.0085), (-.1190, 1.3570, -.0010), (-.1165, 1.3520, .0060), (-.1160, 1.3460, .0120), (-.1170, 1.3400, .0170)]},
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
        (-.1875, 1.3528, -.0122), (-.1950, 1.3560, -.0120), 'end']},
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
    # (it leaves the ulnar artery just below the elbow, in front of flexor digitorum profundus and behind superficialis, and soon
    # gives off its anterior branch: RECURRENT, DRAWN)
    '(Ulnar recurrent artery).r#0': {'on': {'start': ('Superior ulnar collateral artery.r#0', BEHIND), 'end': ('Ulnar artery.r#0', (-.2205, 1.0622, -.0186))}, 'way': [
        'start', BEHIND, (-.1998, 1.0800, -.0410), (-.1997, 1.0700, -.0387), (-.2010, 1.0620, -.0353), (-.2055, 1.0580, -.0322), (-.2108, 1.0578, -.0288), (-.2145, 1.0590, -.0250), RECURRENT, (-.2205, 1.0622, -.0186), 'end']},
    # on the front of brachialis behind the median nerve to the inner side, where it meets the anterior ulnar recurrent artery in
    # front of the medial epicondyle (its branch to the back: DRAWN)
    'Inferior ulnar collateral artery.r#0': {'on': {'start': ('Brachial artery.r#0', (-.1975, 1.1450, -.0137))}, 'way': [
        'start', (-.1975, 1.1450, -.0137), (-.1955, 1.1400, -.0165), (-.1935, 1.1340, -.0195), (-.1940, 1.1270, -.0228), INNER, 'end']},
    # ---------------------------------------------------------------- forearm
    # beneath brachioradialis on supinator, pronator teres, the flexors of thumb and fingers and the radius, the superficial
    # branch of the radial nerve on its outer side in the middle third; above the wrist only skin and fascia cover it
    'Radial artery.r#0': {'on': {'start': ('Brachial artery.r#0', FORK)}, 'way': [
        'start', FORK, (-.2250, 1.0748, -.0178), (-.2280, 1.0735, -.0170), (-.2340, 1.0712, -.0158), (-.2375, 1.0690, -.0142), (-.2405, 1.0640, -.0112), (-.2420, 1.0600, -.0095), (-.2432, 1.0540, -.0076), (-.2448, 1.0480, -.0050),
        (-.2470, 1.0420, -.0024), (-.2493, 1.0360, -.0005), (-.2513, 1.0300, .0003), (-.2542, 1.0200, -.0003), (-.2570, 1.0100, -.0018)]},
    # obliquely down and inward behind pronator teres and flexor digitorum superficialis on brachialis and flexor digitorum
    # profundus; in the lower two thirds beneath flexor carpi ulnaris, the ulnar nerve on its inner side; in front of the
    # flexor retinaculum past the pisiform into the palm. Z-Anatomy runs it inside flexor digitorum profundus and through the
    # carpal tunnel
    'Ulnar artery.r#0': {'on': {'start': ('Brachial artery.r#0', FORK)}, 'way': [
        'start', FORK, (-.2195, 1.0690, -.0178), (-.2215, 1.0620, -.0185), (-.2225, 1.0550, -.0212), (-.2220, 1.0480, -.0185), (-.2185, 1.0400, -.0155), (-.2162, 1.0300, -.0148), (-.2145, 1.0200, -.0148),
        (-.2135, 1.0100, -.0141), (-.2143, 1.0000, -.0119), (-.2177, .9850, -.0077), (-.2220, .9700, -.0030), (-.2265, .9550, .0005), (-.2315, .9400, .0045), (-.2352, .9250, .0085), (-.2388, .9130, .0128),
        (-.2416, .9010, .0180), (-.2436, .8890, .0225), (-.2464, .8780, .0250), (-.2483, .8680, .0282), (-.2498, .8610, .0313), (-.2512, .8540, .0343), (-.2527, .8470, .0368), ARCH, 'end']},
    'Common interosseous artery.r#0': {'on': {'start': ('Ulnar artery.r#0', (-.2225, 1.0540, -.0212))}, 'way': [
        'start', (-.2220, 1.0532, -.0216), (-.2234, 1.0515, -.0232), (-.2272, 1.0480, -.0236), (-.2330, 1.0410, -.0255), INTEROSSEOUS, 'end']},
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
    'Palmar metacarpal arteries.r#2': {'on': {'start': ('Common palmar digital arteries.r#1', (-.2806, .7960, .0411)), 'end': ('Deep palmar arch.r#0', (-.2740, .8275, .0300))}, 'way': [
        'start', (-.2806, .7960, .0411), (-.2796, .7973, .0394), (-.2797, .7995, .0358), (-.2788, .8050, .0300), (-.2775, .8120, .0268), (-.2757, .8200, .0275), (-.2740, .8275, .0300), 'end']},
    # from the radial artery as it comes into the palm, between the first dorsal interosseous and adductor pollicis along the
    # thumb's metacarpal; near the thumb's base joint it divides, its outer branch passing behind the tendon of flexor pollicis
    # longus; the radialis indicis leaves the radial artery close beside it for the outer side of the index finger
    'Palmar metacarpal arteries.r#3': {'on': {'start': ('Proper palmar digital arteries.r#1', BALL), 'end': ('Deep palmar arch.r#0', SPACE)}, 'way': ['start', BALL, (-.2852, .8312, .0288), SPACE, 'end']},
    'Proper palmar digital arteries.r#1': {'on': {'start': ('Palmar metacarpal arteries.r#3', BALL)}, 'way': [
        'start', BALL, (-.2921, .8275, .0321), (-.2973, .8246, .0327), (-.3012, .8206, .0347), (-.3036, .8162, .0380), THUMB, *lane(1, 'ulnar', 'artery', 1), 'end']},
    'Proper palmar digital arteries.r#0': {'on': {'start': ('Proper palmar digital arteries.r#1', THUMB)}, 'way': [
        'start', THUMB, (-.3105, .8050, .0497), (-.3160, .8000, .0560), *lane(1, 'radial', 'artery', 3), 'end']},
    'Common palmar digital arteries.r#0': {'on': {'start': ('Deep palmar arch.r#0', INDEX)}, 'way': [
        'start', INDEX, (-.2838, .8285, .0290), (-.2858, .8240, .0290), (-.2880, .8167, .0300), (-.2888, .8116, .0329), (-.2900, .8060, .0375), (-.2924, .7981, .0422), (-.2945, .7926, .0429)]},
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

def beside(*arteries, **more):
    """A stretch of a deep vein: along these arteries, each (line, from, to) in the direction the vein is drawn (planes.beside())."""
    return {'beside': list(arteries), **more}


BRACHIAL, RADIAL, ULNAR = 'Brachial artery.r#0', 'Radial artery.r#0', 'Ulnar artery.r#0'
SUPERFICIAL, DEEP = 'Superficial palmar arch.r#0', 'Deep palmar arch.r#0'
ROUTES.update({
    # ---------------------------------------------------------------- deep veins
    # on the inner side of the artery, the ulnar nerve and the medial cutaneous nerve of the forearm between the two; beneath the
    # clavicle in front of it and below it, over the outer border of the first rib, where it becomes the subclavian vein
    'Axillary vein.r#0': {'way': [
        'start', VEINS, (-.1500, 1.3000, -.0132), (-.1455, 1.3100, -.0118), (-.1395, 1.3250, -.0085), (-.1330, 1.3450, -.0030), (-.1270, 1.3570, -.0012), (-.1210, 1.3680, -.0020), (-.1145, 1.3780, -.0035),
        (-.1090, 1.3850, -.0005), (-.1050, 1.3888, .0025), (-.0970, 1.3950, .0032), (-.0900, 1.4000, .0035), (-.0840, 1.4030, .0020), (-.0800, 1.4055, .0018), 'end']},
    'Lateral thoracic vein.r#0': {'on': {'end': ('Axillary vein.r#0', (-.1210, 1.3680, -.0020))}, 'way': [
        'start', beside(('Lateral thoracic artery.r#0', (-.1270, 1.1900, .0600), (-.1190, 1.3570, -.0010))), (-.1200, 1.3620, -.0010), 'end']},
    'Subscapular vein.r#0': {'on': {'end': ('Axillary vein.r#0', (-.1330, 1.3450, -.0030))}, 'way': [
        'start', beside(('Subscapular artery.r#0', SCAPULAR, (-.1390, 1.3470, -.0200))), (-.1345, 1.3470, -.0110), 'end']},
    'Subscapular vein.r#1': {'on': {'end': ('Subscapular vein.r#0', SCAPULAR)}, 'way': ['start', beside(('Thoracodorsal artery.r#0', (-.1250, 1.2472, -.0790), (-.1335, 1.3260, -.0480))), 'end']},
    'Circumflex scapular vein.r#0': {'on': {'end': ('Subscapular vein.r#0', SCAPULAR)}, 'way': ['start', beside(('Circumflex scapular artery.r#0', (-.1405, 1.3640, -.0520), (-.1350, 1.3292, -.0480))), 'end']},
    'Anterior circumflex humeral vein.r#0': {'on': {'end': ('Axillary vein.r#0', (-.1360, 1.3360, -.0055))}, 'way': [
        'start', beside(('Anterior circumflex humeral artery.r#0', (-.1950, 1.3560, -.0120), (-.1475, 1.3445, -.0185))), (-.1445, 1.3405, -.0172), (-.1410, 1.3380, -.0140), 'end']},
    'Anterior circumflex humeral vein.r#1': {'on': {'end': ('Anterior circumflex humeral vein.r#0', (-.1870, 1.3509, -.0141))}, 'way': [
        'start', beside(('Anterior circumflex humeral artery.r#1', (-.1855, 1.3920, -.0095), (-.1862, 1.3580, -.0140))), (-.1876, 1.3530, -.0143), 'end']},
    'Posterior circumflex humeral vein.r#0': {'on': {'end': ('Axillary vein.r#0', (-.1395, 1.3250, -.0085))}, 'way': [
        'start', beside(('Posterior circumflex humeral artery.r#0', (-.1985, 1.3555, -.0175), (-.1610, 1.3465, -.0375))), (-.1510, 1.3380, -.0275), (-.1455, 1.3315, -.0205), (-.1420, 1.3280, -.0160), 'end']},
    # over the start of the radial artery, then beside the artery to above the middle of the arm; there over the median nerve
    # between biceps and the basilic vein to the inner side, and in front of latissimus dorsi, the ulnar nerve between it and the
    # artery, to the basilic vein, level with the lower border of teres major
    'Brachial veins.r#0': {'on': {'end': ('Axillary vein.r#0', VEINS)}, 'way': [
        'start', ELBOW, (-.2300, 1.0685, -.0130), (-.2293, 1.0720, -.0120), (-.2278, 1.0760, -.0124), (-.2262, 1.0800, -.0134), beside((BRACHIAL, (-.2195, 1.0890, -.0174), (-.1810, 1.2050, -.0245))),
        (-.1757, 1.2150, -.0205), (-.1733, 1.2230, -.0213), (-.1712, 1.2310, -.0213), (-.1688, 1.2400, -.0200), (-.1650, 1.2480, -.0200), (-.1636, 1.2580, -.0190), (-.1624, 1.2660, -.0178),
        (-.1600, 1.2750, -.0176), 'end']},
    'Radial veins.r#0': {'on': {'end': ('Brachial veins.r#0', ELBOW)}, 'way': [
        # (through the first space on the outer side of the artery, where the space is widest)
        'start', THUMB, (-.2882, .8345, .0240), (-.2886, .8365, .0212), (-.2886, .8390, .0200),
        beside((DEEP, (-.2876, .8405, .0178), SNUFFBOX), (RADIAL, SNUFFBOX, (-.2405, 1.0560, -.0090))), (-.2335, 1.0625, -.0138), 'end']},
    'Ulnar veins.r#0': {'on': {'end': ('Brachial veins.r#0', ELBOW)}, 'way': [
        'start', beside((ULNAR, ARCH, (-.2221, 1.0560, -.0199)), side=[((1.068, 1.045), (-1, 0, 0))]), (-.2282, 1.0610, -.0172), 'end']},
    'Superficial venous palmar arch.r#0': {'on': {'start': ('Ulnar veins.r#0', ARCH), 'end': ('Radial veins.r#0', (-.2800, .8710, .0215))}, 'way': [
        'start', beside((SUPERFICIAL, (-.2517, .8330, .0392), (-.2805, .8640, .0265))), 'end']},
    'Deep venous palmar arch.r#0': {'on': {'start': ('Ulnar veins.r#0', (-.2526, .8460, .0370)), 'end': ('Radial veins.r#0', THUMB)}, 'way': [
        'start', beside((DEEP, (-.2515, .8390, .0355), (-.2775, .8287, .0320))), (-.2826, .8272, .0318), (-.2856, .8281, .0322), (-.2874, .8300, .0306), 'end']},
    # the veins of two neighbouring fingers meet between their bases; from there one stem each beside the common palmar digital
    # arteries to the superficial arch, and one each for the outer sides of thumb, index and little finger
    'Palmar digital veins.r#0': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2805, .8180, .0385))}, 'way': [
        'start', *lane(1, 'ulnar', 'vein')[::-1], (-.3035, .8140, .0450), (-.2960, .8140, .0440), (-.2890, .8150, .0425), 'end']},
    'Palmar digital veins.r#2': {'on': {'end': ('Palmar digital veins.r#0', (-.3035, .8140, .0450))}, 'way': ['start', *lane(1, 'radial', 'vein')[::-1], (-.3125, .8080, .0550), 'end']},
    'Palmar digital veins.r#1': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2780, .8130, .0390))}, 'way': [
        'start', *lane(2, 'radial', 'vein')[::-1], (-.2925, .7950, .0435), (-.2880, .8050, .0425), (-.2830, .8110, .0410), 'end']},
    'Palmar digital veins.r#3': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2735, .8098, .0395))}, 'way': [
        'start', BASE2, beside(('Common palmar digital arteries.r#1', (-.2826, .7880, .0425), (-.2755, .8070, .0396))), 'end']},
    'Palmar digital veins.r#4': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2640, .8100, .0402))}, 'way': [
        'start', BASE3, beside(('Common palmar digital arteries.r#2', (-.2632, .7850, .0438), (-.2638, .8060, .0404))), 'end']},
    'Palmar digital veins.r#5': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2560, .8155, .0402))}, 'way': [
        'start', BASE4, beside(('Common palmar digital arteries.r#3', (-.2475, .7885, .0445), (-.2540, .8115, .0406))), 'end']},
    'Palmar digital veins.r#6': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2518, .8270, .0396))}, 'way': [
        'start', *lane(5, 'ulnar', 'vein', 1)[::-1], beside(('Proper palmar digital arteries.r#6', (-.2385, .8020, .0440), (-.2500, .8245, .0402))), 'end']},
    # ---------------------------------------------------------------- skin veins
    # from the outer end of the hand's venous network over the tendons behind the thumb, round the outer border of the forearm to
    # its front, in front of the lateral cutaneous nerve of the forearm past the elbow, up along the outer border of biceps, then
    # in the groove between deltoid and pectoralis major; below the clavicle it goes in between the two to the axillary vein
    'Cephalic vein.r#0': {'on': {'end': ('Axillary vein.r#0', (-.1040, 1.3895, .0028))}, 'way': [
        'start', RADIAL_END, (-.2900, .8500, .0080), (-.2895, .8650, .0050), (-.2870, .8850, .0005), (-.2838, .9100, .0020), (-.2800, .9400, .0005), (-.2765, .9700, .0045), (-.2705, 1.0000, .0085),
        (-.2620, 1.0300, .0115), (-.2500, 1.0550, .0095), (-.2405, 1.0750, .0055), (-.2340, 1.0950, -.0040), (-.2340, 1.1120, -.0085), (-.2335, 1.1300, -.0115), (-.2355, 1.1600, -.0140),
        (-.2375, 1.1900, -.0160), (-.2340, 1.2200, -.0195), (-.2285, 1.2400, -.0170), (-.2200, 1.2650, -.0125), (-.2125, 1.2850, -.0070), (-.2055, 1.2970, .0005), (-.1985, 1.3060, .0015),
        (-.1893, 1.3150, .0010), (-.1822, 1.3250, .0080), (-.1755, 1.3350, .0150), (-.1695, 1.3450, .0172), (-.1642, 1.3550, .0185), (-.1575, 1.3650, .0185), (-.1505, 1.3750, .0172),
        (-.1390, 1.3850, .0135), (-.1265, 1.3920, .0118), (-.1175, 1.3965, .0100), (-.1110, 1.3990, .0088), (-.1075, 1.3985, .0060), (-.1058, 1.3960, .0032), 'end']},
    # from the inner end of the network up the inner side of the forearm, in front of the medial epicondyle to the inner border of
    # biceps; at the middle of the arm it goes in beneath the fascia, the medial cutaneous nerve of the forearm with it
    'Basilic vein.r#0': {'on': {'end': ('Axillary vein.r#0', VEINS)}, 'way': [
        'start', ULNAR_END, (-.2365, .8520, .0110), (-.2340, .8650, .0090), (-.2322, .8850, .0050), (-.2265, .9100, .0000), (-.2145, .9400, -.0045), (-.2030, .9700, -.0110), (-.1935, 1.0000, -.0120),
        (-.1880, 1.0300, -.0140), (-.1850, 1.0550, -.0135), (-.1845, 1.0750, -.0145), (-.1845, 1.0950, -.0185), (-.1880, 1.1120, -.0205), (-.1865, 1.1300, -.0190), (-.1795, 1.1600, -.0225),
        (-.1750, 1.1900, -.0205), (-.1690, 1.2200, -.0200), (-.1625, 1.2500, -.0138), (-.1583, 1.2700, -.0125), 'end']},
    # from the cephalic vein below the bend of the elbow obliquely up and inward in front of the bicipital aponeurosis to the
    # basilic vein; a gap is left for that aponeurosis between it and the median nerve
    'Median cubital vein.r#0': {'on': {'start': ('Cephalic vein.r#0', (-.2365, 1.0870, .0005)), 'end': ('Basilic vein.r#0', (-.1870, 1.1260, -.0195))}, 'way': [
        'start', (-.2365, 1.0870, .0005), (-.2275, 1.0935, -.0040), (-.2185, 1.0995, -.0060), (-.2095, 1.1065, -.0068), (-.2020, 1.1130, -.0115), (-.1945, 1.1190, -.0165), 'end']},
    # from the superficial venous arch of the palm, at the inner edge of the palmar aponeurosis, over the front of the wrist, up
    # the middle of the forearm; below the elbow it crosses the front branch of the medial cutaneous nerve of the forearm to the
    # basilic vein
    'Median antebrachial vein.r#0': {'on': {'start': ('Superficial venous palmar arch.r#0', (-.2505, .8350, .0400)), 'end': ('Basilic vein.r#0', (-.1848, 1.0800, -.0152))}, 'way': [
        'start', (-.2505, .8350, .0400), (-.2517, .8385, .0427), (-.2540, .8435, .0440), (-.2567, .8495, .0435), (-.2585, .8560, .0420), (-.2580, .8700, .0385), (-.2545, .8850, .0345), (-.2500, .9100, .0300), (-.2430, .9400, .0275), (-.2360, .9700, .0250), (-.2290, 1.0000, .0205),
        (-.2220, 1.0300, .0135), (-.2140, 1.0500, .0085), (-.2030, 1.0650, .0010), (-.1935, 1.0740, -.0080), 'end']},
    # an arch across the back of the hand opposite the middle of the metacarpals; on the way up it becomes the cephalic vein on
    # the outer side and the basilic vein on the inner one
    'Dorsal venous network of hand.r#0': {'on': {'start': ('Cephalic vein.r#0', RADIAL_END), 'end': ('Basilic vein.r#0', ULNAR_END)}, 'way': [
        'start', (-.2905, .8260, .0125), (-.2905, .8180, .0125), (-.2875, .8095, .0135), (-.2810, .8040, .0140), (-.2710, .8010, .0145), (-.2610, .8020, .0150), (-.2520, .8060, .0165),
        (-.2450, .8130, .0175), (-.2410, .8220, .0165), (-.2393, .8320, .0145), 'end']},
    'Dorsal digital veins of hand.r#0': {'on': {'end': ('Cephalic vein.r#0', (-.2890, .8380, .0110))}, 'way': [
        'start', *lane(1, 'radial', 'dorsal vein')[::-1], (-.3165, .8060, .0460), (-.3110, .8160, .0370), (-.3030, .8255, .0275), (-.2955, .8330, .0185), 'end']},
    'Dorsal digital veins of hand.r#8': {'on': {'end': ('Dorsal venous network of hand.r#0', (-.2905, .8180, .0125))}, 'way': [
        'start', *lane(1, 'ulnar', 'dorsal vein')[::-1], (-.3070, .8115, .0345), (-.3010, .8150, .0250), (-.2955, .8170, .0180), 'end']},
    'Dorsal digital veins of hand.r#1': {'on': {'end': ('Dorsal venous network of hand.r#0', (-.2430, .8170, .0172))}, 'way': [
        'start', *lane(5, 'ulnar', 'dorsal vein')[::-1], (-.2350, .8030, .0270), 'end']},
})
for k, digit, side, web in ((6, 2, 'ulnar', WEB2), (4, 3, 'radial', WEB2), (5, 3, 'ulnar', WEB3), (3, 4, 'radial', WEB3), (7, 4, 'ulnar', WEB4), (2, 5, 'radial', WEB4)):
    n = {WEB2: 0, WEB3: 1, WEB4: 2}[web]
    ROUTES[f'Dorsal digital veins of hand.r#{k}'] = {'way': ['start', *lane(digit, side, 'dorsal vein')[::-1], web, 'end']}
for k, digit, side, base, stem in ((11, 2, 'ulnar', BASE2, 3), (12, 3, 'radial', BASE2, 3), (9, 3, 'ulnar', BASE3, 4), (10, 4, 'radial', BASE3, 4), (7, 4, 'ulnar', BASE4, 5), (8, 5, 'radial', BASE4, 5)):
    ROUTES[f'Palmar digital veins.r#{k}'] = {'on': {'end': (f'Palmar digital veins.r#{stem}', base)}, 'way': ['start', *lane(digit, side, 'vein')[::-1], base, 'end']}

# (a way that runs to an end of its line goes on to the place where that end joins its parent)
for way in ROUTES.values():
    for end, at in (('start', 1), ('end', -1)):
        if end in way['way'] and end in way.get('on', {}):
            place, W = way['on'][end], list(way['way'])
            place = place[1] if isinstance(place[0], str) else place
            last = W[at] if end == 'start' else W[at - 1]
            if isinstance(last, dict) or max(abs(a - b) for a, b in zip(last, place)) > .0005:
                W.insert(at if end == 'start' else len(W) - 1, place)
                way['way'] = W

DRAWN = {
    # the first branch, small: forward and inward along the upper border of pectoralis minor to the first spaces between the ribs
    'built:superior_thoracic_artery': {'r': (.0010, .0006), 'lines': [[
        (-.0985, 1.4015, -.0053), (-.0968, 1.3995, -.0030), (-.0940, 1.3990, -.0016), (-.0900, 1.4008, -.0014), (-.0860, 1.4020, -.0022), (-.0815, 1.4010, .0000), (-.0775, 1.3985, .0060),
        (-.0740, 1.3950, .0130), (-.0705, 1.3910, .0190)]]},
    # the other three branches of the thoracoacromial artery: along the clavicle to the sternoclavicular joint and subclavius;
    # over the coracoid process beneath deltoid to the acromion; down with the cephalic vein between deltoid and pectoralis major
    'built:clavicular_branch': {'r': (.0006, .0004), 'lines': [[
        ACROMIAL, (-.1060, 1.3990, .0045), (-.0980, 1.4040, .0045), (-.0880, 1.4045, .0105), (-.0750, 1.3945, .0240), (-.0650, 1.3935, .0310), (-.0550, 1.3950, .0400), (-.0320, 1.3955, .0395), (-.0295, 1.3970, .0400)]]},
    'built:acromial_branch': {'r': (.0008, .0005), 'lines': [[
        ACROMIAL, (-.1160, 1.3945, -.0005), (-.1220, 1.3945, -.0065), (-.1265, 1.3985, -.0080), (-.1300, 1.4020, -.0085), (-.1340, 1.4030, -.0100), (-.1378, 1.4040, -.0112), (-.1428, 1.4063, -.0145),
        (-.1478, 1.4089, -.0179), (-.1529, 1.4115, -.0213), (-.1579, 1.4140, -.0235), (-.1605, 1.4165, -.0225), (-.1630, 1.4190, -.0262), (-.1650, 1.4185, -.0305)]]},
    'built:deltoid_branch': {'r': (.0009, .0005), 'lines': [[
        ACROMIAL, (-.1180, 1.3915, .0058), (-.1300, 1.3868, .0068), (-.1378, 1.3840, .0090), (-.1445, 1.3780, .0125), (-.1525, 1.3720, .0135), (-.1605, 1.3650, .0125), (-.1675, 1.3580, .0105), (-.1735, 1.3500, .0085), (-.1800, 1.3400, .0040), (-.1860, 1.3300, -.0025)]]},
    # up between the long and the lateral head of triceps to the posterior circumflex humeral artery
    'built:deltoid_branch_of_deep_brachial_artery': {'r': (.0008, .0006), 'lines': [[
        (-.1760, 1.2800, -.0400), (-.1780, 1.2950, -.0450), (-.1790, 1.3150, -.0450), (-.1790, 1.3350, -.0430), (-.1760, 1.3465, -.0424)]]},
    # through the medial septum behind the humerus: beneath triceps to the middle collateral artery, an arch above the olecranon
    # fossa, and down behind the medial epicondyle to the superior ulnar collateral artery
    'built:posterior_branches_of_inferior_ulnar_collateral_artery': {'r': (.0008, .0006), 'lines': [
        [(-.1940, 1.1290, -.0220), (-.1922, 1.1295, -.0285), (-.1925, 1.1300, -.0370), (-.1985, 1.1300, -.0445), (-.2080, 1.1300, -.0478), (-.2170, 1.1300, -.0505), (-.2245, 1.1300, -.0528)],
        [(-.1925, 1.1300, -.0370), (-.1905, 1.1250, -.0415), (-.1890, 1.1180, -.0478)]]},
    # from the short trunk of the ulnar recurrent artery up between brachialis and pronator teres to the inferior ulnar collateral
    # artery; the thinner one of its two branches
    'built:anterior_ulnar_recurrent_artery': {'r': (.0006, .0005), 'lines': [[
        RECURRENT, (-.2165, 1.0650, -.0203), (-.2145, 1.0700, -.0196), (-.2125, 1.0740, -.0195), (-.2090, 1.0850, -.0192), (-.2095, 1.0980, -.0195), (-.2080, 1.1050, -.0200), (-.2050, 1.1110, -.0220), INNER]]},
    # on the front of the interosseous membrane with its nerve between flexor digitorum profundus and flexor pollicis longus;
    # behind pronator quadratus one branch goes on to the front of the wrist, the other through the membrane to the arch at its back
    'built:anterior_interosseous_artery': {'r': (.0010, .0006), 'lines': [
        [INTEROSSEOUS, (-.2350, 1.0340, -.0243), (-.2360, 1.0270, -.0245), (-.2383, 1.0180, -.0213), (-.2394, 1.0050, -.0175), (-.2416, .9850, -.0125), (-.2428, .9700, -.0093), (-.2438, .9550, -.0064),
         (-.2448, .9400, -.0025), (-.2458, .9300, .0004), (-.2468, .9200, .0040), (-.2485, .9050, .0085), (-.2505, .8900, .0140), (-.2535, .8780, .0190), (-.2560, .8680, .0245)],
        [(-.2468, .9200, .0040), (-.2474, .9150, .0010), (-.2485, .9050, -.0012), (-.2500, .8950, -.0010), (-.2520, .8800, .0010), (-.2550, .8650, .0060), (-.2575, .8580, .0095), (-.2600, .8500, .0100),
         (-.2640, .8420, .0090)]]},
    # backward over the upper border of the membrane, beneath supinator, then between the two layers of the extensors down to the
    # other one's branch at the back of the wrist
    'built:posterior_interosseous_artery': {'r': (.00075, .0005), 'lines': [[
        INTEROSSEOUS, (-.2372, 1.0330, -.0290), (-.2405, 1.0270, -.0290), (-.2418, 1.0200, -.0300), SUPINATOR, (-.2415, 1.0050, -.0315), (-.2432, .9850, -.0295), (-.2432, .9700, -.0275), (-.2432, .9550, -.0245),
        (-.2435, .9400, -.0190), (-.2440, .9250, -.0130), (-.2455, .9120, -.0070), (-.2475, .9000, -.0035), (-.2500, .8950, -.0010)]]},
    # straight back between the heads of the second to fourth dorsal interosseous to the dorsal metacarpal arteries
    'built:perforating_branches_of_deep_palmar_arch': {'r': .0004, 'lines': [
        [(-.2725, .8270, .0297), (-.2735, .8265, .0230), (-.2745, .8260, .0140)],
        [(-.2625, .8262, .0268), (-.2625, .8260, .0200), (-.2628, .8255, .0125)],
        [(-.2540, .8285, .0283), (-.2525, .8280, .0215), (-.2510, .8270, .0140)]]},
    # ---------------------------------------------------------------- veins
    'built:thoracoacromial_vein': {'r': (.0008, .0014), 'lines': [[
        beside(('Pectoral branches of thoraco-acromial artery.r#0', (-.1230, 1.3000, .0510), (-.1150, 1.3890, .0060)), side=[((1.300, 1.375), (-1, 0, 0))]), (-.1090, 1.3880, .0020)]]},
    # (1.9 mm wide in the middle, half of all between 1.6 and 2.5: pmc.ncbi.nlm.nih.gov/articles/PMC13378872)
    'built:deep_brachial_vein': {'r': (.0008, .0011), 'lines': [[
        beside(('Deep brachial artery.r#0', PROFUNDA, (-.1740, 1.2820, -.0365))), (-.1700, 1.2848, -.0302), (-.1655, 1.2862, -.0262), (-.1612, 1.2872, -.0243), (-.1582, 1.2872, -.0212), (-.1568, 1.2868, -.0160)]]},
    'built:anterior_interosseous_vein': {'r': (.0006, .0011), 'lines': [[
        beside(('built:anterior_interosseous_artery#0', (-.2535, .8780, .0190), INTEROSSEOUS), ('Common interosseous artery.r#0', INTEROSSEOUS, (-.2260, 1.0500, -.0220))), (-.2250, 1.0560, -.0215)]]},
    'built:posterior_interosseous_vein': {'r': (.0006, .0010), 'lines': [[
        beside(('built:posterior_interosseous_artery#0', (-.2475, .9000, -.0035), INTEROSSEOUS), ('Common interosseous artery.r#0', INTEROSSEOUS, (-.2292, 1.0465, -.0232)),
               side=[((1.036, 1.050), (-1, 0, .4))]), (-.2278, 1.0495, -.0195)]]},
    'built:palmar_metacarpal_veins': {'r': .0006, 'lines': [
        [beside(('Palmar metacarpal arteries.r#2', (-.2800, .7990, .0360), (-.2750, .8240, .0285))), (-.2735, .8290, .0300)],
        [beside(('Palmar metacarpal arteries.r#1', (-.2630, .8000, .0340), (-.2628, .8230, .0250))), (-.2630, .8280, .0270)],
        [beside(('Palmar metacarpal arteries.r#0', (-.2492, .7985, .0370), (-.2530, .8250, .0272))), (-.2545, .8300, .0280)]]},
    # a second row of veins across the hand above the arch
    'built:cross_links_of_dorsal_venous_network': {'r': .0008, 'lines': [
        [(-.2900, .8265, .0123), (-.2830, .8235, .0112), (-.2740, .8205, .0108), (-.2650, .8190, .0108), (-.2560, .8200, .0118), (-.2480, .8225, .0135), (-.2412, .8240, .0160)],
        [(-.2810, .8040, .0140), (-.2790, .8120, .0125), (-.2740, .8205, .0108)],
        [(-.2610, .8020, .0150), (-.2590, .8110, .0132), (-.2560, .8200, .0118)]]},
    'built:dorsal_metacarpal_veins': {'r': (.0008, .0010), 'lines': [
        [WEB2, (-.2815, .7870, .0195), (-.2805, .7950, .0160), (-.2795, .8036, .0140)],
        [WEB3, (-.2640, .7830, .0220), (-.2643, .7920, .0175), (-.2650, .8012, .0147)],
        [WEB4, (-.2447, .7803, .0297), (-.2453, .7832, .0258), (-.2463, .7880, .0234), (-.2475, .7970, .0210), (-.2485, .8030, .0185), (-.2495, .8085, .0170)]]},
    # the outer side of the index finger drains into the outer end of the network
    'Dorsal digital veins of hand.r': {'r': (.0004, .0008), 'lines': [[*lane(2, 'radial', 'dorsal vein')[::-1], (-.2965, .7880, .0245), (-.2950, .7980, .0180), (-.2915, .8080, .0145), (-.2900, .8150, .0127)]]},
    # between the heads of the metacarpals from the palm to the back of the hand
    'built:intercapitular_veins': {'r': .0006, 'lines': [
        [(-.2846, .7880, .0423), (-.2837, .7876, .0412), (-.2832, .7862, .0385), (-.2832, .7830, .0345), WEB2], [BASE3, (-.2640, .7706, .0378), (-.2633, .7715, .0348)], [BASE4, (-.2471, .7740, .0450), (-.2462, .7765, .0400), WEB4]]},
}

THROUGH = {
    'built:acromial_branch': ('deltoid',),
    # the deep brachial artery and its branches run between and inside the heads of triceps, one body in this model
    'Deep brachial artery.r': ('triceps_brachii',),
    'built:deltoid_branch_of_deep_brachial_artery': ('triceps_brachii',),
    # (behind the brachial artery: latissimus dorsi lies against it there and overlaps coracobrachialis in this model)
    'built:deep_brachial_vein': ('triceps_brachii', ('latissimus_dorsi', 1.290, 1.278)),
    'Middle collateral artery.r': ('triceps_brachii', 'anconeus'),
    'Radial collateral artery.r': (('triceps_brachii', 1.230, 1.150),),
    # (profundus reaches through the interosseous membrane in this model, so in front of the membrane is inside the muscle)
    'built:anterior_interosseous_artery': (('flexor_digitorum_profundus', 1.040, .925), ('flexor_pollicis_longus', 1.040, .925), ('pronator_quadratus', .945, .860)),
    'built:posterior_interosseous_artery': (('supinator', 1.040, 1.015),),
    'built:posterior_branches_of_inferior_ulnar_collateral_artery': ('triceps_brachii',),
    # (it crosses close in front of the tendon of biceps, the veins of the forearm between it and pronator teres)
    'Radial artery.r': (('biceps_brachii', 1.079, 1.066),),
    # out of the muscles of the thumb's ball
    'Superficial palmar arch.r#0': (('abductor_pollicis_brevis', .880, .820), ('flexor_pollicis_brevis', .880, .820), ('opponens_pollicis', .880, .820)),
    # between the heads of the first dorsal interosseous and of adductor pollicis; its ulnar end through the muscles of the little finger
    'Deep palmar arch.r#0': ('adductor_pollicis', 'dorsal_interossei_hand', 'opponens_digiti_minimi', 'flexor_digiti_minimi_brevis_hand'),
    'Deep venous palmar arch.r#0': ('adductor_pollicis', 'opponens_digiti_minimi', 'flexor_digiti_minimi_brevis_hand'),
    'Palmar metacarpal arteries.r#3': ('adductor_pollicis', 'dorsal_interossei_hand'),
    'Proper palmar digital arteries.r#0': (('flexor_pollicis_longus', .812, .790),),
    'built:perforating_branches_of_deep_palmar_arch': ('dorsal_interossei_hand', 'palmar_interossei'),
}

PALM, BACK = (0, .37, .93), (0, -.37, -.93)
EXTENSORS = ['extensor_digitorum', 'extensor_indicis', 'extensor_digiti_minimi', 'extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'extensor_carpi_ulnaris', 'extensor_pollicis_longus']
FLEXORS = ['flexor_digitorum_superficialis', 'flexor_digitorum_profundus', 'lumbricals_hand', 'flexor_pollicis_longus']

ORDER = {
    # the skin veins lie on the muscles and tendons, up to where they go in between them
    'Cephalic vein.r': {'skin': 'bone', 'over': '*', 'y': (0, 1.290)},
    'Basilic vein.r': {'skin': 'bone', 'over': '*', 'y': (0, 1.195)},
    'Median antebrachial vein.r': {'skin': PALM, 'over': '*', 'y': (0, 1.050)},
    'Dorsal venous network of hand.r': {'skin': BACK, 'over': '*'},
    'built:cross_links_of_dorsal_venous_network': {'skin': BACK, 'over': '*'},
    'built:dorsal_metacarpal_veins': {'skin': BACK, 'over': '*'},
    'Dorsal digital veins of hand.r': {'skin': BACK, 'over': EXTENSORS},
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
GENTLE = {n: 18.0 for n in ['Brachial artery.r#0', 'Brachial veins.r#0', 'Radial artery.r#0', 'Radial veins.r#0', 'Ulnar artery.r#0', 'Ulnar veins.r#0']}

# Y Hà Nội 1.1 to 1.6 and VTT 7.2.3, unless said otherwise (that a deep vein runs with its artery is checked from its way)
BESIDE = [
    ('Lateral thoracic artery.r#0', (1.345, 1.300), 'muscle.pectoralis_minor', 7.0, 'it runs down along the outer border of pectoralis minor'),
    # (the limit is the way across the gap between two slips)
    ('Lateral thoracic artery.r#0', (1.325, 1.240), 'muscle.serratus_anterior', 12.0, 'it runs down the side of the chest on the slips of serratus anterior'),
    ('artery.thoracodorsal', (1.310, 1.250), 'nerve.thoracodorsal', 8.0, 'it runs with the thoracodorsal nerve to latissimus dorsi'),
    ('Posterior circumflex humeral artery.r#0', (1.347, 1.343), 'nerve.axillary', 9.0, 'it goes through the quadrangular space with the axillary nerve'),
    ('Anterior circumflex humeral artery.r#1', (1.385, 1.360), 'humerus', 5.0, 'a branch goes up in the intertubercular groove'),
    ('artery.brachial', (1.280, 1.110), 'muscle.biceps_brachii', 9.0, 'it runs along the inner border of biceps'),
    ('artery.brachial', (1.285, 1.110), 'nerve.median', 8.0, 'the median nerve runs with it all the way down'),
    ('Deep brachial artery.r#0', (1.262, 1.222), 'nerve.radial', 7.0, 'it runs with the radial nerve in the groove on the back of the humerus'),
    ('Deep brachial artery.r#0', (1.250, 1.222), 'humerus', 6.0, 'it runs with the radial nerve in the groove on the back of the humerus'),
    ('artery.radial_collateral', (1.205, 1.120), 'nerve.radial', 7.0, 'it runs with the radial nerve to the front of the lateral epicondyle'),
    ('artery.superior_ulnar_collateral', (1.225, 1.100), 'nerve.ulnar', 6.0, 'it runs with the ulnar nerve to the back of the medial epicondyle'),
    ('Ulnar artery.r#0', (.985, .860), 'nerve.ulnar', 8.0, 'in the lower two thirds of the forearm the ulnar nerve runs with it'),
    ('Ulnar artery.r#0', (1.020, .900), 'muscle.flexor_digitorum_profundus', 4.0, 'it runs down on flexor digitorum profundus'),
    ('built:anterior_interosseous_artery#0', (1.020, .930), 'lig.interosseous_membrane_forearm', 5.0, 'it runs down on the front of the interosseous membrane'),
    ('vein.basilic', (1.265, 1.170), 'nerve.medial_cutaneous_forearm', 9.0, 'the medial cutaneous nerve of the forearm runs with it in the upper arm'),
    ('vein.cephalic', (1.375, 1.325), 'built:deltoid_branch#0', 13.0, 'it runs in the groove between deltoid and pectoralis major with the deltoid branch of the thoraco-acromial artery'),
]

OUT, IN, AHEAD = (-1, 0, 0), (1, 0, 0), (0, 0, 1)
ROWS = [
    # armpit
    (('y', 1.403), AHEAD, ['rib_2', 'artery.axillary', 'clavicle'], 'the artery comes into the armpit behind the clavicle, on the first ribs'),
    (('y', 1.382), AHEAD, ['nerve.posterior_cord', 'artery.axillary', 'muscle.pectoralis_minor'], 'its second part lies behind pectoralis minor, the posterior cord behind it'),
    (('y', 1.382), IN, ['nerve.lateral_cord', 'artery.axillary', 'nerve.medial_cord', 'vein.axillary'], 'from the outer to the inner side: lateral cord, artery, medial cord, vein'),
    (('y', 1.345), IN, ['muscle.coracobrachialis', 'artery.axillary', 'nerve.ulnar', 'vein.axillary'], 'coracobrachialis on its outer side, the ulnar nerve between artery and vein'),
    (('y', 1.345), IN, ['artery.axillary', 'nerve.medial_cutaneous_forearm', 'vein.axillary'], 'the medial cutaneous nerve of the forearm lies between artery and vein'),
    (('y', 1.345), AHEAD, ['nerve.radial', 'artery.axillary'], 'the radial nerve lies behind its third part'),
    (('y', 1.345), IN, ['muscle.deltoid', 'vein.cephalic', 'muscle.pectoralis_major'], 'the cephalic vein lies in the groove between deltoid and pectoralis major'),
    (('y', 1.350), AHEAD, ['muscle.pectoralis_minor', 'Pectoral branches of thoraco-acromial artery.r#0', 'muscle.pectoralis_major'], 'the pectoral branch runs between the two pectoral muscles'),
    # upper arm
    (('y', 1.285), OUT, ['artery.brachial', 'nerve.median'], 'in the upper half of the arm the median nerve lies on the outer side of the artery'),
    (('y', 1.285), IN, ['artery.brachial', 'nerve.ulnar', 'vein.brachial'], 'in the upper half of the arm the ulnar nerve lies on its inner side'),
    (('y', 1.120), IN, ['artery.brachial', 'nerve.median'], 'above the elbow the median nerve has crossed to its inner side'),
    # bend of the elbow
    (('y', 1.100), IN, ['muscle.biceps_brachii', 'artery.brachial', 'nerve.median'], 'from the outer to the inner side: tendon of biceps, artery, median nerve'),
    (('y', 1.104), AHEAD, ['muscle.brachialis', 'artery.brachial', 'vein.median_cubital'], 'the artery lies on brachialis, the median cubital vein in front of it'),
    (('y', 1.095), AHEAD, ['nerve.musculocutaneous', 'vein.cephalic'], 'the cephalic vein lies in front of the lateral cutaneous nerve of the forearm'),
    (('y', 1.112), AHEAD, ['humerus', 'vein.basilic'], 'the basilic vein goes up in front of the medial epicondyle'),
    (('y', 1.100), AHEAD, ['artery.superior_ulnar_collateral', 'humerus', 'built:anterior_ulnar_recurrent_artery#0'], 'the arteries of the elbow net pass behind and in front of the medial epicondyle'),
    # forearm
    (('y', .950), IN, ['Ulnar artery.r#0', 'nerve.ulnar', 'muscle.flexor_carpi_ulnaris'], 'the ulnar nerve lies on its inner side, both beneath flexor carpi ulnaris'),
    (('y', .870), IN, ['muscle.brachioradialis', 'Radial artery.r#0', 'muscle.flexor_carpi_radialis'], 'where the pulse is felt: between the tendons of brachioradialis and flexor carpi radialis'),
    (('y', .980), AHEAD, ['built:posterior_interosseous_artery#0', 'ulna', 'built:anterior_interosseous_artery#0'], 'one interosseous artery behind the bones, the other in front of the membrane'),
    (('y', .950), AHEAD, ['muscle.extensor_digitorum', 'built:posterior_interosseous_artery#0', 'muscle.abductor_pollicis_longus'], 'it runs between the two layers of the extensors'),
    # wrist and hand
    (('y', .848), IN, ['Ulnar artery.r#0', 'pisiform'], 'the ulnar artery passes the pisiform on its outer side'),
    (('y', .848), AHEAD, ['muscle.extensor_pollicis_longus', 'Radial artery.r#0', 'muscle.extensor_pollicis_brevis'], 'in the anatomical snuffbox the radial artery lies between the tendons of the thumb'),
    (('x', -.2680), AHEAD, ['artery.deep_palmar_arch', 'artery.superficial_palmar_arch'], 'the deep arch lies on the metacarpals, the superficial one in front of the flexor tendons'),
    (('x', -.2680), (0, 1, 0), ['artery.superficial_palmar_arch', 'artery.deep_palmar_arch'], 'the deep arch lies nearer to the wrist than the superficial one'),
]
BENDS = []
EXCEPT = []
