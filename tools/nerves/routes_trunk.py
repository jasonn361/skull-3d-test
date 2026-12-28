"""Thorax nerves: the textbook course of the intercostal nerves and the subcostal one on this model's own ribs and muscles
(tools/vessels/planes.py leads them there; see its head for what ROUTES, DRAWN, THROUGH ... mean). Right side; the left one
is its mirror image (trunk_build.py).

Books: VTT = Võ Trường Toản lecture (Slideshare 287427502, p. 58), YHN = Giải phẫu Y Hà Nội "Thành ngực, bụng và ống bẹn"
(testyhoc.vn), Wikipedia "Intercostal nerves" and "Subcostal nerve".

  - Between the ribs a nerve lies in the groove on the inside of the lower border of its rib, under the vein and the artery
    (YHN), between the internal and the innermost intercostals (VTT). tools/vessels/wall.py measures that groove.
  - The first six end beside the breastbone: each turns forward in front of the internal thoracic vessels and comes out
    through the muscles of its space (Wikipedia; YHN has the vessels 13 mm beside the breastbone). There its anterior
    cutaneous branch begins, which goes on through pectoralis major to the skin; like the lateral ones it is not drawn.
  - The seventh to eleventh leave the ribs' grooves in front, pass behind the costal cartilages and run on between internal
    oblique and transversus abdominis to the edge of the rectus, on its back towards the middle line, and come out forward
    through it (YHN, Wikipedia).
  - The subcostal nerve runs along the lower border of the twelfth rib, in front of quadratus lumborum, then through
    transversus abdominis and on like the lower intercostal ones (Wikipedia).

What the books leave open is Z-Anatomy's: the points between the spine and the tubercle of the rib (START), and the way of
the seventh to eleventh over the belly (BELLY), its own curves on this model. It has no subcostal nerve: that one keeps the
distance of its neighbours, above the iliac crest and above the iliohypogastric nerve of the leg's layer."""
import os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vessels'))
import wall  # noqa: E402

R = wall.RADIUS['nerve']

# from the spine to the tubercle of the rib (mm; the groove takes over there, GROOVE mm along the space)
GROOVE = 12
START = {
    1: [(-13.9, 1434.5, -34.7), (-21.7, 1434.0, -33.9), (-29.4, 1434.8, -32.0), (-36.2, 1433.4, -28.2), (-42.4, 1431.2, -23.7)],
    2: [(-13.8, 1416.4, -43.6), (-21.7, 1415.6, -43.9), (-29.6, 1416.7, -43.4), (-37.4, 1418.1, -42.8), (-45.2, 1419.3, -41.3)],
    3: [(-13.5, 1396.9, -54.5), (-21.3, 1397.1, -56.0), (-29.0, 1399.1, -57.1), (-36.9, 1400.5, -57.4), (-44.7, 1401.9, -57.1)],
    4: [(-12.3, 1374.5, -63.0), (-20.0, 1373.7, -65.0), (-27.8, 1374.3, -66.5), (-35.6, 1375.6, -67.5), (-43.5, 1376.9, -68.3)],
    5: [(-14.3, 1348.1, -68.7), (-22.1, 1348.2, -69.6), (-29.7, 1350.3, -70.5), (-37.4, 1351.7, -72.0), (-45.3, 1351.1, -73.3)],
    6: [(-14.1, 1321.2, -71.9), (-21.0, 1317.4, -71.1), (-28.0, 1314.2, -68.8), (-35.4, 1311.9, -67.0), (-42.9, 1311.0, -68.9), (-48.8, 1311.5, -74.2)],
    7: [(-13.8, 1290.0, -72.7), (-21.3, 1287.4, -72.8), (-29.1, 1285.6, -72.5), (-36.9, 1284.0, -73.1), (-44.4, 1283.2, -75.6)],
    8: [(-12.9, 1260.3, -68.5), (-20.8, 1260.8, -68.8), (-28.4, 1262.7, -70.3), (-36.0, 1263.8, -72.6), (-42.7, 1262.7, -76.6)],
    9: [(-12.3, 1231.7, -63.8), (-20.3, 1231.4, -64.5), (-28.0, 1233.1, -66.0), (-35.4, 1234.2, -68.6), (-41.6, 1232.0, -72.8)],
    10: [(-15.2, 1200.1, -58.4), (-22.7, 1197.9, -59.8), (-29.8, 1197.2, -63.4), (-37.3, 1197.8, -65.8), (-44.6, 1196.2, -68.5)],
    11: [(-12.8, 1168.8, -49.9), (-20.0, 1165.7, -51.4), (-26.9, 1163.6, -54.8), (-33.8, 1163.7, -58.5)],
    # the subcostal nerve has no groove: along the lower border of the twelfth rib, in front of the small muscles between the
    # transverse processes, of the lumbocostal ligament and of quadratus lumborum, behind the diaphragm (under its lateral
    # arcuate ligament, which lies right on the muscle), to where it goes through transversus abdominis. The points on the
    # ligament and on the muscle are their front faces, measured on the models (quadratus lumborum as drawn by
    # tools/trunk_muscles/quadratus.py), 0.7 mm in front of them.
    12: [(-10.4, 1137.5, -41.4), (-18, 1133.5, -42.0), (-26, 1129, -42.0), (-31.7, 1126.5, -44.4), (-35.1, 1122.7, -45.3), (-38.9, 1119.4, -46.8),
         (-42.6, 1115.7, -48.4), (-46.3, 1111.5, -51.4), (-50.1, 1107.0, -53.7), (-53.6, 1102.1, -56.0), (-56.5, 1098, -57.0), (-63.5, 1088, -52.5),
         (-69.5, 1078, -50.5), (-74, 1070, -50.5), (-76, 1064, -49.5)],
}
# over the belly: (way round from the front, height) from where the nerve leaves its groove (mm, wall.unroll)
BELLY = {
    7: [(82, 1166), (74, 1163.5), (66, 1161.5), (60, 1160), (52, 1157), (42, 1156), (32, 1154), (22, 1153)],
    8: [(106, 1127), (96, 1122), (86, 1118), (76, 1114), (66, 1111), (55, 1108), (43, 1105), (30, 1102), (20, 1100)],
    9: [(122, 1093), (112, 1088), (103, 1082), (92, 1077), (82, 1073), (71, 1068), (60, 1064), (47, 1061), (33, 1058), (20, 1056)],
    10: [(160, 1074), (152, 1069), (144, 1063), (135, 1059), (126, 1054), (117, 1050), (108, 1046), (99, 1042), (90, 1038), (81, 1034),
         (72, 1030.5), (62, 1027.5), (51, 1025), (40, 1023), (28, 1021), (20, 1019)],
    11: [(196, 1075), (187, 1067), (179, 1060), (170, 1054), (162, 1048), (153, 1042.5), (145, 1037.5), (137, 1032), (129, 1026.5),
         (120, 1021), (112, 1015.5), (103, 1011), (95, 1006.5), (87, 1001.5), (79, 997), (70, 993), (61, 989.5), (50, 986.5), (37, 984), (20, 982)],
    12: [(230, 1055), (220, 1051), (210, 1046), (200, 1041), (190, 1036), (179, 1030), (170, 1024.5), (162, 1019), (154, 1014), (146, 1009.5),
         (139, 1005), (131, 1000), (123, 994.5), (116, 989), (109, 983.5), (102, 978), (95, 973), (88, 968), (80, 962.5), (72, 957.5), (63, 953),
         (53, 950), (42, 948), (30, 946.5), (20, 946)],
}
BESIDE_STERNUM = 16      # mm from the breastbone where the upper ones turn forward (they come out 8 mm nearer to it) ...
ROOM = 8                 # ... or before that, where the two cartilages are only so far apart (mm)
MIDDLE = 30              # mm from the middle line where the lower ones do


def name(n):
    return 'built:subcostal_r' if n == 12 else f'built:intercostal_{n}_r'


def courses():
    """number -> its points (mm); number -> where it turns forward; number -> where it comes to its rib and where the bone ends"""
    chest, belly, lines, turn, along = wall.Chest(), wall.Belly(LAYERS), {}, {}, {}
    front = [LAYERS('external_intercostals'), LAYERS('internal_intercostals'), LAYERS('rectus_abdominis'),
             wall.Faces('models/thorax_ligaments/ligaments_full.glb', 'lig.external_intercostal_membrane_r')]
    for n in START:
        if n == 12:
            P = wall.rounded(START[n])
            along[n] = P[[20, -8]] / 1000
        else:
            s, groove = chest.line(n)
            P = chest.joined(n, START[n], groove, GROOVE)
            bony = min(chest.wall.bones.rib(n)[2], s[-1] - BESIDE_STERNUM) - 10
            along[n] = groove[[GROOVE + 8, int(np.searchsorted(s, bony))]] / 1000
        if n in BELLY:
            P = wall.led_on(belly, P, BELLY[n], R)
            P = P[:np.flatnonzero(P[:, 0] < -MIDDLE).max() + 1]
        else:
            narrow = np.flatnonzero((chest.width(n) < ROOM) & (s > s[-1] / 2))      # (where the cartilages come together)
            last = groove[narrow[0] if len(narrow) else -1]
            P = P[:np.linalg.norm(P - last, axis=1).argmin() + 1]
            P = P[:np.flatnonzero(chest.from_sternum(P) > BESIDE_STERNUM).max() + 1]
        turn[n] = tuple((P[-1] / 1000).round(5).tolist())
        lines[n] = wall.turned_out(P, front)
    return lines, turn, along


LAYERS = wall.Layers()
LINES, TURN, ALONG = courses()
DRAWN = {name(n): {'lines': [wall.metres(P)], 'r': R / 1000} for n, P in LINES.items()}
ROUTES, ORDER, EXCEPT = {}, {}, []

# what a nerve goes through: on its way out in front; the subcostal one where it comes between the flat muscles of the belly
OUT = ('external_intercostals', 'internal_intercostals', 'rectus_abdominis')
THROUGH = {name(n): [(m, TURN[n], 45) for m in OUT] for n in LINES}
THROUGH[name(12)] += [('transversus_abdominis', (-0.0760, 1.0640, -0.0495), 25)]

# (line, place, mm around it, degrees, why)
BENDS = [(name(n), TURN[n], 14, 60, 'turns forward to its last branch') for n in LINES]

BESIDE = []
# ((axis, place), direction, things in that order, why)
# (the muscle is a plate that faces forward and outward there; half way down its crossing the nerve lies on the middle of its width)
ROWS = [(('y', 1.110), (-0.75, 0, 0.65), ['muscle.quadratus_lumborum', 'nerve.subcostal'], 'in front of quadratus lumborum (Wikipedia)')]


# mm between a nerve's middle and its rib, where the bone lies above it: the vein and the artery find room between them; the
# first rib has no groove, the eleventh only a shallow one, and the twelfth is only followed, with quadratus lumborum (up to
# 11 mm thick under the rib) between the bone and the nerve
OFF_RIB = {n: {1: 7.0, 11: 6.5, 12: 12.0}.get(n, 5.5) for n in LINES}


def check(world, lines):
    """What planes.py does not see: whether each nerve keeps to its rib, and on which side of the thin sheets of the wall it runs."""
    bad = []
    for n in LINES:
        part = name(n)[6:]
        P = lines['nerve.' + part][0][1]
        at = lambda p: int(np.linalg.norm(P - np.asarray(p), axis=1).argmin())      # noqa: E731
        a, b = (at(p) for p in ALONG[n])
        d = 1000 * world.bones.m(f'rib_{n}').closest(P[a:b + 1])[1]
        if d.max() > OFF_RIB[n]:
            bad.append(f'nerve.{part} is {d.max():.1f} mm away from its rib at {P[a + int(d.argmax())].round(4).tolist()} (at most {OFF_RIB[n]})')
        first = 60 if n == 12 else 40                                   # (beside the spine it has not come to the sheets yet)
        for m, k, y in LAYERS.wrong(1000 * P[first:at(TURN[n]) - 2]):
            if k >= 6:
                bad.append(f'nerve.{part} runs on the wrong side of {m} over {k} mm, first at y {y / 1000:.3f}')
    return bad
