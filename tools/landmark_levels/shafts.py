"""The borders and the surfaces of the long bones' shafts. The shaft of a long bone of arm or leg is a three-sided prism with
three borders and the three surfaces between them (VTT: the app's textbook, pages 76 to 78, 100, 103 and 105; GA: Gray's Anatomy,
1918; EL: Elsevier's Complete Anatomy; WP: Wikipedia).

A border is found as the line that stands out most on the way from one of its ends to the other and bends least: the model is
cut across every millimetre, and each cut says how far every place of its outline stands out over a straight edge laid on it.
Where something is fixed to a border (the membrane between two bones), that shows the way. The borders and their ends:

Humerus
  anterior border       from the front of the greater tubercle to the coronoid fossa; above, it is the crest of that tubercle (GA).
  medial border         from the lesser tubercle, whose crest is its upper part, to the medial epicondyle (GA).
  lateral border        from the back of the greater tubercle across the radial groove to the lateral epicondyle (GA).
  supracondylar ridges  the lower third of the last two, where they are sharp (GA): the lateral one as far up as the
                        brachioradialis arises from it.
Radius
  anterior border       from the lower end of the tuberosity, at first slanting outward, to the front of the styloid process (GA).
  posterior border      from the back of the neck to the back of the styloid process; clear in its middle third only (GA).
  interosseous border   the sharp one toward the ulna (VTT), from the back of the tuberosity to the notch for the ulna (GA).
Ulna
  anterior border       from the inner corner of the coronoid process to the front of the styloid process (GA).
  posterior border      an S right under the skin (VTT), from the back of the olecranon to the back of the styloid process (GA).
  interosseous border   the thin, sharp one toward the radius (VTT), from the supinator crest to the head (GA).
Femur                   its back border is the linea aspera (leg.py). The other two are faint (VTT):
  lateral border        from the lower front corner of the greater trochanter to the front of the lateral condyle (GA, EL).
  medial border         from the lower end of the intertrochanteric line to the front of the medial condyle (GA, EL).
Tibia
  anterior border       from the tuberosity to the front edge of the medial malleolus (GA, VTT).
  medial border         from the back of the medial condyle to the back edge of the medial malleolus (GA).
  interosseous border   the outer one, to which the membrane is fixed (GA, VTT), from the joint surface for the fibula to the top of
                        the fibular notch.
Fibula
  interosseous border   the inner one, to which the membrane is fixed (GA, VTT), from the neck to the top of the rough triangle
                        above the ankle.
  posterior border      from the back of the head to the groove behind the lateral malleolus (GA, EL).
  anterior border       from the front of the head to the front of the lateral malleolus; above the ankle it forks and takes the
                        malleolus between its limbs (GA, VTT). In its upper two thirds the model has no edge there: the wall
                        between the extensors and the fibular muscles, which is fixed to it (GA, EL), shows the way.
Surfaces                each is all of the shaft between two of the borders (GA, VTT, WP). Those of the femur stand in leg.py."""
import os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import along, calmed, soft, unit  # noqa: E402

EDGE = 0.004        # m: the straight edge laid on an outline reaches so far to either side
GRAIN = 0.0002      # m: the places on an outline lie so far apart
BEND = 4.0          # what a step of 1 mm aside from one cut to the next costs, in mm of standing out
PULL = 0.15         # what a way 1 mm beside the thing that shows it costs, the same
APART = 6.0         # mm: an edge keeps so far from the others
AWAY = 9.0          # what running along another edge costs
TURNS = 360         # the directions round the middle of a cut
WIDTHS = {**{f'{b}.{x}': 1.2 for b in ('radius', 'ulna') for x in ('anterior_border', 'posterior_border', 'interosseous_border')}, **{f'fibula.{x}': 1.2 for x in ('interosseous_crest', 'anterior_border', 'posterior_border')},
          **{f'femur.{x}_border': 1.5 for x in ('medial', 'lateral')}, **{f'humerus.{x}': 1.5 for x in ('anterior_border', 'medial_border', 'lateral_border', 'medial_supracondylar_ridge', 'lateral_supracondylar_ridge')},
          **{f'tibia.{x}_border': 1.6 for x in ('anterior', 'medial', 'interosseous')}}         # mm: half the width of a line


class Prism:
    """The shaft of a long bone, cut across every millimetre between two heights. where: for every cut and every direction round
    its middle the place on the bone, high: how far (m) it stands out there."""

    def __init__(self, V, low, top):
        self.V = V; y = V.p[:, 1]; mid = V.p[(y > low + (top - low) / 4) & (y < top - (top - low) / 4)]; self.o = mid.mean(0)
        self.up = np.linalg.svd(mid - self.o, full_matrices=False)[2][0]; self.up *= np.sign(self.up[1]); self.out = unit(np.array([-1.0, 0, 0]) + self.up[0] * self.up); self.front = np.cross(self.out, self.up); self.front *= np.sign(self.front[2])
        self.h = np.arange((low - self.o[1]) / self.up[1], (top - self.o[1]) / self.up[1], 0.001); self.mid, self.where, self.high = map(np.array, zip(*(self.cut(h) for h in self.h)))

    def cut(self, h):
        _, c, shape, to = max(self.V.cuts(self.o + self.up * h, self.up), key=lambda q: q[0]); q = np.asarray(shape.exterior.coords); q = np.column_stack([q, np.zeros(len(q)), np.ones(len(q))]) @ np.linalg.inv(to).T[:, :3]
        q = gaussian_filter1d(along(q, GRAIN)[:-1], 0.0006 / GRAIN, axis=0, mode='wrap'); m = round(EDGE / GRAIN); a, b = np.roll(q, m, 0), np.roll(q, -m, 0); way, d = unit(b - a), q - (a + b) / 2
        d -= (d * way).sum(1)[:, None] * way; high = np.linalg.norm(d, axis=1) * np.sign((d * (q - c)).sum(1)); turn = self.turn(q, c); k = np.argsort(turn); k = k[np.searchsorted(turn[k], np.arange(TURNS)).clip(0, len(q) - 1)]
        return c, q[k], high[k]

    def turn(self, p, c):
        """The direction (degrees, 0 outward, 90 to the front) in which places lie from a middle."""
        d = p - c; return np.degrees(np.arctan2(d @ self.front, d @ self.out)) % 360

    def row(self, p):
        """The cut that lies nearest to each place."""
        return np.clip(np.round(((p - self.o) @ self.up - self.h[0]) / 0.001).astype(int), 0, len(self.h) - 1)

    def edge(self, start, end, guide=None, beside=(), apart=APART):
        """The edge from one place to another (end: or a height, wherever it is there). guide: places that lie along it, beside:
        other edges, which it does not come near; apart: how near (mm)."""
        free = np.ndim(end) == 0; a = self.row(start[None])[0]; b = self.row(self.o[None] + self.up * (end - self.o[1]) / self.up[1])[0] if free else self.row(end[None])[0]; rows = np.arange(a, b - 1, -1)
        cost = -self.high * 1e3; size = np.linalg.norm(self.where - self.mid[:, None], axis=2).mean(1) * 1e3 * np.radians(1)          # (mm to a degree)
        off = lambda r, turn: ((np.arange(TURNS) - turn + 180) % 360 - 180) * size[r]           # noqa: E731    (mm from a direction, all round)
        for r in rows if guide is not None else ():
            q = guide[np.abs((guide - self.o) @ self.up - self.h[r]) < 0.0015]
            if len(q):
                cost[r] += PULL * np.minimum(off(r, self.turn(q.mean(0), self.mid[r])) ** 2, 100)
        for line in beside:
            i = (line - self.o) @ self.up
            for r in rows:
                k = np.abs(i - self.h[r]).argmin()
                if abs(i[k] - self.h[r]) < 0.003:
                    cost[r] += AWAY * np.maximum(1 - np.abs(off(r, self.turn(line[k], self.mid[r]))) / apart, 0)
        steps = np.arange(-12, 13); best = np.full(TURNS, np.inf); best[int(self.turn(start, self.mid[a])) % TURNS] = 0; back = []
        for r in rows[1:]:
            tries = np.array([np.roll(best, s) + BEND * (s * size[r]) ** 2 for s in steps]); k = tries.argmin(0); back.append(k); best = tries[k, np.arange(TURNS)] + cost[r]
        way = [best.argmin() if free else int(self.turn(end, self.mid[b])) % TURNS]
        for k in back[::-1]:
            way.append((way[-1] - steps[k[way[-1]]]) % TURNS)
        return self.V.onto(calmed(self.where[rows, way[::-1]], 5))

    def between(self, one, two):
        """The ground from one edge round to another (outward, front, inward, behind); beyond their ends they run on straight."""
        p = self.V.p; j = self.row(p); at = []
        for line in (one, two):
            i = self.row(line)[::-1]; w = np.degrees(np.unwrap(np.radians(self.turn(line, self.mid[self.row(line)]))))[::-1]; at.append(np.interp(j, i, w))
        d = p - self.mid[j]; turn = np.degrees(np.arctan2(d @ self.front, d @ self.out)); return (turn - at[0]) % 360 < (at[1] - at[0]) % 360


# ---------------------------------------------------------------- the bones
def low(q, by=0.0015):
    return q[q[:, 1] < q[:, 1].min() + by]


def top(q, by=0.0015):
    return q[q[:, 1] > q[:, 1].max() - by]


def middle(q):
    """The middle of a strip that runs down a bone, from above down."""
    rows = [q[np.abs(q[:, 1] - y) < 0.0008] for y in np.arange(q[:, 1].max(), q[:, 1].min(), -0.001)]; return np.array([r.mean(0) for r in rows if len(r)])


def rim(V, name):
    """The places of a bone that the edge of a membrane comes nearest to."""
    m = soft({'forearm': 'upper_limb', 'leg': 'lower_limb'}[name], f'lig.interosseous_membrane_{name}'); d, i = V.tree_of_places.query(m); out = []
    for h in np.arange(m[:, 1].min(), m[:, 1].max(), 0.001):
        k = np.where((np.abs(m[:, 1] - h) < 0.0008) & (d < 0.008))[0]; out += [V.p[i[k[np.argsort(d[k])[:3]]]].mean(0)] if len(k) else []
    return np.array(out)


def seam(S, page, one, two, apart=0.002):
    """The places of a shaft where two groups of muscles meet on it: the wall between them is fixed there."""
    a, b = (cKDTree(np.vstack([soft(page, f'muscle.{n}') for n in names])) for names in (one, two)); far = np.array([np.maximum(a.query(q)[0], b.query(q)[0]) for q in S.where])
    k = far.argmin(1); r = np.where(far.min(1) < apart)[0]; return S.where[r, k[r]]


def shaft(V, foot, head):
    lo, hi = V.v[:, 1].min(), V.v[:, 1].max(); return Prism(V, lo + foot * (hi - lo), lo + head * (hi - lo))


def humerus(V, get):
    S = shaft(V, 0.07, 0.93); outer, inner = get('greater_tubercle'), get('lesser_tubercle'); back = low(outer, 0.010); rough, smooth = get('crest_of_greater_tubercle'), get('crest_of_lesser_tubercle')
    front = S.edge(top(rough).mean(0), top(get('coronoid_fossa')).mean(0), rough); inside = S.edge(top(smooth).mean(0), top(get('medial_epicondyle')).mean(0), smooth, beside=(front,))
    return S, {'anterior': front, 'medial': inside, 'lateral': S.edge(back[back[:, 2].argmin()], top(get('lateral_epicondyle')).mean(0), beside=(front, inside))}


def radius(V, get):
    S = shaft(V, 0.06, 0.93); knob, neck, tip = get('radial_tuberosity'), low(get('neck'), 0.004), top(get('styloid_process'), 0.003); lower = low(knob, 0.010); foot = low(knob, 0.003)
    inside = S.edge(lower[lower[:, 2].argmin()], top(get('ulnar_notch')).mean(0), rim(V, 'forearm')); front = S.edge(foot[foot[:, 2].argmax()], tip[tip[:, 2].argmax()], beside=(inside,))
    return S, {'interosseous': inside, 'anterior': front, 'posterior': S.edge(neck[neck[:, 2].argmin()], tip[tip[:, 2].argmin()], beside=(inside, front))}


def ulna(V, get):
    S = shaft(V, 0.03, 0.92); elbow, tip, ring = get('olecranon'), top(get('styloid_process'), 0.003), get('articular_circumference'); elbow = low(elbow, 0.008)
    crest = middle(get('supinator_crest')); outside = S.edge(crest[-1], top(ring[ring[:, 0] < np.median(ring[:, 0])]).mean(0), rim(V, 'forearm')); back = S.edge(elbow[elbow[:, 2].argmin()], tip[tip[:, 2].argmin()], beside=(outside,))
    return S, {'interosseous': outside, 'crest and interosseous': np.vstack([crest, outside]), 'posterior': back, 'anterior': S.edge(low(get('sublime_tubercle')).mean(0), tip[tip[:, 2].argmax()], beside=(outside, back))}


def tibia(V, get):
    S = shaft(V, 0.04, 0.95); ankle = top(get('medial_malleolus'), 0.004); knee = low(get('medial_condyle'), 0.007); facet = low(get('fibular_articular_facet'), 0.005)
    front = S.edge(low(get('tibial_tuberosity')).mean(0), ankle[ankle[:, 2].argmax()]); inside = S.edge(knee[(knee[:, 0] - knee[:, 2]).argmax()], ankle[ankle[:, 2].argmin()], seam(S, 'lower_limb', ('popliteus',), ('semitendinosus', 'gracilis', 'sartorius')), beside=(front,))
    return S, {'anterior': front, 'medial': inside, 'interosseous': S.edge(facet[facet[:, 2].argmax()], top(get('fibular_notch')).mean(0), rim(V, 'leg'), beside=(front, inside))}


def fibula(V, get):
    S = shaft(V, 0.05, 0.93); neck, knob = low(get('neck'), 0.003), low(get('head'), 0.004); ankle, groove = get('lateral_malleolus'), top(get('malleolar_groove'), 0.003)
    inside = S.edge(neck[(neck[:, 0] / 2 + neck[:, 2]).argmax()], top(get('joint.inferior_tibiofibular@fibula_r')).mean(0)[1], rim(V, 'leg')); back = S.edge(knob[knob[:, 0].argmin()], groove[groove[:, 0].argmax()], beside=(inside,))
    wall = seam(S, 'lower_limb', ('extensor_digitorum_longus',), ('fibularis_longus', 'fibularis_brevis')); foot = ankle[abs(ankle[:, 1] - S.mid[0][1] - 0.004) < 0.004]
    front = S.edge(knob[knob[:, 2].argmax()], foot[foot[:, 2].argmax()], wall[wall[:, 1] > third(V)], beside=(inside, back), apart=4)
    fork = front[np.abs(front[:, 1] - V.v[:, 1].min() - 0.17 * np.ptp(V.v[:, 1])).argmin()]; limb = S.edge(fork, foot[(foot[:, 0] + foot[:, 2]).argmin()], beside=(front[front[:, 1] < fork[1] - 0.008],))
    return S, {'interosseous': inside, 'posterior': back, 'anterior': front, 'outer limb': limb, 'anterior and outer limb': np.vstack([front[front[:, 1] > fork[1]], limb])}


def femur(V, get):
    S = shaft(V, 0.085, 0.86); knob, line = low(get('greater_trochanter'), 0.010), low(get('intertrochanteric_line'), 0.003).mean(0); hollow = get('patellar_surface'); corner = lambda way: hollow[(hollow[:, 1] + way * hollow[:, 0]).argmax()]       # noqa: E731
    outside = S.edge(knob[knob[:, 2].argmax()], corner(-0.7)); return S, {'lateral': outside, 'medial': S.edge(line, corner(0.7), beside=(outside,))}


BONES = {f.__name__: f for f in (humerus, radius, ulna, femur, tibia, fibula)}


def edges(V, have):
    """A bone's shaft and its edges by name, each from above down (found once)."""
    if not hasattr(V, 'edges'):
        V.edges = BONES[V.name](V, lambda name: V.p[have(name)])
    return V.edges


def border(*names, upto=None):
    """upto: how high (m) it reaches."""
    def rule(V, have):
        lines = [edges(V, have)[1][n] for n in names]; return [q if upto is None else q[q[:, 1] < upto(V)] for q in lines], None
    return rule


def face(one, two, bare=()):
    """bare: landmarks that are no part of it."""
    def rule(V, have):
        S, lines = edges(V, have); return have('body') & S.between(lines[one], lines[two]) & ~have(*bare), 0.0008
    return rule


def third(V):
    return V.v[:, 1].min() + np.ptp(V.v[:, 1]) / 3


def brachioradialis(V):
    return V.p[V.near(soft('upper_limb', 'muscle.brachioradialis'), 0.0015), 1].max()


ARM = {**{f'humerus.{n}_border': border(n) for n in ('anterior', 'medial', 'lateral')}, 'humerus.medial_supracondylar_ridge': border('medial', upto=third), 'humerus.lateral_supracondylar_ridge': border('lateral', upto=brachioradialis),
       'humerus.anterolateral_surface': face('lateral', 'anterior'), 'humerus.anteromedial_surface': face('anterior', 'medial'), 'humerus.posterior_surface': face('medial', 'lateral'),
       **{f'{b}.{n}_border': border(n) for b in ('radius', 'ulna') for n in ('anterior', 'posterior', 'interosseous')},
       'radius.anterior_surface': face('anterior', 'interosseous', ('radial_tuberosity',)), 'radius.posterior_surface': face('interosseous', 'posterior', ('radial_tuberosity',)), 'radius.lateral_surface': face('posterior', 'anterior'),
       'ulna.anterior_surface': face('crest and interosseous', 'anterior'), 'ulna.medial_surface': face('anterior', 'posterior'), 'ulna.posterior_surface': face('posterior', 'crest and interosseous')}
LEG = {**{f'femur.{n}_border': border(n) for n in ('medial', 'lateral')}, **{f'tibia.{n}_border': border(n) for n in ('anterior', 'medial', 'interosseous')}, 'fibula.interosseous_crest': border('interosseous'), 'fibula.anterior_border': border('anterior', 'outer limb'), 'fibula.posterior_border': border('posterior'),
       'fibula.lateral_surface': face('posterior', 'anterior and outer limb'), 'fibula.medial_surface': face('anterior', 'interosseous'), 'fibula.posterior_surface': face('interosseous', 'posterior', ('joint.inferior_tibiofibular@fibula_r',)),
       'tibia.lateral_surface': face('interosseous', 'anterior'), 'tibia.medial_surface': face('anterior', 'medial'), 'tibia.posterior_surface': face('medial', 'interosseous')}
