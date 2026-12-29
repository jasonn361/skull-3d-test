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
ARCH = (-.2583, .8384, .0416)                                     # the ulnar artery turns into the superficial palmar arch
SPACE = (-.2898, .8324, .0306)                                    # the radial artery comes into the palm through the first space
FIRST = (-.2930, .8309, .0311)                                    # and the deep venous arch goes out through it as the radial veins
INDEX = (-.2885, .8306, .0321)                                    # the radialis indicis leaves the radial artery as this comes into the palm
BALL = (-.2912, .8268, .0331)                                     # the princeps pollicis turns into the ball of the thumb
THUMB = (-.3108, .8094, .0456)                                    # the princeps pollicis divides
SNUFFBOX = (-.2899, .8432, .0172)                                 # the radial artery between the tendons behind the thumb
VEINS = (-.1545, 1.2900, -.0140)                                  # basilic and brachial veins become the axillary vein, level with teres major's lower border
ELBOW = (-.2230, 1.0912, -.0136)                                  # radial and ulnar veins become the brachial veins: the radial veins come round the upper edge of pronator teres, the ulnar veins from behind it
RADIAL_END = (-.2933, .8314, .0156)                               # the outer end of the venous network of the hand: here the cephalic vein begins,
ULNAR_END = (-.2410, .8412, .0140)                                # and the basilic vein at the inner end
WEB2, WEB3, WEB4 = (-.2875, .7783, .0268), (-.2694, .7726, .0306), (-.2499, .7766, .0366)       # the dorsal veins of two fingers meet behind the knuckles
BASE2, BASE3, BASE4 = (-.2888, .7731, .0459), (-.2700, .7689, .0437), (-.2516, .7773, .0526)    # and the palmar ones in front of them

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
    # beneath brachioradialis on the tendon of biceps, supinator, pronator teres, the flexors of thumb and fingers and the radius, the superficial
    # branch of the radial nerve on its outer side in the middle third; above the wrist only skin and fascia cover it
    'Radial artery.r#0': {'on': {'start': ('Brachial artery.r#0', FORK)}, 'way': [
        # (it leaves behind the thin outer edge of pronator teres, which covers the fork in this model, crosses in front of the tendon of
        # biceps and goes round that edge into the cleft between brachioradialis and pronator teres, onto the front of the latter)
        'start', FORK, (-.2250, 1.0748, -.0178), (-.2295, 1.0743, -.0169), (-.2328, 1.0737, -.0157), (-.2363, 1.0728, -.0136), (-.2398, 1.0716, -.0113), (-.2422, 1.0698, -.0096), (-.2430, 1.0670, -.0077), (-.2429, 1.0635, -.0052),
        (-.2427, 1.0595, -.0028), (-.2430, 1.0550, -.0013), (-.2439, 1.0500, -.0004), (-.2453, 1.0450, .0001), (-.2469, 1.0400, .0005), (-.2486, 1.0345, .0004), (-.2502, 1.0285, .0002), (-.2542, 1.0200, -.0003), (-.2570, 1.0100, -.0018)]},
    # obliquely down and inward behind pronator teres and flexor digitorum superficialis on brachialis and flexor digitorum
    # profundus; in the lower two thirds beneath flexor carpi ulnaris, the ulnar nerve on its inner side; in front of the
    # flexor retinaculum past the pisiform into the palm, the nerve between it and the bone. Z-Anatomy runs it inside flexor digitorum profundus and through the
    # carpal tunnel
    'Ulnar artery.r#0': {'on': {'start': ('Brachial artery.r#0', FORK)}, 'way': [
        'start', FORK, (-.2195, 1.0690, -.0178), (-.2215, 1.0620, -.0185), (-.2225, 1.0550, -.0212), (-.2220, 1.0480, -.0185), (-.2185, 1.0400, -.0155), (-.2162, 1.0300, -.0148), (-.2145, 1.0200, -.0148),
        (-.2135, 1.0100, -.0141), (-.2143, 1.0000, -.0119), (-.2177, .9850, -.0077), (-.2220, .9700, -.0030), (-.2265, .9550, .0005), (-.2315, .9400, .0045), (-.2352, .9250, .0085), (-.2388, .9130, .0128),
        (-.2416, .9010, .0180), (-.2440, .8890, .0228), (-.2479, .8777, .0262), (-.2516, .8673, .0312), (-.2546, .8610, .0351), (-.2574, .8560, .0384), (-.2597, .8520, .0405), (-.2611, .8480, .0417),
        (-.2606, .8430, .0421), ARCH, 'end']},
    'Common interosseous artery.r#0': {'on': {'start': ('Ulnar artery.r#0', (-.2225, 1.0540, -.0212))}, 'way': [
        'start', (-.2220, 1.0532, -.0216), (-.2234, 1.0515, -.0232), (-.2272, 1.0480, -.0236), (-.2330, 1.0410, -.0255), INTEROSSEOUS, 'end']},
    # up between supinator and anconeus to the middle collateral artery. Z-Anatomy lets it start in front of the membrane
    'Recurrent interosseous artery.r#0': {'on': {'end': ('built:posterior_interosseous_artery#0', SUPINATOR)}, 'way': [
        (-.2350, 1.0550, -.0425), (-.2375, 1.0480, -.0405), (-.2375, 1.0410, -.0395), (-.2385, 1.0340, -.0378), (-.2400, 1.0270, -.0345), SUPINATOR, 'end']},
    # ---------------------------------------------------------------- wrist and hand
    # the palmar carpal branches run across behind the flexor tendons; the ulnar artery's dorsal one round the ulna's side of the
    # carpus, behind flexor carpi ulnaris, then beneath the extensor retinaculum and the extensor tendons
    'Palmar carpal branch of radial artery.r#0': {'on': {'start': ('Radial artery.r#0', (-.2760, .8728, .0228)), 'end': ('Ulnar artery.r#0', (-.2507, .8673, .0296))}, 'way': [
        'start', (-.2760, .8728, .0228), (-.2720, .8690, .0240), (-.2660, .8670, .0252), (-.2600, .8665, .0258), (-.2545, .8665, .0252), (-.2505, .8675, .0262), (-.2507, .8673, .0296), 'end']},
    'Dorsal carpal branch of ulnar artery.r#0': {'on': {'end': ('Ulnar artery.r#0', (-.2549, .8630, .0353))}, 'way': [
        (-.2450, .8473, .0190), (-.2454, .8500, .0188), (-.2456, .8520, .0194), (-.2460, .8538, .0207), (-.2468, .8553, .0225), (-.2480, .8568, .0243), (-.2492, .8582, .0266), (-.2500, .8594, .0292),
        (-.2505, .8607, .0325), (-.2525, .8620, .0352), 'end']},
    # right behind the palmar aponeurosis, in front of the flexor tendons and the nerves, its lowest point level with the lower
    # border of the outstretched thumb; the radial artery's superficial palmar branch joins it out of the muscles of the thumb.
    # Z-Anatomy runs both behind the tendons
    'Superficial palmar arch.r#0': {'on': {'start': ('Ulnar artery.r#0', ARCH), 'end': ('Radial artery.r#0', (-.2845, .8671, .0257))}, 'way': [
        'start', ARCH, (-.2568, .8284, .0426), (-.2598, .8164, .0431), (-.2673, .8089, .0431), (-.2753, .8069, .0426), (-.2823, .8109, .0416), (-.2858, .8184, .0406), (-.2843, .8284, .0451), (-.2833, .8384, .0451),
        (-.2847, .8484, .0405), (-.2831, .8588, .0324), (-.2845, .8671, .0257), 'end']},
    'Common palmar digital arteries.r#1': {'on': {'start': ('Superficial palmar arch.r#0', (-.2788, .8082, .0423))}, 'way': [
        'start', (-.2788, .8082, .0423), (-.2828, .8024, .0431), (-.2858, .7944, .0441), (-.2879, .7864, .0456), (-.2886, .7799, .0463), 'end']},
    'Common palmar digital arteries.r#2': {'on': {'start': ('Superficial palmar arch.r#0', (-.2693, .8084, .0433))}, 'way': [
        'start', (-.2693, .8084, .0433), (-.2689, .8004, .0436), (-.2693, .7964, .0426), (-.2687, .7924, .0446), (-.2684, .7802, .0479), 'end']},
    'Common palmar digital arteries.r#3': {'on': {'start': ('Superficial palmar arch.r#0', (-.2613, .8139, .0433))}, 'way': [
        'start', (-.2613, .8139, .0433), (-.2578, .8064, .0441), (-.2553, .7984, .0456), (-.2541, .7904, .0459), (-.2519, .7834, .0491), 'end']},
    # the deep branch of the ulnar artery sinks between the muscles of the little finger with the nerve's deep branch; the arch
    # lies on the bases of the metacarpals and the interossei, behind the flexor tendons, a little above the superficial one; the
    # radial artery reaches it through the first space, between the heads of the first dorsal interosseous and of adductor pollicis
    'Deep palmar arch.r#0': {'on': {'start': ('Ulnar artery.r#0', (-.2582, .8409, .0409)), 'end': ('Radial artery.r#0', (-.2899, .8432, .0172))}, 'way': [
        'start', (-.2582, .8409, .0409), (-.2563, .8359, .0376), (-.2558, .8309, .0341), (-.2593, .8269, .0314), (-.2613, .8261, .0306), (-.2653, .8249, .0293), (-.2718, .8246, .0306), (-.2778, .8254, .0328),
        (-.2838, .8274, .0349), SPACE, (-.2916, .8339, .0260), (-.2929, .8374, .0215), (-.2899, .8432, .0172), 'end']},
    # one in each of the last three spaces, on the interossei, to the common palmar digital arteries near the base joints of the
    # fingers
    'Palmar metacarpal arteries.r#0': {'on': {'start': ('Common palmar digital arteries.r#3', (-.2541, .7904, .0459)), 'end': ('Deep palmar arch.r#0', (-.2593, .8269, .0314))}, 'way': [
        'start', (-.2541, .7904, .0459), (-.2545, .7969, .0401), (-.2550, .8034, .0341), (-.2558, .8104, .0306), (-.2573, .8184, .0293), (-.2593, .8269, .0314), 'end']},
    'Palmar metacarpal arteries.r#1': {'on': {'start': ('Common palmar digital arteries.r#2', (-.2687, .7924, .0446)), 'end': ('Deep palmar arch.r#0', (-.2683, .8246, .0299))}, 'way': [
        'start', (-.2687, .7924, .0446), (-.2683, .7984, .0371), (-.2680, .8044, .0301), (-.2679, .8104, .0266), (-.2679, .8184, .0269), (-.2683, .8246, .0299), 'end']},
    'Palmar metacarpal arteries.r#2': {'on': {'start': ('Common palmar digital arteries.r#1', (-.2859, .7944, .0442)), 'end': ('Deep palmar arch.r#0', (-.2793, .8259, .0331))}, 'way': [
        'start', (-.2859, .7944, .0442), (-.2849, .7957, .0425), (-.2850, .7979, .0389), (-.2841, .8034, .0331), (-.2828, .8104, .0299), (-.2810, .8184, .0306), (-.2793, .8259, .0331), 'end']},
    # from the radial artery as it comes into the palm, between the first dorsal interosseous and adductor pollicis along the
    # thumb's metacarpal; near the thumb's base joint it divides, its outer branch passing behind the tendon of flexor pollicis
    # longus; the radialis indicis leaves the radial artery close beside it, runs down between the first dorsal interosseous and
    # adductor pollicis to the lower border of that muscle, then between the first lumbrical and the nerve beside the palmar
    # aponeurosis to the outer side of the index finger
    'Palmar metacarpal arteries.r#3': {'on': {'start': ('Proper palmar digital arteries.r#1', BALL), 'end': ('Deep palmar arch.r#0', SPACE)}, 'way': ['start', BALL, (-.2905, .8296, .0319), SPACE, 'end']},
    'Proper palmar digital arteries.r#1': {'on': {'start': ('Palmar metacarpal arteries.r#3', BALL)}, 'way': [
        'start', BALL, (-.2974, .8259, .0352), (-.3026, .8230, .0358), (-.3065, .8190, .0378), (-.3089, .8146, .0411), THUMB, *lane(1, 'ulnar', 'artery', 1), 'end']},
    'Proper palmar digital arteries.r#0': {'on': {'start': ('Proper palmar digital arteries.r#1', THUMB)}, 'way': [
        'start', THUMB, (-.3158, .8034, .0528), (-.3213, .7984, .0591), *lane(1, 'radial', 'artery', 3), 'end']},
    'Common palmar digital arteries.r#0': {'on': {'start': ('Deep palmar arch.r#0', INDEX)}, 'way': [
        'start', INDEX, (-.2905, .8245, .0317), (-.2918, .8205, .0314), (-.2935, .8160, .0306), (-.2950, .8110, .0306), (-.2970, .8070, .0315), (-.2985, .8030, .0325), (-.3000, .7990, .0340),
        (-.3018, .7955, .0363), (-.3028, .7925, .0390), (-.3038, .7893, .0412), (-.3051, .7860, .0427), (-.3053, .7825, .0444), (-.3062, .7785, .0451), (-.3073, .7745, .0453)]},
    # the second one leaves the dorsal carpal arch between the insertions of the two radial extensors
    'Dorsal metacarpal arteries.r#2': {'on': {'start': ('Dorsal carpal anastomosis.r#0', (-.2819, .8440, .0152))}, 'way': [
        'start', (-.2819, .8440, .0152), (-.2834, .8386, .0155), (-.2841, .8334, .0149), (-.2831, .8284, .0171), (-.2818, .8244, .0181), (-.2810, .8184, .0191)]},
    # from the radial artery just before it dives, on the first dorsal interosseous; it divides for the facing sides of thumb and
    # index finger
    'Dorsal digital arteries of hand.r#7': {'way': [
        'start', *lane(2, 'radial', 'dorsal artery', 0, 4)[::-1], (-.3047, .7827, .0318), (-.3026, .7877, .0294), (-.2999, .7928, .0276), (-.2984, .7981, .0253), (-.2992, .8034, .0228), (-.3009, .8091, .0223),
        (-.3043, .8137, .0238), (-.3079, .8156, .0280), (-.3100, .8160, .0336), (-.3123, .8124, .0401), *lane(1, 'ulnar', 'dorsal artery', 0, 4), 'end']},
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
ROUTES['Proper palmar digital arteries.r#6'] = {'on': {'start': ('Superficial palmar arch.r#0', (-.2571, .8254, .0427))}, 'way': [
    'start', (-.2571, .8254, .0427), (-.2523, .8184, .0443), (-.2478, .8094, .0459), (-.2438, .8004, .0471), *lane(5, 'ulnar', 'artery', 1), 'end']}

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
    # beside the artery to above the middle of the arm, beneath the bicipital aponeurosis
    # with it, on its outer side next to the tendon of biceps (the median nerve lies on the inner side); there over the median nerve
    # between biceps and the basilic vein to the inner side, and in front of latissimus dorsi, the ulnar nerve between it and the
    # artery, to the basilic vein, level with the lower border of teres major
    'Brachial veins.r#0': {'on': {'end': ('Axillary vein.r#0', VEINS)}, 'way': [
        'start', ELBOW, beside((BRACHIAL, (-.2185, 1.0940, -.0155), (-.1810, 1.2050, -.0245)), side=[((1.150, 1.090), (-1, 0, -.6))]),
        (-.1757, 1.2150, -.0205), (-.1733, 1.2230, -.0213), (-.1712, 1.2310, -.0213), (-.1688, 1.2400, -.0200), (-.1650, 1.2480, -.0200), (-.1636, 1.2580, -.0190), (-.1624, 1.2660, -.0178),
        (-.1600, 1.2750, -.0176), 'end']},
    'Radial veins.r#0': {'on': {'end': ('Brachial veins.r#0', ELBOW)}, 'way': [
        # (through the first space on the outer side of the artery, where the space is widest)
        'start', FIRST, (-.2935, .8329, .0271), (-.2939, .8349, .0243), (-.2939, .8374, .0231),
        beside((DEEP, (-.2929, .8389, .0209), SNUFFBOX), (RADIAL, SNUFFBOX, (-.2523, 1.0220, -.0002))),
        # (on pronator teres along the inner edge of brachioradialis, round the upper edge of pronator teres into the bend of the elbow)
        (-.2472, 1.0265, .0017), (-.2461, 1.0305, .0020), (-.2450, 1.0345, .0025), (-.2440, 1.0385, .0027), (-.2430, 1.0425, .0027), (-.2418, 1.0465, .0025), (-.2404, 1.0505, .0020), (-.2392, 1.0545, .0015),
        (-.2382, 1.0585, .0009), (-.2373, 1.0625, .0001), (-.2365, 1.0665, -.0010), (-.2360, 1.0705, -.0027), (-.2356, 1.0745, -.0046), (-.2350, 1.0785, -.0069), (-.2338, 1.0820, -.0093), (-.2319, 1.0848, -.0115),
        (-.2293, 1.0872, -.0126), (-.2263, 1.0895, -.0130), 'end']},
    'Ulnar veins.r#0': {'on': {'end': ('Brachial veins.r#0', ELBOW)}, 'way': [
        # (over the start of the radial artery)
        'start', beside((ULNAR, ARCH, (-.2221, 1.0560, -.0199)), side=[((1.068, 1.045), (-1, 0, 0))]), (-.2282, 1.0610, -.0172), (-.2300, 1.0650, -.0148), (-.2300, 1.0685, -.0130), (-.2293, 1.0720, -.0120),
        (-.2278, 1.0760, -.0124), (-.2262, 1.0800, -.0134), 'end']},
    'Superficial venous palmar arch.r#0': {'on': {'start': ('Ulnar veins.r#0', ARCH), 'end': ('Radial veins.r#0', (-.2824, .8703, .0229))}, 'way': [
        'start', beside((SUPERFICIAL, (-.2570, .8314, .0423), (-.2841, .8629, .0286))), 'end']},
    'Deep venous palmar arch.r#0': {'on': {'start': ('Ulnar veins.r#0', (-.2577, .8444, .0400)), 'end': ('Radial veins.r#0', FIRST)}, 'way': [
        'start', beside((DEEP, (-.2568, .8374, .0386), (-.2828, .8271, .0351))), (-.2879, .8256, .0349), (-.2909, .8265, .0353), (-.2927, .8284, .0337), 'end']},
    # the veins of two neighbouring fingers meet between their bases; from there one stem each beside the common palmar digital
    # arteries to the superficial arch, and one each for the outer sides of thumb, index and little finger
    'Palmar digital veins.r#0': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2858, .8164, .0416))}, 'way': [
        'start', *lane(1, 'ulnar', 'vein')[::-1], (-.3088, .8124, .0481), (-.3013, .8124, .0466), (-.2943, .8139, .0436), (-.2895, .8156, .0418), 'end']},
    'Palmar digital veins.r#2': {'on': {'end': ('Palmar digital veins.r#0', (-.3088, .8124, .0481))}, 'way': ['start', *lane(1, 'radial', 'vein')[::-1], (-.3178, .8064, .0581), 'end']},
    'Palmar digital veins.r#1': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2840, .8124, .0418))}, 'way': [
        'start', *lane(2, 'radial', 'vein')[::-1], (-.3062, .7760, .0480), (-.3060, .7820, .0467), (-.3050, .7880, .0455), (-.3030, .7940, .0440), (-.3005, .8000, .0424), (-.2972, .8055, .0412), (-.2930, .8095, .0411),
        (-.2885, .8115, .0415), 'end']},
    'Palmar digital veins.r#3': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2788, .8082, .0426))}, 'way': [
        'start', BASE2, beside(('Common palmar digital arteries.r#1', (-.2879, .7864, .0456), (-.2808, .8054, .0427))), 'end']},
    'Palmar digital veins.r#4': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2693, .8084, .0433))}, 'way': [
        'start', BASE3, beside(('Common palmar digital arteries.r#2', (-.2685, .7834, .0469), (-.2691, .8044, .0435))), 'end']},
    'Palmar digital veins.r#5': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2613, .8139, .0433))}, 'way': [
        'start', BASE4, beside(('Common palmar digital arteries.r#3', (-.2528, .7869, .0476), (-.2593, .8099, .0437))), 'end']},
    'Palmar digital veins.r#6': {'on': {'end': ('Superficial venous palmar arch.r#0', (-.2571, .8254, .0427))}, 'way': [
        'start', *lane(5, 'ulnar', 'vein', 1)[::-1], beside(('Proper palmar digital arteries.r#6', (-.2438, .8004, .0471), (-.2553, .8229, .0433))), 'end']},
    # ---------------------------------------------------------------- skin veins
    # from the outer end of the hand's venous network over the tendons behind the thumb, round the outer border of the forearm to
    # its front, in front of the lateral cutaneous nerve of the forearm past the elbow, up along the outer border of biceps, then
    # in the groove between deltoid and pectoralis major; below the clavicle it goes in between the two to the axillary vein
    'Cephalic vein.r#0': {'on': {'end': ('Axillary vein.r#0', (-.1040, 1.3895, .0028))}, 'way': [
        'start', RADIAL_END, (-.2922, .8493, .0093), (-.2895, .8650, .0050), (-.2870, .8850, .0005), (-.2838, .9100, .0020), (-.2800, .9400, .0005), (-.2765, .9700, .0045), (-.2705, 1.0000, .0085),
        (-.2620, 1.0300, .0115), (-.2500, 1.0550, .0095), (-.2405, 1.0750, .0055), (-.2340, 1.0950, -.0040), (-.2340, 1.1120, -.0085), (-.2335, 1.1300, -.0115), (-.2355, 1.1600, -.0140),
        (-.2375, 1.1900, -.0160), (-.2340, 1.2200, -.0195), (-.2285, 1.2400, -.0170), (-.2200, 1.2650, -.0125), (-.2125, 1.2850, -.0070), (-.2055, 1.2970, .0005), (-.1985, 1.3060, .0015),
        (-.1893, 1.3150, .0010), (-.1822, 1.3250, .0080), (-.1755, 1.3350, .0150), (-.1695, 1.3450, .0172), (-.1642, 1.3550, .0185), (-.1575, 1.3650, .0185), (-.1505, 1.3750, .0172),
        (-.1390, 1.3850, .0135), (-.1265, 1.3920, .0118), (-.1175, 1.3965, .0100), (-.1110, 1.3990, .0088), (-.1075, 1.3985, .0060), (-.1058, 1.3960, .0032), 'end']},
    # from the inner end of the network up the inner side of the forearm, in front of the medial epicondyle to the inner border of
    # biceps; at the middle of the arm it goes in beneath the fascia, the medial cutaneous nerve of the forearm with it
    'Basilic vein.r#0': {'on': {'end': ('Axillary vein.r#0', VEINS)}, 'way': [
        'start', ULNAR_END, (-.2367, .8520, .0111), (-.2340, .8650, .0090), (-.2322, .8850, .0050), (-.2265, .9100, .0000), (-.2145, .9400, -.0045), (-.2030, .9700, -.0110), (-.1935, 1.0000, -.0120),
        (-.1880, 1.0300, -.0140), (-.1850, 1.0550, -.0135), (-.1845, 1.0750, -.0145), (-.1845, 1.0950, -.0185), (-.1880, 1.1120, -.0205), (-.1865, 1.1300, -.0190), (-.1795, 1.1600, -.0225),
        (-.1750, 1.1900, -.0205), (-.1690, 1.2200, -.0200), (-.1625, 1.2500, -.0138), (-.1583, 1.2700, -.0125), 'end']},
    # from the cephalic vein below the bend of the elbow obliquely up and inward in front of the bicipital aponeurosis to the
    # basilic vein; past the inner border of that aponeurosis it sinks behind the front branch of the medial cutaneous nerve of
    # the forearm
    'Median cubital vein.r#0': {'on': {'start': ('Cephalic vein.r#0', (-.2365, 1.0870, .0005)), 'end': ('Basilic vein.r#0', (-.1848, 1.1380, -.0198))}, 'way': [
        'start', (-.2365, 1.0870, .0005), (-.2275, 1.0935, -.0040), (-.2185, 1.0995, -.0060), (-.2110, 1.1055, -.0070), (-.2055, 1.1110, -.0080), (-.2005, 1.1170, -.0090), (-.1965, 1.1230, -.0118),
        (-.1925, 1.1290, -.0150), (-.1888, 1.1340, -.0178), 'end']},
    # from the superficial venous arch of the palm, at the inner edge of the palmar aponeurosis, over the front of the wrist, up
    # the middle of the forearm; below the elbow it crosses the front branch of the medial cutaneous nerve of the forearm to the
    # basilic vein
    'Median antebrachial vein.r#0': {'on': {'start': ('Superficial venous palmar arch.r#0', (-.2558, .8334, .0431)), 'end': ('Basilic vein.r#0', (-.1848, 1.0800, -.0152))}, 'way': [
        'start', (-.2558, .8334, .0431), (-.2570, .8369, .0458), (-.2593, .8419, .0471), (-.2618, .8480, .0465), (-.2630, .8546, .0446), (-.2606, .8692, .0400), (-.2551, .8848, .0349), (-.2500, .9100, .0300), (-.2430, .9400, .0275), (-.2360, .9700, .0250), (-.2290, 1.0000, .0205),
        (-.2220, 1.0300, .0135), (-.2140, 1.0500, .0085), (-.2030, 1.0650, .0010), (-.1935, 1.0740, -.0080), 'end']},
    # an arch across the back of the hand opposite the middle of the metacarpals; on the way up it becomes the cephalic vein on
    # the outer side and the basilic vein on the inner one
    'Dorsal venous network of hand.r#0': {'on': {'start': ('Cephalic vein.r#0', RADIAL_END), 'end': ('Basilic vein.r#0', ULNAR_END)}, 'way': [
        'start', (-.2958, .8244, .0156), (-.2958, .8164, .0156), (-.2928, .8079, .0166), (-.2863, .8024, .0171), (-.2763, .7994, .0176), (-.2663, .8004, .0181), (-.2573, .8044, .0196),
        (-.2503, .8114, .0206), (-.2463, .8204, .0196), (-.2443, .8305, .0174), 'end']},
    'Dorsal digital veins of hand.r#0': {'on': {'end': ('Cephalic vein.r#0', (-.2941, .8365, .0140))}, 'way': [
        'start', *lane(1, 'radial', 'dorsal vein')[::-1], (-.3218, .8044, .0491), (-.3163, .8144, .0401), (-.3083, .8239, .0306), (-.3008, .8314, .0216), 'end']},
    'Dorsal digital veins of hand.r#8': {'on': {'end': ('Dorsal venous network of hand.r#0', (-.2958, .8164, .0156))}, 'way': [
        'start', *lane(1, 'ulnar', 'dorsal vein')[::-1], (-.3123, .8099, .0376), (-.3063, .8134, .0281), (-.3008, .8154, .0211), 'end']},
    'Dorsal digital veins of hand.r#1': {'on': {'end': ('Dorsal venous network of hand.r#0', (-.2483, .8154, .0203))}, 'way': [
        'start', *lane(5, 'ulnar', 'dorsal vein')[::-1], (-.2403, .8014, .0301), 'end']},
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
    # from the short trunk of the ulnar recurrent artery up between brachialis and pronator teres, over the front of the elbow's
    # capsule, to the inferior ulnar collateral artery; the thinner one of its two branches
    'built:anterior_ulnar_recurrent_artery': {'r': (.0006, .0005), 'lines': [[
        RECURRENT, (-.2165, 1.0650, -.0203), (-.2145, 1.0700, -.0196), (-.2125, 1.0760, -.0190), (-.2113, 1.0820, -.0178), (-.2110, 1.0880, -.0164), (-.2110, 1.0940, -.0152),
        (-.2100, 1.0980, -.0158), (-.2090, 1.1020, -.0161), (-.2075, 1.1060, -.0178), (-.2050, 1.1100, -.0201), (-.2025, 1.1140, -.0227), INNER]]},
    # on the front of the interosseous membrane with its nerve between flexor digitorum profundus and flexor pollicis longus;
    # behind pronator quadratus one branch goes on to the front of the wrist, the other through the membrane to the arch at its back
    'built:anterior_interosseous_artery': {'r': (.0010, .0006), 'lines': [
        [INTEROSSEOUS, (-.2350, 1.0340, -.0243), (-.2360, 1.0270, -.0245), (-.2383, 1.0180, -.0213), (-.2394, 1.0050, -.0175), (-.2416, .9850, -.0125), (-.2428, .9700, -.0093), (-.2438, .9550, -.0064),
         (-.2448, .9400, -.0025), (-.2458, .9300, .0004), (-.2468, .9200, .0040), (-.2485, .9050, .0085), (-.2505, .8900, .0140), (-.2535, .8780, .0190), (-.2560, .8680, .0245)],
        [(-.2468, .9200, .0040), (-.2474, .9150, .0010), (-.2485, .9050, -.0012), (-.2500, .8950, -.0010), (-.2520, .8800, .0010), (-.2550, .8650, .0060), (-.2575, .8580, .0095), (-.2611, .8497, .0106),
         (-.2674, .8410, .0110)]]},
    # backward over the upper border of the membrane, beneath supinator, then between the two layers of the extensors down to the
    # other one's branch at the back of the wrist
    'built:posterior_interosseous_artery': {'r': (.00075, .0005), 'lines': [[
        INTEROSSEOUS, (-.2372, 1.0330, -.0290), (-.2405, 1.0270, -.0290), (-.2418, 1.0200, -.0300), SUPINATOR, (-.2415, 1.0050, -.0315), (-.2432, .9850, -.0295), (-.2432, .9700, -.0275), (-.2432, .9550, -.0245),
        (-.2435, .9400, -.0190), (-.2440, .9250, -.0130), (-.2455, .9120, -.0070), (-.2475, .9000, -.0035), (-.2500, .8950, -.0010)]]},
    # straight back between the heads of the second to fourth dorsal interosseous to the dorsal metacarpal arteries
    'built:perforating_branches_of_deep_palmar_arch': {'r': .0004, 'lines': [
        [(-.2778, .8254, .0328), (-.2788, .8249, .0261), (-.2798, .8244, .0171)],
        [(-.2678, .8246, .0299), (-.2678, .8244, .0231), (-.2681, .8239, .0156)],
        [(-.2593, .8269, .0314), (-.2578, .8264, .0246), (-.2563, .8254, .0171)]]},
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
        [beside(('Palmar metacarpal arteries.r#2', (-.2853, .7974, .0391), (-.2803, .8224, .0316))), (-.2786, .8243, .0348)],
        [beside(('Palmar metacarpal arteries.r#1', (-.2683, .7984, .0371), (-.2681, .8214, .0281))), (-.2686, .8239, .0326)],
        [beside(('Palmar metacarpal arteries.r#0', (-.2545, .7969, .0401), (-.2583, .8234, .0303))), (-.2602, .8270, .0346)]]},
    # a second row of veins across the hand above the arch
    'built:cross_links_of_dorsal_venous_network': {'r': .0008, 'lines': [
        [(-.2953, .8249, .0154), (-.2883, .8219, .0143), (-.2793, .8189, .0139), (-.2703, .8174, .0139), (-.2613, .8184, .0149), (-.2533, .8209, .0166), (-.2465, .8224, .0191)],
        [(-.2863, .8024, .0171), (-.2843, .8104, .0156), (-.2793, .8189, .0139)],
        [(-.2663, .8004, .0181), (-.2643, .8094, .0163), (-.2613, .8184, .0149)]]},
    'built:dorsal_metacarpal_veins': {'r': (.0008, .0010), 'lines': [
        [WEB2, (-.2868, .7854, .0226), (-.2858, .7934, .0191), (-.2848, .8020, .0171)],
        [WEB3, (-.2693, .7814, .0251), (-.2696, .7904, .0206), (-.2703, .7996, .0178)],
        [WEB4, (-.2500, .7787, .0328), (-.2506, .7816, .0289), (-.2516, .7864, .0265), (-.2528, .7954, .0241), (-.2538, .8014, .0216), (-.2548, .8069, .0201)]]},
    # the outer side of the index finger drains into the outer end of the network
    'Dorsal digital veins of hand.r': {'r': (.0004, .0008), 'lines': [[*lane(2, 'radial', 'dorsal vein')[::-1], (-.3018, .7864, .0276), (-.3003, .7964, .0211), (-.2968, .8064, .0176), (-.2953, .8134, .0158)]]},
    # between the heads of the metacarpals from the palm to the back of the hand
    'built:intercapitular_veins': {'r': .0006, 'lines': [
        [(-.2899, .7864, .0454), (-.2890, .7860, .0443), (-.2885, .7846, .0416), (-.2885, .7814, .0376), WEB2], [BASE3, (-.2693, .7690, .0409), (-.2686, .7699, .0379)], [BASE4, (-.2524, .7724, .0481), (-.2515, .7749, .0431), WEB4]]},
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
    # (the front of the elbow's capsule stands 2 to 3 mm in the back of pronator teres in this model: the artery runs between them)
    'built:anterior_ulnar_recurrent_artery': (('pronator_teres', 1.116, 1.084),),
    # (the bicipital aponeurosis is laid over them afterwards, tools/sheets)
    'Brachial artery.r#0': (('bicipital_aponeurosis', 1.150, 1.095),),
    'Brachial veins.r#0': (('bicipital_aponeurosis', 1.150, 1.095),),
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
# They lie on the ligaments and joint capsules, not in them. The vessels of the fingers pass this one on its palm side; the
# intercapitular veins go from the palm to the back of the hand, round its lower border.
BANDS = {'deep_transverse_metacarpal': PALM,
         **{(f'built:intercapitular_veins#{k}', 'deep_transverse_metacarpal'): (0, -1, 0) for k in range(3)}}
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

OUT, IN, AHEAD, REAR = (-1, 0, 0), (1, 0, 0), (0, 0, 1), (0, 0, -1)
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
    (('y', 1.125), AHEAD, ['muscle.brachialis', 'artery.brachial', 'muscle.bicipital_aponeurosis'], 'the bicipital aponeurosis covers the brachial artery'),
    (('y', 1.125), AHEAD, ['vein.brachial', 'muscle.bicipital_aponeurosis'], 'its veins lie beneath the aponeurosis with it'),
    (('y', 1.125), IN, ['muscle.biceps_brachii', 'vein.brachial', 'artery.brachial', 'nerve.median'], 'from the outer to the inner side: biceps, the veins, the artery, the median nerve'),
    (('y', 1.104), AHEAD, ['muscle.brachialis', 'artery.brachial', 'vein.median_cubital'], 'the artery lies on brachialis, the median cubital vein in front of it'),
    (('y', 1.095), AHEAD, ['nerve.musculocutaneous', 'vein.cephalic'], 'the cephalic vein lies in front of the lateral cutaneous nerve of the forearm'),
    (('y', 1.112), AHEAD, ['humerus', 'vein.basilic'], 'the basilic vein goes up in front of the medial epicondyle'),
    (('y', 1.100), AHEAD, ['artery.superior_ulnar_collateral', 'humerus', 'built:anterior_ulnar_recurrent_artery#0'], 'the arteries of the elbow net pass behind and in front of the medial epicondyle'),
    # forearm
    (('y', 1.055), AHEAD, ['muscle.pronator_teres', 'Radial artery.r#0'], 'the radial artery runs down in front of pronator teres'),
    (('y', 1.035), AHEAD, ['muscle.pronator_teres', 'Radial artery.r#0'], 'the radial artery runs down in front of pronator teres'),
    (('y', 1.050), AHEAD, ['muscle.pronator_teres', 'Radial veins.r#0'], 'its veins go with it in front of pronator teres'),
    (('y', 1.050), OUT, ['Radial veins.r#0', 'Radial artery.r#0', 'muscle.brachioradialis'], 'artery and veins lie at the inner edge of brachioradialis'),
    (('y', 1.060), REAR, ['muscle.pronator_teres', 'Ulnar artery.r#0'], 'the ulnar artery runs down behind pronator teres'),
    (('y', .950), IN, ['Ulnar artery.r#0', 'nerve.ulnar', 'muscle.flexor_carpi_ulnaris'], 'the ulnar nerve lies on its inner side, both beneath flexor carpi ulnaris'),
    (('y', .870), IN, ['muscle.brachioradialis', 'Radial artery.r#0', 'muscle.flexor_carpi_radialis'], 'where the pulse is felt: between the tendons of brachioradialis and flexor carpi radialis'),
    (('y', .980), AHEAD, ['built:posterior_interosseous_artery#0', 'ulna', 'built:anterior_interosseous_artery#0'], 'one interosseous artery behind the bones, the other in front of the membrane'),
    (('y', .950), AHEAD, ['muscle.extensor_digitorum', 'built:posterior_interosseous_artery#0', 'muscle.abductor_pollicis_longus'], 'it runs between the two layers of the extensors'),
    # wrist and hand
    (('y', .850), IN, ['Ulnar artery.r#0', 'nerve.ulnar', 'pisiform'], 'the ulnar artery and nerve pass the pisiform on its outer side, the nerve next to the bone'),
    (('y', .845), AHEAD, ['muscle.extensor_pollicis_longus', 'Radial artery.r#0', 'muscle.extensor_pollicis_brevis'], 'in the anatomical snuffbox the radial artery lies between the tendons of the thumb'),
    (('y', .849), AHEAD, ['muscle.flexor_digitorum_superficialis', 'muscle.flexor_retinaculum_hand', 'Ulnar artery.r#0'], 'the ulnar artery passes in front of the flexor retinaculum'),
    (('y', .810), AHEAD, ['artery.radialis_indicis', 'muscle.adductor_pollicis'], 'the radialis indicis runs down behind adductor pollicis'),
    (('x', -.2680), AHEAD, ['artery.superficial_palmar_arch', 'muscle.palmar_aponeurosis'], 'the superficial arch lies behind the palmar aponeurosis'),
    (('x', -.2680), AHEAD, ['artery.deep_palmar_arch', 'artery.superficial_palmar_arch'], 'the deep arch lies on the metacarpals, the superficial one in front of the flexor tendons'),
    (('x', -.2680), (0, 1, 0), ['artery.superficial_palmar_arch', 'artery.deep_palmar_arch'], 'the deep arch lies nearer to the wrist than the superficial one'),
]
BENDS = [
    ('Radial veins.r#0', (-.2940, .8355, .0258), 14, 40, 'they turn out of the palm to the back through the first space'),
]
EXCEPT = []
