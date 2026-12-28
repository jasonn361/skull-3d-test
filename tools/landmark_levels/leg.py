"""Landmarks of the leg bones: painted by the shape of the bone and by what lies on it or is fixed to it in the app's own
model, within the limits the sources give (GA: Gray's Anatomy, 1918; OS: OpenStax, Anatomy and Physiology 2e, chapter 8; TM:
TeachMeAnatomy; WP: Wikipedia; RP: Radiopaedia; EL: Elsevier's Complete Anatomy; KH: Kenhub; VTT: the Vo Truong Toan lecture).

Femur
  linea aspera          the edge on the back of the shaft where the vastus lateralis and the adductor magnus meet; its two lips
                        are its borders, up to 10 mm apart (GA; PMC4999375). Above, the outer lip goes on as the gluteal
                        tuberosity, the inner one as the spiral line, the ground between them as the pectineal line (EL, RP).
  supracondylar lines   below, the lips go on as these: the outer one runs to the lateral epicondyle, the inner one, hardly
                        marked above, to the adductor tubercle (GA, TM, EL).
  popliteal surface     the triangle between the two, down to the condyles; it is the floor of the popliteal fossa (GA, TM).
  spiral line           from the lower end of the intertrochanteric line round the inner side of the femur, below the lesser
                        trochanter, to the linea aspera about 5 cm below it (GA, RP).
  intercondylar fossa   the whole notch between the two condyles, its roof and both walls, where the cruciate ligaments are
                        fixed (GA, TM): from the popliteal surface to the patellar surface.
  surfaces              the front one lies between the two front borders (shafts.py), the outer and the inner one between such a
                        border and the linea aspera with what goes on from it above and below (GA, EL).
  shaft                 the three surfaces and all that lies between them behind, down to the popliteal surface: they are its
                        parts (VTT page 100; Terminologia Anatomica, A02.5.04.012).
Tibia
  condyles              the two halves of the widened upper end, each with its joint surface on top, down to the shaft
                        (GA, TM).
  intercondylar areas   the rough ground between the two joint surfaces in front of the intercondylar eminence and behind it,
                        out to the edge (GA, WP).
  tibial tuberosity     the oblong rise at the upper end of the front border where the patellar ligament ends (GA, TM).
  medial malleolus      what stands out downward beyond the joint surface on the inner side (GA, TM), from the inner corner of
                        that surface up to the inner side of the shaft.
  malleolar groove      behind it, under the tendons of the tibialis posterior and the flexor digitorum longus (GA, TM).
  soleal line           from the joint surface for the fibula down to the medial border, where the soleus arises (GA, TM).
Fibula
  head                  the whole knob above the neck (GA, WP).
  lateral malleolus     the whole lower end below the shaft (GA, WP).
  malleolar fossa       the hollow on the inner side of the lateral malleolus behind its joint surface (GA, RP); it does not
                        turn round the corner to the back.
  malleolar groove      the shallow groove on the back of the lateral malleolus where the tendons of the two fibularis muscles
                        run (GA, RP).
  tibiofibular joint    the lower one: what the fibula turns to the fibular notch of the tibia (GA, OS).
Patella
  base                  the thick upper border from corner to corner (GA, TM).
Foot
  head of the talus     its rounded front end with the joint surfaces for the navicular and, below, for the front of the
                        calcaneus (EL, RP).
  neck of the talus     the narrow part behind it, all round, with the talar sulcus on its underside; the body is the rest
                        (Kenhub, RP).
  talar, calcaneal      the deep groove on either bone between the joint surfaces of the back and of the front (GA, RP); the
    sulcus              talar one widens outward.
  long flexor's groove  on the back of the talus and under the shelf of the calcaneus: where the tendon of the flexor hallucis
                        longus lies (GA, RP).
  fibular trochlea      the ridge on the outer side of the calcaneus, below and in front of the tip of the lateral malleolus,
                        where the tendons of the two fibularis muscles part (GA, EL).
  fibularis groove      on the underside of the cuboid, where the tendon of the fibularis longus lies (GA, TM).
  tuberosity of the     the lower outer corner of its base, up to where that tendon ends (GA, EL, VTT).
    first metatarsal
  arches                the medial longitudinal arch rests on the medial process of the calcaneal tuberosity and rises over the shelf
                        of the calcaneus to the talus, down again over the navicular, the cuneiforms and the first three metatarsals;
                        the lateral one runs over calcaneus, cuboid and the last two metatarsals; the transverse one lies across the
                        cuneiforms, the cuboid and the bases of the metatarsals (VTT pages 107, 108; GA, KH). Drawn as bands, like the
                        curves of the spine.
  tuft of the third toe the end of the head of its last bone, not the whole of it, as on the toes beside it."""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shafts import edges, middle  # noqa: E402
from solid import Solid, along, calmed, cKDTree, soft, unit  # noqa: E402

PAGE = 'lower_limb'
TOUCH = 0.0015      # m: a muscle or a ligament is fixed to the bone that lies this near to it
LIES = 0.003        # m: a tendon lies in the groove that is this near to it
APART = 0.0055      # m: from one lip of the linea aspera to the other
FORK = 0.008        # m: where the two muscles beside it part by more than this further down, the linea aspera ends
WIDTHS = {'femur.linea_aspera_medial_lip': 1.1, 'femur.linea_aspera_lateral_lip': 1.1, 'femur.medial_supracondylar_line': 1.5, 'femur.lateral_supracondylar_line': 1.5, 'femur.spiral_line': 1.5, 'femur.intercondylar_line': 1.5, 'tibia.soleal_line': 1.7}      # mm: half the width of a line

# what lies between the surfaces of the femur behind, and the places of its two ends
BEHIND = ('gluteal_tuberosity', 'pectineal_line', 'linea_aspera', 'popliteal_surface')
ENDS = ('head', 'neck', 'greater_trochanter', 'lesser_trochanter', 'trochanteric_fossa', 'quadrate_tubercle', 'intertrochanteric_line', 'intertrochanteric_crest',
        'patellar_surface', 'lateral_condyle', 'medial_condyle', 'lateral_epicondyle', 'medial_epicondyle', 'adductor_tubercle', 'joint.hip@femur_r', 'joint.knee@femur_r')


def cloud(*names):
    return np.concatenate([soft(PAGE, n) for n in names])


def within(V, one, two, turn=-0.1):
    """Which points lie between two sets of places: the nearest of the one on this side, the nearest of the other on that."""
    (da, ia), (db, ib) = (cKDTree(V.p[m]).query(V.p) for m in (one, two)); a, b = V.p[one][ia] - V.p, V.p[two][ib] - V.p
    return (a * b).sum(1) < turn * da * db


# ---------------------------------------------------------------- femur
class Shaft:
    """The back of the femur as cuts across it: the crest of the linea aspera and its two lips, the two lines that go on from
    them, each from above down. (At the top the gluteus maximus may keep the vastus lateralis off the crest: straight up there.)"""

    def __init__(self, V, have):
        self.V = V; outer, inner = (V.near(cloud('muscle.' + m), TOUCH) for m in ('vastus_lateralis', 'adductor_magnus')); crest, above = [], []
        for y in np.arange(V.p[have('gluteal_tuberosity'), 1].min() + 0.002, V.p[:, 1].min(), -0.002):
            on = np.where(np.abs(V.p[:, 1] - y) < 0.0012)[0]; c = V.p[on].mean(0); w = np.arctan2(V.p[on, 0] - c[0], c[2] - V.p[on, 2]); back = np.abs(w) < 1.3        # (the angle from straight back, inward)
            a, b = on[k := back & outer[on]][w[k].argmax()], on[k := back & inner[on]][w[k].argmin()]
            if np.linalg.norm(V.p[a] - V.p[b]) > FORK:
                if crest:
                    break
                above.append((on, w)); continue
            middle = (w[on == a] + w[on == b]) / 2; crest += [V.p[i[np.abs(x - middle).argmin()]] for i, x in ([*above, (on, w)] if not crest else [(on, w)])]
        self.crest = V.onto(calmed(np.array(crest), 5)); down = unit(np.gradient(self.crest, axis=0)); side = unit(np.cross(down, calmed(V.n[V.tree_of_places.query(self.crest)[1]], 3)))
        self.lips = {k: V.onto(calmed(self.crest + side * s * APART / 2, 2)) for k, s in (('medial', 1), ('lateral', -1))}
        tubercle, knob = V.p[have('adductor_tubercle')].mean(0), V.p[have('lateral_epicondyle')]; self.low = tubercle[1]; a, b = self.lips['medial'][-1], self.lips['lateral'][-1]; self.top = a[1]
        y = np.arange(self.low, a[1], 0.002)[::-1]; inner = np.array([self.corner(h, 0.69) for h in y]); free = y > self.low + 0.4 * (a[1] - self.low); e = inner[free][-1]      # (above, where it is hardly marked, straight to the fork)
        inner[free] = a + (e - a) * ((a[1] - y[free]) / (a[1] - e[1]))[:, None]; inner[-1] = tubercle
        end = knob[knob[:, 1] > knob[:, 1].max() - TOUCH].mean(0); y = np.arange(b[1] - 0.004, end[1] + 0.002, -0.002); outer = [self.corner(h, -w) for h, w in zip(y, np.linspace(0.44, 1.13, len(y)))]
        self.inner, self.outer = (V.onto(calmed(along(np.vstack([[first], line, [last]]), 0.002), 4)) for first, line, last in ((a, inner, tubercle), (b, outer, end)))

    def corner(self, y, w):
        """The middle of the edge of a cut that looks this way (the angle from straight back, inward)."""
        q = self.V.p[np.abs(self.V.p[:, 1] - y) < 0.0008]; x = q @ [np.sin(w), 0, -np.cos(w)]; return q[x > x.max() - 0.0006].mean(0)


def linea_aspera(V, have):
    return V.strip(Shaft(V, have).crest, APART / 2 + 0.0012), 0.001


def lip(which):
    return lambda V, have: (Shaft(V, have).lips[which], None)


def supracondylar_line(which):
    return lambda V, have: (getattr(Shaft(V, have), which), None)


def popliteal_surface(V, have):
    S = Shaft(V, have); a, b = (q[np.abs(q[:, 1] - V.p[:, 1:2]).argmin(1)] for q in (S.outer, S.inner))
    u = b - a; long = np.linalg.norm(u, axis=1); t = ((V.p - a) * u).sum(1) / long ** 2; back = np.cross(u, [0, 1.0, 0]); back *= np.where(back[:, 2] < 0, 1, -1)[:, None]
    behind = ((V.p - a) * unit(back)).sum(1); m = (V.p[:, 1] > S.low - 0.006) & (V.p[:, 1] < S.top) & (t > 0) & (t < 1) & (behind > -0.006) & (V.n[:, 2] < -0.2)
    return V.tidy(m & ~have('medial_condyle', 'lateral_condyle', 'intercondylar_fossa', 'joint.knee@femur_r'), hole=1e-4, largest=True), 0.002


def spiral_line(V, have):
    front = V.p[have('intertrochanteric_line')]; a = front[front[:, 1] < front[:, 1].min() + 0.003].mean(0); knob = V.p[have('lesser_trochanter')].mean(0)
    rough = Shaft(V, have).lips['medial']; b = rough[np.abs(rough[:, 1] - knob[1] + 0.050).argmin()]
    y = np.linspace(a[1], b[1], 40); axis = np.array([V.p[(np.abs(V.p[:, 1] - h) < 0.0008) & ~have('lesser_trochanter')].mean(0) for h in y]); turn = lambda p, c: np.arctan2(p[0] - c[0], -(p[2] - c[2]))        # noqa: E731
    w = np.linspace(turn(a, axis[0]), turn(b, axis[-1]), 40); d = np.column_stack([np.sin(w), np.zeros(40), -np.cos(w)])
    return V.onto(calmed(np.vstack([a, V.on_ray(axis, d)[1:-1], b]), 1)), None


def outlines(V, have):
    """The femur's borders with the two lines behind that bound its outer and its inner surface, and how far down these reach: to where
    the front borders end at the condyles."""
    S, lines = edges(V, have); back, chain = Shaft(V, have), {}; tuberosity = middle(V.p[have('gluteal_tuberosity')])
    for k, parts in (('outer', (tuberosity, back.lips['lateral'], back.outer)), ('inner', (spiral_line(V, have)[0], back.lips['medial'], back.inner))):
        chain[k] = parts[0]
        for q in parts[1:]:
            chain[k] = np.vstack([chain[k], q[q[:, 1] < chain[k][-1, 1] - 0.001]])
    return S, {**lines, **chain}, max(lines[k][-1, 1] for k in ('lateral', 'medial'))


def surface(one, two):
    """A surface of the femur, between two of its borders (shafts.py): it runs on to the trochanters and down to the condyles."""
    def rule(V, have):
        S, lines, foot = outlines(V, have); return V.tidy(S.between(lines[one], lines[two]) & (V.p[:, 1] > foot) & ~have(*BEHIND, *ENDS), largest=True), 0.0015
    return rule


def femur_body(V, have):
    S, lines, foot = outlines(V, have); y = V.p[:, 1]; behind = S.between(lines['inner'], lines['outer']); top = min(lines[k][0, 1] for k in ('inner', 'outer'))
    return V.tidy((~behind & (y > foot) | behind & (y > foot) & (y < top) | have(*BEHIND)) & ~have(*ENDS), hole=3e-4, largest=True), 0.0015


def intercondylar_fossa(V, have):
    """What the middle of the notch sees of the bone, but for the joint surfaces."""
    one, two = V.p[have('medial_condyle')], V.p[have('lateral_condyle')]; front = V.p[have('patellar_surface')]; low = V.v[:, 1].min(); mid = []
    for z in np.arange(max(one[:, 2].min(), two[:, 2].min()) + 0.006, front[:, 2].min(), 0.004):        # (between the condyles' inner faces, from cut to cut)
        a, b = (q[np.abs(q[:, 2] - z) < 0.0015] for q in (one, two)); a, b = a[a[:, 1] < low + 0.022], b[b[:, 1] < low + 0.022]
        if len(a) and len(b):
            mid.append([(a[:, 0].min() + b[:, 0].max()) / 2, low + 0.012, z])
    seen = np.any([V.seen(o) for o in np.array(mid)], axis=0); lip = V.p[have('popliteal_surface') & (np.abs(V.p[:, 0] - np.mean(mid, axis=0)[0]) < 0.006), 1].min()
    return V.even(V.tidy(seen & (V.p[:, 1] < lip + 0.004) & ~have('patellar_surface', 'joint.knee@femur_r'), piece=3e-5, hole=5e-5), 0.002), 0.0015


def intercondylar_line(V, have):
    """The edge between the notch and the popliteal surface, from the one condyle to the other."""
    q = V.p[have('intercondylar_fossa')]; ends = [q[(q @ np.array([s, 1.0, 0])).argmax()] for s in (1, -1)]; line = along(V.ridge(np.array(ends), side=0.006, reach=0.004), 0.001)
    return V.onto(calmed(line[3:-3], 2)), None                          # (its last 3 mm bend round the condyles)


# ---------------------------------------------------------------- tibia
class Plateau:
    """The upper end of the tibia: its middle line, where the shaft begins."""

    def __init__(self, V, have):
        eminence, tuber, front, back = have('intercondylar_eminence'), tibial_tuberosity(V, have)[0], intercondylar(True)(V, have)[0], intercondylar(False)(V, have)[0]
        self.shaft, self.knob, self.between, side = V.p[have('body'), 1].max(), V.p[eminence].mean(0), eminence | tuber | front | back, []
        for m, s in ((tuber, 1), (back, -1)):                           # (in front through the tuberosity, behind through the ground behind the eminence)
            way = unit((V.p[m].mean(0) - self.knob) * [1, 0, 1]) * s; side.append((V.p - self.knob) @ np.array([way[2], 0, -way[0]]))
        self.side = np.where(V.p[:, 2] > self.knob[2], *side)           # (how far to the inner side of the middle line)


def tibial_tuberosity(V, have):
    m = V.near(cloud('lig.patellar'), TOUCH); m &= V.p[:, 1] < V.v[:, 1].max() - 0.015
    return V.even(V.tidy(V.grown(V.tidy(m, hole=1e-4, largest=True), 0.0035), hole=1e-4, largest=True), 0.004), 0.002


def soleal_line(V, have):
    """The middle line of what the soleus is fixed to, led on to the joint surface above and to the border below."""
    q = V.p[V.near(cloud('muscle.soleus'), 0.002)]; o = q.mean(0); u = np.linalg.svd(q - o, full_matrices=False)[2][0]; u *= -np.sign(u[1]); k = (q - o) @ u; mid = [q[np.abs(k - x) < 0.002].mean(0) for x in np.arange(k.min() + 0.003, k.max() - 0.002, 0.003)]
    face, border = V.p[have('fibular_articular_facet')], edges(V, have)[1]['medial']; first = face[(face @ [1.0, -1.5, 0]).argmax()]; last = border[np.abs(border[:, 1] - q[:, 1].min() + 0.01).argmin()]
    return V.onto(calmed(along(np.vstack([[first], mid, [last]]), 0.002), 3)), None


def tibial_condyle(inner):
    def rule(V, have):
        S = Plateau(V, have); face = have('superior_articular_surface'); ground = (V.p[:, 1] > S.shaft) & ~S.between; mine = ground & np.where(face, (V.p[:, 0] > S.knob[0]) == inner, (S.side > 0) == inner); big, theirs = (V.tidy(m, piece=5e-5) for m in (mine, ground & ~mine))
        return V.tidy(big | ground & ~mine & ~theirs, hole=5e-5), 0.0015        # (what the middle line cuts off belongs to the other side)
    return rule


def intercondylar(front):
    def rule(V, have):
        face, knob = have('superior_articular_surface'), have('intercondylar_eminence'); x, z = V.p[:, 0], V.p[:, 2]; mid = V.p[knob].mean(0); one, two = face & (x > mid[0]), face & (x < mid[0]); s = 1 if front else -1
        end = lambda f: V.p[f & (z * s > (z[f] * s).max() - 0.002), 0]         # noqa: E731    (no further to either side than where the joint surface there ends)
        m = within(V, one, two) & ((z - mid[2]) * s > 0) & (x > end(two).max() - 0.002) & (x < end(one).min() + 0.002) & (V.n[:, 1] > 0.35) & (V.p[:, 1] > V.p[face, 1].min() - 0.006) & ~face & ~knob
        return V.even(V.tidy(m, hole=3e-5, largest=True), 0.0015), 0.001
    return rule


def medial_malleolus(V, have):
    face = V.p[have('inferior_articular_surface') & (V.n[:, 1] < -0.8)]; corner = face[face[:, 0] > np.percentile(face[:, 0], 97)].mean(0); low = V.p[V.p[:, 1] < corner[1]]
    return V.beyond(corner, unit(np.array([1.0, -1.0, 0])), low[low[:, 1].argmin()]), 0.0012


def tibial_malleolar_groove(V, have):
    knob = V.p[medial_malleolus(V, have)[0]]; m = V.near(cloud('muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus'), LIES)
    m &= (V.n[:, 2] < -0.25) & (V.p[:, 1] < knob[:, 1].max()) & (V.p[:, 0] > knob[:, 0].min() - 0.002) & ~have('inferior_articular_surface', 'malleolar_articular_facet')
    return V.even(V.tidy(m, hole=5e-5, largest=True), 0.002), 0.001


# ---------------------------------------------------------------- fibula
def fibula_head(V, have):
    return V.p[:, 1] > V.p[have('neck'), 1].max(), 0.0008


def lateral_malleolus(V, have):
    return V.p[:, 1] < V.p[have('body'), 1].min(), 0.0008


def malleolar_fossa(V, have):
    facet = have('malleolar_articular_facet'); y = V.p[:, 1]; i = np.where(have('lateral_malleolus') & (V.n[:, 0] > 0.1) & (y < np.median(y[facet])) & ~facet)[0]
    deep = i[V.hollow(i) > 0.0002]; m = V.near(V.p[deep], 0.003) & (V.n[:, 0] > 0.15) & ~facet
    return V.tidy(m, hole=2e-5, largest=True), 0.0015


def fibular_malleolar_groove(V, have):
    face = V.p[have('malleolar_articular_facet'), 1]; m = V.near(cloud('muscle.fibularis_longus', 'muscle.fibularis_brevis'), LIES)
    m &= (V.n[:, 2] < -0.35) & (V.n[:, 0] < 0.15) & (V.p[:, 1] > face.min() - 0.004) & (V.p[:, 1] < face.max() + 0.005)
    return V.even(V.tidy(m, hole=2e-5, largest=True), 0.0015), 0.001


def lower_tibiofibular(V, have):
    T = Solid.of(PAGE, 'tibia_r'); notch = T.p[have('joint.inferior_tibiofibular@tibia_r', of=T)]; low = V.p[have('malleolar_articular_facet'), 1].max()
    m = V.looks_at(notch, 0.009, 0.2, touch=0.0015) & (V.p[:, 1] > low) & (V.p[:, 1] < notch[:, 1].max() + 0.002) & ~have('malleolar_articular_facet')
    return V.even(V.tidy(m, hole=1e-4, largest=True), 0.003), 0.002


# ---------------------------------------------------------------- patella
def patella_base(V, have):
    y = V.p[:, 1]; return V.even(V.tidy((V.n[:, 1] > 0.34) & (y > (y.min() + y.max()) / 2) & ~have('articular_surface'), hole=5e-5, largest=True), 0.003), 0.0015


# ---------------------------------------------------------------- talus, calcaneus, cuboid
class Ankle:
    """The talus from behind to the front: its head, its waist, where that ends."""

    def __init__(self, V, have):
        self.V = V; self.leg, self.back, low, self.front = have('joint.ankle@talus_r'), have('posterior_calcaneal_facet'), have('joint.subtalar@talus_r'), have('navicular_articular_surface')
        self.below = V.tidy(low & ~V.grown(self.back, 0.001), piece=3e-5) & ~self.front
        band = V.near(V.p[self.front], 0.007) & V.near(V.p[self.below], 0.007) & (V.n @ unit(np.array([0.6, -1.0, 0])) > 0.2)          # (between the two: what the spring ligament bears)
        self.head = V.tidy(V.grown(V.closed(self.front | self.below | band, 0.0035), 0.002, over=True) & ~self.leg, piece=3e-5, hole=5e-5)
        self.groove = V.even(V.tidy(V.pit('below', 0.020, 0.002, ~low & ~self.front & ~self.leg & within(V, self.back, self.below, 0.35)), hole=8e-5, largest=True), 0.002)
        c = V.p[self.front].mean(0); way = unit(np.array([0.2, -0.25, 1.0])); k = np.arange(0.008, 0.032, 0.0005); size = np.array([sum(q[0] for q in V.cuts(c - way * x, way)) for x in k])
        thin = size.argmin(); end = k[thin + (size[thin:] > 1.2 * size[thin]).argmax()]
        self.neck = V.tidy((((V.p - c) @ way > -end) & ~self.leg & ~have('lateral_process') | self.groove) & ~self.head & ~self.back, piece=3e-5, hole=5e-5)


def talus_part(which):
    def rule(V, have):
        S = Ankle(V, have); return {'head': S.head, 'neck': S.neck, 'body': ~(S.head | S.neck)}[which], 0.0012
    return rule


def talar_sulcus(V, have):
    return Ankle(V, have).groove, 0.001


def talus_flexor_groove(V, have):
    y = V.p[have('trochlea') & (V.n[:, 2] < -0.5), 1].min(); m = V.near(cloud('muscle.flexor_hallucis_longus'), LIES) & (V.n[:, 2] < -0.2) & (V.p[:, 1] < y + 0.001) & ~have('trochlea', 'posterior_calcaneal_facet')
    return V.even(V.tidy(m, hole=3e-5, largest=True), 0.0015), 0.001


def calcaneal_sulcus(V, have):
    back, front = have('posterior_talar_facet'), have('middle_talar_facet'); m = within(V, back, front) & (V.n[:, 1] > 0) & ~back & ~front & ~have('anterior_talar_facet', 'tarsal_sinus')
    return V.even(V.tidy(m, hole=3e-5, largest=True), 0.0015), 0.001


def calcaneus_flexor_groove(V, have):
    shelf = V.p[have('sustentaculum_tali'), 2]; m = V.near(cloud('muscle.flexor_hallucis_longus'), LIES) & (V.n[:, 1] < 0.3) & (V.p[:, 2] > shelf.min() - 0.002) & (V.p[:, 2] < shelf.max() + 0.002)
    return V.even(V.closed(V.tidy(m, piece=1e-5), 0.0025) & ~have('middle_talar_facet', 'posterior_talar_facet'), 0.0015), 0.001


def fibular_trochlea(V, have):
    return V.framed('outside', [(-51.1, 42.8), (-49.9, 44.7), (-46, 44.9), (-42.3, 44.2), (-40.8, 43), (-38.6, 38), (-42, 37.7), (-44.2, 37.4), (-46.6, 38), (-49.3, 39.8), (-50.8, 41.3)], None), 0.0008


def cuboid_groove(V, have):
    m = V.near(cloud('muscle.fibularis_longus'), LIES) & ~have('calcaneal_articular_surface', 'metatarsal_4_facet', 'metatarsal_5_facet', 'lateral_cuneiform_facet')
    return V.even(V.tidy(m, hole=3e-5, largest=True), 0.003), 0.0015


def tuberosity_of_first_metatarsal(V, have):
    """The lower outer corner of the base with the ground beside it where the tendon of the fibularis longus ends."""
    joint = have('joint.tarsometatarsal_1@metatarsal_1_r'); o = V.p[joint].mean(0); way = unit(V.p[have('head')].mean(0) - o); sole = unit(np.array([0, -1.0, 0]) + way[1] * way); outer = np.cross(sole, way); outer *= -np.sign(outer[0])
    q = V.p[have('base') & ~joint]; q = q[(q - o) @ way < 0.011]; edge = along(np.array([q[(q @ w).argmax()] for w in (sole, sole + outer)]), 0.0005)
    return V.even(V.tidy((V.near(edge, 0.0045) | V.near(cloud('muscle.fibularis_longus'), 0.003) & V.near(edge, 0.011)) & ~joint, hole=5e-5, largest=True), 0.002), 0.0012


MEDIAL, LATERAL, TRANSVERSE = (f'foot.{k}_arch' for k in ('medial_longitudinal', 'lateral_longitudinal', 'transverse'))
TARSUS, BASES = ('medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform', 'cuboid'), tuple(f'metatarsal_{i}' for i in range(1, 6))
SOLE = np.array([0, -1.0, 0]); INNER, OUTER = unit(np.array([0.75, -0.65, 0])), unit(np.array([-0.7, -0.7, 0]))
ARCHES = {MEDIAL: {'calcaneus': (INNER, None), 'talus': (INNER, 'navicular'), 'navicular': (INNER, 'medial_cuneiform'), 'medial_cuneiform': (INNER, 'metatarsal_1'), 'metatarsal_1': (INNER, None), 'intermediate_cuneiform': (SOLE, 'metatarsal_2'), 'lateral_cuneiform': (SOLE, 'metatarsal_3'), 'metatarsal_2': (SOLE, None), 'metatarsal_3': (SOLE, None)},
          LATERAL: {'calcaneus': (OUTER, 'cuboid'), 'cuboid': (OUTER, 'metatarsal_5'), 'metatarsal_4': (SOLE, None), 'metatarsal_5': (OUTER, None)}}      # (which way the band looks on each bone, and the next bone)
BAND = 0.0035       # m: half as wide as a band is along an arch


def arch(which):
    """A band along a longitudinal arch: on the bones of the edge of the foot along their lower inner (outer) side, on the others
    along the sole; it begins at the process of the calcaneal tuberosity on which the arch rests."""
    def rule(V, have):
        if (V.name, which) == ('calcaneus', MEDIAL):    # (straight up the hollow of its inner side to the front end of the shelf that carries the talus)
            foot, shelf = V.p[have('medial_process')], V.p[have('sustentaculum_tali')]; line = np.array([foot[(foot @ unit(np.array([0.7, -0.2, 0.6]))).argmax()], shelf[(shelf @ unit(np.array([0.6, -0.3, 0.7]))).argmax()]])
            return V.tidy(V.strip(V.onto(along(line, 0.0005)), BAND), hole=2e-5, largest=True), 0.001
        way, ahead = ARCHES[which][V.name]; o = V.p.mean(0); u = Solid.of(PAGE, ahead + '_r').p.mean(0) - o if ahead else np.linalg.svd(V.v - V.v.mean(0), full_matrices=False)[2][0]; u = unit(u * np.sign(u[2])); way = unit(way - way @ u * u)
        x = (V.p - o) @ u; low, high = np.percentile(x, [2, 98]); low = x[have('lateral_process')].max() - 0.004 if V.name == 'calcaneus' else low + (high - low) * {'talus': 0.62, 'cuboid': 0.25}.get(V.name, 0.03); line, faces = [], V.n @ way > 0.4
        for a in np.linspace(low, high, 24):
            q = V.p[(np.abs(x - a) < 0.0015) & faces]; line += [q[(q @ way).argmax()]] if len(q) else []
        return V.tidy(V.strip(V.onto(calmed(np.array(line), 3)), BAND) & (V.n @ way > 0), hole=2e-5, largest=True), 0.001
    return rule


def transverse_arch(V, have):
    """Two bands across the sole: over the cuneiforms and the cuboid, and over the bases of the metatarsals."""
    row = TARSUS if V.name in TARSUS else BASES; mid = {}
    for b in row:
        q = Solid.of(PAGE, b + '_r').p; mid[b] = q[q[:, 2] < (q[:, 2].min() + 0.016 if row is BASES else 1)].mean(0)
    q = np.array(list(mid.values())); u = np.linalg.svd((q - q.mean(0))[:, [0, 2]], full_matrices=False)[2][0]; ahead = np.array([-u[1], 0, u[0]]); ahead *= np.sign(ahead[2])
    return V.tidy((np.abs((V.p - mid[V.name]) @ ahead - (0.002 if row is TARSUS else -0.001)) < BAND) & V.even(V.n[:, 1] < -0.25, 0.002), piece=1e-5, hole=2e-5), 0.001       # (over a narrow fold of the sole as well)


def toe_tuft(V, have):
    """The very end of a toe's last bone: as much of its length as on the toes beside it."""
    d = unit(V.p[have('head')].mean(0) - V.p[have('base')].mean(0)); x = V.p @ d
    return x > x.max() - 0.175 * np.ptp(x), 0.0004


RULES = {'femur.body': femur_body, 'femur.anterior_surface': surface('lateral', 'medial'), 'femur.lateral_surface': surface('outer', 'lateral'), 'femur.medial_surface': surface('medial', 'inner'), 'femur.linea_aspera': linea_aspera, 'femur.linea_aspera_medial_lip': lip('medial'), 'femur.linea_aspera_lateral_lip': lip('lateral'),
         'femur.medial_supracondylar_line': supracondylar_line('inner'), 'femur.lateral_supracondylar_line': supracondylar_line('outer'), 'tibia.soleal_line': soleal_line,
         'femur.popliteal_surface': popliteal_surface, 'space.popliteal_fossa': popliteal_surface, 'femur.spiral_line': spiral_line,
         'femur.intercondylar_fossa': intercondylar_fossa, 'femur.intercondylar_line': intercondylar_line, 'metatarsal_1.tuberosity': tuberosity_of_first_metatarsal, 'tibia.tibial_tuberosity': tibial_tuberosity, 'tibia.medial_condyle': tibial_condyle(True), 'tibia.lateral_condyle': tibial_condyle(False),
         'tibia.anterior_intercondylar_area': intercondylar(True), 'tibia.posterior_intercondylar_area': intercondylar(False), 'tibia.medial_malleolus': medial_malleolus, 'tibia.malleolar_groove': tibial_malleolar_groove,
         'fibula.head': fibula_head, 'fibula.lateral_malleolus': lateral_malleolus, 'fibula.malleolar_fossa': malleolar_fossa, 'fibula.malleolar_groove': fibular_malleolar_groove, 'joint.inferior_tibiofibular': lower_tibiofibular,
         'patella.base': patella_base, 'talus.head': talus_part('head'), 'talus.neck': talus_part('neck'), 'talus.body': talus_part('body'), 'talus.talar_sulcus': talar_sulcus, 'talus.fhl_groove': talus_flexor_groove,
         'calcaneus.calcaneal_sulcus': calcaneal_sulcus, 'calcaneus.fhl_groove': calcaneus_flexor_groove, 'calcaneus.fibular_trochlea': fibular_trochlea, 'cuboid.fibularis_longus_groove': cuboid_groove, 'distal_phalanx_3.tuberosity': toe_tuft,
         MEDIAL: arch(MEDIAL), LATERAL: arch(LATERAL), TRANSVERSE: transverse_arch}
