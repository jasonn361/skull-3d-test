"""Pale tendons: marks that do not come from the source model's 'Tendon' faces.
WHOLE: part ids (without _r/_l) that are tendon or aponeurosis all over.
RULES: part id (without _r/_l) -> f(points, normals, source mark, part id, region) -> mark per vertex (1 = tendon).
Every rule names the textbook figure its border follows. App coordinates: y up, z forward, right side = -x (metres)."""
import json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
WHOLE = {'rectus_sheath', 'linea_alba',
         # tools/sheets: the retinacula and aponeuroses of arm and leg, the quadriceps tendon
         'bicipital_aponeurosis', 'palmar_aponeurosis', 'flexor_retinaculum_hand', 'extensor_retinaculum_hand', 'superior_extensor_retinaculum',
         'inferior_extensor_retinaculum', 'superior_fibular_retinaculum', 'inferior_fibular_retinaculum', 'flexor_retinaculum_foot', 'plantar_aponeurosis',
         'quadriceps_tendon'}
# parts that keep the border of the source model's tendon faces, but drawn as an even line: over how many mm its steps are
# smoothed away (tools/tendons/apply.py even; tools/trunk_muscles/belly_wall.py lays the mesh along it)
EVEN = {'muscle.diaphragm': 4.0}
WHOLE = {'muscle.' + w for w in WHOLE}


# the three tendinous intersections of the model's own rectus: the middle line of each as measured on the source's tendon faces
# (|x|, y; mm), drawn as an even band; and the upper border of its tendon at the pubis
RECTUS_BANDS = [np.polyfit(*np.array(line).T, 4) for line in (
    ((8, 1154.4), (20, 1154.0), (30, 1152.3), (40, 1149.8), (50, 1145.8), (60, 1140.0), (70, 1134.2), (80, 1130.4)),
    ((8, 1093.2), (20, 1093.0), (30, 1090.8), (40, 1085.9), (50, 1079.8), (60, 1074.2), (70, 1070.4), (76, 1069.6)),
    ((8, 1030.0), (20, 1030.0), (30, 1029.5), (40, 1028.2), (50, 1025.8), (60, 1023.4), (70, 1021.6), (74, 1021.2)))]
RECTUS_HALF = 4.3      # half the width of a band, mm


def rectus_band(p, k):
    """how far above the middle of band k a point lies (mm); the band waves a little, as the plates draw it"""
    x = np.abs(p[:, 0]) * 1000; line = RECTUS_BANDS[k]; wave = 0.7 * np.sin(x / 3.1 + 2.0 * k) + 0.5 * np.sin(x / 1.9 + k)
    return (p[:, 1] * 1000 - np.polyval(line, x) - wave) / np.sqrt(1 + np.polyval(np.polyder(line), x) ** 2)


def rectus_abdominis(p, n, src, pid, region):
    """Its three tendinous intersections and the tendon at the pubis, where the source model has them, with even borders. Towards
    the ribs the source marks loose patches of tendon on the slips; textbook figures (OpenStax "Major muscles of the body",
    Gray's fig. of the rectus) draw the muscle red up to its insertion, so there it is flesh. tools/trunk_muscles/
    belly_wall.py lays the edges of the mesh along the bands, so that their borders are clean lines on every level."""
    inside = [RECTUS_HALF - np.abs(rectus_band(p, k)) for k in range(3)] + [rectus_low(p)]
    return np.clip(0.5 + np.max(inside, axis=0) / 40, 0, 1)


def rectus_low(p):
    """how far below the upper border of the tendon at the pubis a point lies (mm)"""
    return 889 + 9 * np.clip((np.abs(p[:, 0]) * 1000 - 20) / 22, 0, 1) ** 1.5 - p[:, 1] * 1000


RULES = {'muscle.rectus_abdominis': rectus_abdominis}


def oblique_border(p):
    """Signed distance (metres, + on the aponeurosis) to the line where the flat muscles' fleshy fibres end.
    External oblique: the fibres become aponeurotic at about the midclavicular line and form the front of the rectus
    sheath (Gray's, as quoted by Wikipedia "Abdominal external oblique muscle"); each flat muscle forms its aponeurosis
    anteromedially, over the rectus (TeachMeAnatomy "The anterolateral abdominal wall"). Below the level of the anterior
    superior iliac spine the sheet is aponeurosis only (its lower edge is the inguinal ligament)."""
    ax = np.abs(p[:, 0]); y = p[:, 1]
    # the vertical border at about the midclavicular line, turning out to the anterior superior iliac spine in a curve
    X = 0.09 + 0.034 * np.clip((1.03 - y) / 0.08, 0, 1) ** 2
    d = np.maximum(X - ax, 0.95 - y)
    return np.minimum(d, np.minimum(p[:, 2] - 0.02, 1.25 - y))


def _oblique_aponeurosis(p, n, src, pid, region):
    return np.clip(0.5 + oblique_border(p) / (2 * 0.02), 0, 1)


RULES['muscle.external_oblique'] = _oblique_aponeurosis
RULES['muscle.internal_oblique'] = _oblique_aponeurosis
# transversus abdominis: its aponeurosis too lies anteromedially (TeachMeAnatomy, same page; Gray's: the fibres end in an
# aponeurosis towards the linea semilunaris); below the arcuate line it passes in front of the rectus, as the model shows
RULES['muscle.transversus_abdominis'] = _oblique_aponeurosis


# ---- muscles whose source has no tendon faces, or has them at the wrong end ------------------------------------------
# A border is drawn only where two textbooks (or a textbook and a dissection study) agree that the muscle is tendon, and
# only as long as both agree: where they give different lengths, the shorter one is used.
# YHN = the plates of the Hanoi textbook's muscle chapters (testyhoc.vn, "Cơ của các vùng ..."); VTT = the Võ Trường Toản
# book (page of the figure); Gray = the text of Gray's Anatomy as quoted by the Wikipedia article of the muscle;
# TMA = TeachMeAnatomy; cuff study = Korean J Phys Anthropol 28(1), tendon lengths of the rotator cuff.
SOFT = 0.02


def _mark(d):
    return np.clip(0.5 + np.asarray(d) / (2 * SOFT), 0.0, 1.0)


def _right(p):
    q = np.array(p, float); q[:, 0] = -np.abs(q[:, 0]); return q


def _dist(p, line):
    """distance to a line of points given for the right side (one point: a ball about it)"""
    q = _right(p); pts = np.array(line, float).reshape(-1, 3); best = np.full(len(q), np.inf)
    if len(pts) == 1:
        return np.linalg.norm(q - pts[0], axis=1)
    for a, b in zip(pts[:-1], pts[1:]):
        s = b - a; k = np.clip(((q - a) @ s) / (s @ s), 0, 1)
        best = np.minimum(best, np.linalg.norm(q - (a + k[:, None] * s), axis=1))
    return best


def _fringe(q, u):
    """-1 to 1, the same all along a fibre (direction u): plates draw the flesh ending in points on the tendon, not along
    a cut, and so do the source's own marks"""
    w = q - (q @ u)[:, None] * u; k = 2 * np.pi
    return (np.sin(w[:, 0] * k / .0085 + 1.3) + np.sin(w[:, 1] * k / .0067 + .7) + np.sin(w[:, 2] * k / .0095 + 2.1)) / 3


def _ends(*caps, keep=False):
    """tendon within a length of each line (the line where the tendon meets the bone)"""
    def rule(p, n, src, pid, region):
        q = _right(p); d = []
        for line, length in caps:
            u = q.mean(0) - np.mean(line, axis=0); u /= np.linalg.norm(u)
            d.append(length * (1 + 0.18 * _fringe(q, u)) - _dist(p, line))
        m = _mark(np.max(d, axis=0))
        return np.maximum(m, src) if keep else m
    return rule


ENDS = {
    # shoulder. The cuff's flat tendons fuse round the joint (YHN, text and plate of the scapular region; VTT p.85, fig.
    # 4.5: pale over the head of the humerus). Lengths: cuff study, 22, 25 and 20 mm.
    'supraspinatus': _ends(([(-.192, 1.400, -.019), (-.187, 1.386, -.013)], .022)),
    'subscapularis': _ends(([(-.167, 1.391, -.004), (-.168, 1.374, -.004)], .025)),
    'teres_minor': _ends(([(-.195, 1.382, -.032), (-.195, 1.378, -.022)], .020)),
    # a flat tendon to the medial lip of the groove: Gray 5 cm, dissections 2.0 cm on average (Wang 1999, J Shoulder Elbow Surg 8); pale in YHN's axilla plate
    'teres_major': _ends(([(-.183, 1.317, -.019), (-.174, 1.341, -.019)], .020)),
    # a flat tendon to the coracoid process: Gray; YHN's axilla plate names it ("gân cơ ngực bé")
    'pectoralis_minor': _ends(([(-.133, 1.396, -.003), (-.125, 1.400, -.017)], .020)),
    # a short thick tendon from the first rib: Gray; Kenhub
    'subclavius': _ends(([(-.028, 1.389, .046), (-.034, 1.388, .048)], .014)),
    # hip. Fibres end in a tendon at the greater trochanter: Gray; TMA (gluteus minimus); YHN's plate of the gluteal region
    'gluteus_minimus': _ends(([(-.148, .836, -.021), (-.149, .843, -.014)], .022)),
    'piriformis': _ends(([(-.133, .860, -.016), (-.128, .858, -.020)], .030)),
    # runs as a tendon across the back of the neck of the femur into the trochanteric fossa: Gray; Kenhub
    'obturator_externus': _ends(([(-.122, .841, -.019), (-.115, .842, -.027)], .024)),
    # the tendon of obturator internus with the two gemelli blending into it, pale up to the trochanter (Gray; YHN's plate).
    # The source marks the gemelli at their fleshy origins instead.
    'obturator_internus': _ends(([(-.118, .846, -.016), (-.112, .847, -.018)], .030), keep=True),
    'superior_gemellus': _ends(([(-.126, .852, -.009), (-.122, .851, -.011)], .018)),
    'inferior_gemellus': _ends(([(-.126, .852, -.009), (-.123, .850, -.013)], .018)),
    # upper and superficial fibres end in a tendinous sheet to the iliotibial tract: Gray; YHN (text and plate)
    'gluteus_maximus': _ends(([(-.116, .725, -.019), (-.120, .746, -.030), (-.124, .766, -.032), (-.129, .784, -.037),
                               (-.132, .808, -.041), (-.136, .822, -.040), (-.138, .843, -.044), (-.144, .865, -.039),
                               (-.147, .879, -.038)], .009)),
}


# the lower border of quadratus lumborum, on the iliolumbar ligament from beside the fifth transverse process to the iliac crest, as
# tools/trunk_muscles/quadratus.py draws the muscle (its --check compares the two), and how far up from it the fibres are aponeurotic (mm)
QUADRATUS_BASE = [(-.0541, .9960, -.0355), (-.0567, .9971, -.0376), (-.0591, .9981, -.0400), (-.0617, .9991, -.0422), (-.0644, 1.0001, -.0442),
                  (-.0674, 1.0006, -.0458)]
QUADRATUS_APONEUROSIS = 12


def quadratus_distance(p):
    """Posterior abdominal wall: aponeurotic fibres from the iliolumbar ligament and the iliac crest (Gray; VTT p.66, fig. 3.19; YHN's
    plate): how far inside them a point lies, mm"""
    return QUADRATUS_APONEUROSIS - 1000 * _dist(p, QUADRATUS_BASE)


RULES['muscle.quadratus_lumborum'] = lambda p, n, src, pid, region: _mark(quadratus_distance(p) / 1000)
ENDS.update({
    # hand: slips of tendon to the extensor hoods, from the heads of the metacarpals on (Gray; YHN's plate of the hand names
    # them, "các trẽ gân đến các mui của cơ duỗi các ngón")
    'palmar_interossei': _ends(([(-.2503, .7764, .0431)], .013), ([(-.2673, .7714, .0441)], .013), ([(-.2953, .7624, .0441)], .013),
                               ([(-.3173, .8034, .0481)], .013)),
    # arises by "tendinous fasciculi" from the palmar aponeurosis and the flexor retinaculum (Gray); every bundle merges there into tendon-like
    # collagen (Bramke and May 2020, 19 cadavers). How long they are nobody gives: a short end on each bundle (its skin end stays red)
    'palmaris_brevis': _ends(([(-.2601, .8405, .0394), (-.2632, .8362, .0454), (-.2618, .8319, .0449), (-.2616, .8277, .0449), (-.2600, .8234, .0443),
                               (-.2592, .8192, .0448), (-.2570, .8150, .0454)], .0035)),
    # foot: tendons to the first phalanges beside the sesamoid bones (Gray; YHN's plates of the third and fourth layers)
    'flexor_hallucis_brevis': _ends(([(-.066, .013, .084)], .012), ([(-.079, .012, .086)], .012)),
    'adductor_hallucis': _ends(([(-.080, .015, .072), (-.077, .018, .064)], .010)),
    'flexor_digiti_minimi_brevis': _ends(([(-.137, .014, .067), (-.137, .013, .062)], .008)),
    # the lateral head starts flat and tendinous on the heel bone (Gray; YHN's plate of the second layer)
    'quadratus_plantae': _ends(([(-.088, .019, -.064), (-.092, .021, -.054)], .012)),
    # head: a strong tendinous sheet into the inner side of the angle of the jaw (Gray; VTT p.34 "một mảnh gân chắc")
    'medial_pterygoid': _ends(([(-.034, 1.529, .022), (-.036, 1.545, .011)], .008)),
    # neck: the tendon between the two bellies, beside the internal jugular vein (VTT p.38, YHN, TMA, Gray); drawn where the
    # model's muscle is thinnest
    'omohyoid': _ends(([(-.0375, 1.4420, .0095), (-.0440, 1.4370, .0072)], .0065)),
    # a narrow tendon from the tubercle of the atlas (Gray; VTT p.36 "bám vào gân nhỏ củ cung sau đốt đội")
    'rectus_capitis_posterior_minor': _ends(([(-.001, 1.539, -.046)], .006)),
})
RULES.update({'muscle.' + k: v for k, v in ENDS.items()})


PSOAS_MINOR_BELLY = 1.075    # the height at which its belly has run out (tools/muscles/own_pieces.py: a quarter of its length)


def psoas_minor(p, n, src, pid, region):
    """A short belly and a long flat tendon down to the brim of the pelvis: belly 4.5 cm, tendon 13 cm (Folia Morphologica
    2024, 30 cadavers); belly 7.1 cm, tendon 17 cm (the study Wikipedia quotes); "a long tendon" (Elsevier, Complete Anatomy)."""
    q = _right(p); return _mark(PSOAS_MINOR_BELLY + .005 * _fringe(q, np.array([0, -1.0, 0])) - q[:, 1])


RULES['muscle.psoas_minor'] = psoas_minor


def _origin(line, length, free):
    """tendon only so far from the line where the muscle arises (0: flesh from the bone on); below the height `free`, where the
    source's marks of the upper end have run out, what the source says as well"""
    def rule(p, n, src, pid, region):
        q = _right(p); u = q.mean(0) - np.mean(line, axis=0); u /= np.linalg.norm(u); wave = min(.18 * length, .005) * _fringe(q, u)
        m = _mark(length + wave - _dist(p, line)) if length else np.zeros(len(q)); return np.where(q[:, 1] > free, m, np.maximum(m, src))
    return rule


# upper thigh. The hamstrings' tendons at the ischial tuberosity before the first muscle fibres join them, by three dissection
# studies (cm; van der Made 2015, Knee Surg Sports Traumatol Arthrosc 23 / Woodley and Mercer 2005, Cells Tissues Organs 179 /
# Storey 2016, Scand J Med Sci Sports 26): semimembranosus 9.4 / 11.1 / 11.1, semitendinosus 0.2 / 1.2 / 2.2, long head of
# biceps 5.0 / 6.3 / 7.4. The source marks 4.5 cm on all three: right for the biceps alone.
ENDS.update({
    'semimembranosus': _origin([(-.054, .800, -.039), (-.044, .799, -.039), (-.036, .800, -.031)], .094, .69),
    'semitendinosus': _origin([(-.057, .801, -.042), (-.048, .807, -.050), (-.044, .808, -.049)], .010, .70),
    # "a thin aponeurosis" at the pubis (Gray), and red from there on (YHN's two plates of the front of the thigh, VTT p.119); the source marks 9 cm
    'gracilis': _origin([(-.021, .811, .009), (-.015, .819, .019), (-.014, .824, .029), (-.015, .832, .037)], .010, .66),
    # its fibres come straight from the front and the outer side of the femur (Gray; VTT p.116; red to the top in YHN's plate)
    'vastus_intermedius': _origin([(-.117, .806, .001)], 0, .70),
})
RULES.update({'muscle.' + k: v for k, v in ENDS.items()})
# parts whose shape was changed after the source, with their marks carried along (tools/sheets: thigh.py, forearm.py, the four heads
# that end at the quadriceps tendon, the thumb's muscles that make room for the straps of the wrist; the diaphragm, whose tendon ends
# where tools/trunk_muscles/lumbar_part.py cuts it): apply.py leaves the marks they have, unless --only names the part
CARRIED = {'muscle.' + k for k in (
    'vastus_medialis', 'pectineus', 'adductor_brevis', 'adductor_longus', 'adductor_magnus', 'rectus_femoris', 'vastus_lateralis', 'vastus_intermedius',
    'extensor_carpi_ulnaris', 'anconeus',
    'abductor_pollicis_longus', 'extensor_pollicis_brevis', 'abductor_pollicis_brevis', 'flexor_pollicis_brevis', 'diaphragm', 'pectoralis_major')}


MT_HEADS = np.array([(-.129, .054), (-.116, .066), (-.106, .075), (-.092, .080), (-.071, .079)])    # x, z


def _toe_tendons(p, n, src, pid, region):
    """Lumbricals and interossei of the foot end in thin tendons at the heads of the metatarsals (Gray; YHN's plate of
    the third layer names the cut tendons of the lumbricals, and its fourth-layer plate draws the interossei so)."""
    z = np.interp(p[:, 0], MT_HEADS[:, 0], MT_HEADS[:, 1])
    return _mark(p[:, 2] - z + 0.004)


for _m in ('lumbricals', 'dorsal_interossei', 'plantar_interossei'):
    RULES['muscle.' + _m] = _toe_tendons


SHORT_EXTENSOR = np.array([(-.1145, .0385, .0370), (-.1030, .0480, .0425), (-.0938, .0490, .0495)])    # the three slips, outer one first


def short_toe_extensor(p, n, src, pid, region):
    """Three tendons to the middle toes ("ends in tendons": Gray; YHN's plate of the back of the foot). The source marks only their upper
    face and leaves the ends at the toes red: pale all round from the place where its mark begins on each slip."""
    q = _right(p); slip = (q[:, 0] > -.1088).astype(int) + (q[:, 0] > -.0984)
    return _mark((q - SHORT_EXTENSOR[slip]) @ np.array([-.10, -.46, .88]))


RULES['muscle.extensor_digitorum_brevis'] = short_toe_extensor


FCU_EDGES = np.array([(.88, 19, 13), (.89, 16, 7), (.90, 14, 2), (.92, 10.2, -6), (.94, 8.7, -15.6), (.96, 5, -21), (.98, 1, -27)])  # y; z (mm) of its front and its hind edge
FCU_CORD = np.array([(.88, -239, 16, 3.4), (.89, -237, 13, 3.4), (.90, -235, 11, 3.4), (.91, -232, 8, 4.4), (.92, -229, 5, 5.3), (.94, -222, 1, 7.8), (.96, -215, -5, 10)])      # y; x, z and half the width (mm) of its front part
FCU_SLIP = np.array([(.88, -236, 13, 3.2), (.89, -234, 10, 3.2), (.90, -232, 6, 4), (.91, -230, 2, 3.5), (.92, -228, -3, 3.8), (.94, -225, -12, 7), (.96, -220, -18, 10)])      # and of the slip behind it


def flexor_carpi_ulnaris(p, n, src, pid, region):
    """Its tendon begins as a narrow strip on the front edge and takes the "anterior part of the lower half of the muscle" (Gray); behind it
    the fleshy fibres go on "almost to the pisiform" (Grechenig et al., Surg Radiol Anat 2001, 22: 255) and end 2 to 3 cm above that bone
    (Bianchi, Beaulieu, Poletti, J Ultrasound 2020, PMC7441134). In the model these fibres are the slip behind the tendon, which joins it
    30 mm above the pisiform: flesh down to there. The source marks both as tendon all round from 75 mm above the bone on. Above: the
    common tendon at the elbow."""
    q = _right(p); y = q[:, 1]; front, back = (np.interp(y, FCU_EDGES[:, 0], FCU_EDGES[:, k]) / 1000 for k in (1, 2))
    t = np.clip((front - q[:, 2]) / (front - back), 0, 1); high, low = .975, .883
    slope = 1.35 * (high - low) * (1 - t) ** .35 / (front - back); cord = (low + (high - low) * (1 - t) ** 1.35 - y) / np.sqrt(1 + slope ** 2)
    far = [np.hypot(*(q[:, i] * 1000 - np.interp(y, L[:, 0], L[:, k]) for i, k in ((0, 1), (2, 2)))) / np.interp(y, L[:, 0], L[:, 3]) for L in (FCU_CORD, FCU_SLIP)]
    slip = np.clip(.5 + 2 * (far[0] - far[1]), 0, 1); return np.where(y > 1.03, src, _mark(slip * (.888 - y) + (1 - slip) * cord))


RULES['muscle.flexor_carpi_ulnaris'] = flexor_carpi_ulnaris


def superior_oblique(p, n, src, pid, region):
    """A round tendon from about 10 mm before the pulley, through it and back to the eyeball (Gray and Wikipedia
    "Extraocular muscles": tendinous about 10 mm before the pulley; TMA and StatPearls: the tendon passes through it)."""
    q = _right(p); pulley = np.array([-.0155, 1.606, .077])
    return _mark(np.maximum(0.010 - np.linalg.norm(q - pulley, axis=1), -q[:, 0] - 0.0195))


def levator_palpebrae(p, n, src, pid, region):
    """The front 14 mm are the aponeurosis (14 to 20 mm: Ento Key "Periocular anatomy"; Gray and StatPearls: the muscle
    widens into the levator aponeurosis)."""
    return _mark(np.linalg.norm(_right(p) - np.array([-.0145, 1.604, .033]), axis=1) - 0.042)


def _rectus_of_eye(front):
    """The four recti end in flat tendons on the eyeball. The medial one is the shortest: 3.7 mm (StatPearls) or 4.5 mm
    (EyeWiki); every rectus is drawn with that shortest length, which all of them reach."""
    return lambda p, n, src, pid, region: _mark(p[:, 2] - (front - 0.0037))


RULES['muscle.superior_oblique'] = superior_oblique
RULES['muscle.levator_palpebrae_superioris'] = levator_palpebrae
for _m, _z in (('superior_rectus', .073), ('inferior_rectus', .072), ('medial_rectus', .073), ('lateral_rectus', .071)):
    RULES['muscle.' + _m] = _rectus_of_eye(_z)


def erector_spinae(p, n, src, pid, region):
    """The aponeurosis the three columns share: sacrum, iliac crest and lumbar spines, pale over the back of the muscle.
    Drawn by VTT p.70 (fig. 3.22: up to T12 at the midline) and by YHN's plate of the deep back (up to L2): the lower of
    the two at the midline (y 1.066), down to the top of the iliac crest (y 1.012) at the outer edge. Text: TMA "a common
    tendinous origin", Gray "chiefly tendinous" over the sacrum."""
    ax = np.abs(p[:, 0]); back = 1.066 - (1.066 - 1.012) * np.clip(ax / 0.068, 0, 1) - p[:, 1]
    back += 0.006 * _fringe(_right(p), np.array([0.0, 1.0, 0.0]))
    return np.maximum(src, _mark(np.minimum(back, 0.02 - 0.05 * (n[:, 2] + 0.1))))


for _m in ('longissimus', 'iliocostalis', 'spinalis'):
    RULES['muscle.' + _m] = erector_spinae


def on_the_occiput(p):
    """how far above the border of its short tendon a point of semispinalis capitis lies (metres)"""
    return p[:, 1] - 1.5635 + 0.003 * _fringe(_right(p), np.array([0.0, 1.0, 0.0]))


def semispinalis(p, n, src, pid, region):
    """The short tendon of its head part on the occipital bone. Its shape comes from BodyParts3D, which marks no tendon; Z-Anatomy has the
    same body once more, under the name of spinalis capitis (tools/trunk_muscles/doubled.py), and there the uppermost 8 to 9 mm are
    tendon: the border runs at a height of 1562 to 1566 mm."""
    return np.maximum(src, _mark(np.where(p[:, 1] > 1.5, on_the_occiput(p), -1.0)))


RULES['muscle.semispinalis'] = semispinalis
