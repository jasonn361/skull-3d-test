"""Landmarks of the arm bones: painted by the shape of the bone and by what lies on it or is fixed to it in the app's own
model, within the limits the sources give (GA: Gray's Anatomy, 1918; OS: OpenStax, Anatomy and Physiology 2e, chapter 8; TM:
TeachMeAnatomy; WP: Wikipedia; RP: Radiopaedia).

Clavicle
  ends                  all that the shaft leaves on either side: it "can be divided into a sternal end, a shaft and an
                        acromial end" (TM, WP).
  costal tuberosity     the rough oval below the sternal end where the costoclavicular ligament is fixed, rather more than
                        2 cm long (GA, TM).
  subclavian groove     the rest of the lower surface as far as the conoid tubercle: where the subclavius is fixed (GA, WP).
  trapezoid line        from the conoid tubercle forward and outward to where the trapezoid ligament ends (GA, WP).
Scapula
  acromion              the flat free end of the spine, from the acromial angle on, both faces (GA, TM).
  coracoid process      the whole hook, from its broad base on the upper part of the neck: between the scapular notch and the
                        top of the glenoid cavity (GA, TM).
  lateral angle         the thick head that carries the glenoid cavity, up to where it narrows (GA, WP).
  neck                  the narrower part next to it, all round, as far as the notch between spine and glenoid cavity is deep
                        (GA, WP).
  supraspinous fossa    the hollow of the back above the spine, filled by the supraspinatus, as far out as the scapular and
                        the spinoglenoid notch (GA, RP).
  infraspinous fossa    all of the back below the spine's free edge, the spine's lower face too, between the borders and as far
                        out as the neck (GA, TM).
  posterior surface     both fossae and the spine between them, up to the borders and the neck (GA, TM).
Humerus
  tubercles             what stands between the anatomical neck and the growth line, which the model shows, on either side of
                        the groove for the biceps: the greater one outside, as far back as the teres minor is inserted, the
                        lesser one in front (GA, TM).
  their groove          between the two lips, down to near where the upper third of the bone ends; the long head of the biceps
                        lies in it, and the latissimus is inserted on its floor (GA, WP).
  crests of the tubercles   its two lips: the outer one down to the front edge of the deltoid tuberosity, as far as the pectoralis
                        major is inserted, the inner one as far as the teres major is (GA, WP).
  deltoid tuberosity    the rough V on the outer side where the deltoid ends (GA, OS). How far down: the deltoid's insertion
                        begins 87.6 mm below the cuff's (PMC7738573) and is 97 mm long over all, its tip 158 mm below the
                        greater tubercle (Klepps et al., 16424805).
  radial groove         where the radial nerve lies against the back of the bone: from the inner border at 40 to 47 % of the
                        way from the acromion to the lateral epicondyle to the outer border at 58 to 61 % (PMC10065362, with
                        Cho et al.; Gerwin et al.). The model's own nerve crosses at 43 and 63 %.
  medial epicondyle     the knob that stands out beyond the trochlea, from the lower end of the ridge above it on (GA, TM).
  ulnar groove          behind it, where the ulnar nerve runs (GA, TM).
  fossae                the three hollows above the joint surfaces, as far as the bone sinks in (GA, TM).
Radius
  head, neck            the disc on top, and the narrow part between it and the radial tuberosity, all round (GA, OS); the
                        shaft begins where the neck ends.
  facet of the head     the shallow cup on top for the capitulum, up to the edge where the top turns into the side (GA, TM).
  circumference         the side of the head, all round: it turns in the radial notch and the annular ligament (GA, WP).
  radial tuberosity     the whole rise below the neck on the inner side: its back half takes the biceps tendon, its front half
                        a bursa (GA, TM). In the model it is 23 mm long, as in life (19.7 to 22 mm: PubMed 17055747,
                        10.4103/2319-4170.151033).
  pronator tuberosity   the rough place in the middle of the outer surface where the pronator teres ends (GA;
                        10.1007/s12565-017-0413-y).
  styloid process       the cone in which the outer side runs out below the inner corner of the joint surface (GA, TM).
  extensor grooves      the furrows on the back and the outer side of the lower end where the extensor tendons lie, on both
                        sides of the dorsal tubercle (GA, RP).
Ulna
  olecranon             all of the upper end behind and above the middle of the trochlear notch (GA, TM).
  coronoid process      the three-sided rise in front, from the middle of that notch down to the tuberosity (GA, TM).
  supinator crest       the ridge that runs down from the back edge of the radial notch as far as the supinator arises from it
                        (GA, WP).
Hand
  hook of the hamate    the whole hook, down to where it widens into the bone (GA, WP).
  carpal tunnel         its walls and floor: what the wrist bones turn to the long flexor tendons, from the pisiform and the
                        scaphoid down to the hook of the hamate and the trapezium, without their joint surfaces (GA, OS).
  snuffbox              its floor: what the scaphoid and the trapezium turn to the gap between the tendon of the long
                        extensor of the thumb and those of the short extensor and the long abductor, without their joint
                        surfaces (GA, RP)."""
import os, sys
from functools import lru_cache
import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import VIEWS, Solid, along, cKDTree, calmed, soft, unit  # noqa: E402

PAGE = 'upper_limb'
TOUCH = 0.0015      # m: a muscle or a ligament is fixed to the bone that lies this near to it
LIP = 0.0024        # m: half the width of the crest along either lip of the groove for the biceps
CARPUS = ('scaphoid_r', 'lunate_r', 'triquetrum_r', 'pisiform_r', 'trapezium_r', 'trapezoid_r', 'capitate_r', 'hamate_r')
PALM = tuple(f'metacarpal_{i}_r' for i in range(1, 6))
TURNS = (-0.2384, 1.0873, -0.0313), (-0.014, 0.996, 0.083)      # the middle of the head of the radius and the axis it turns about (as in tools/cartilage/joints_upper_limb.py)


def cloud(name, step=0.0007):
    return soft(PAGE, name, step)


def course(points, heights, half=0.0008):
    """The middle of a long part (a tendon, a nerve) at these heights."""
    return np.array([points[np.abs(points[:, 1] - y) < half].mean(0) for y in heights])


def met(part, o, d, reach, others):
    """Where rays first meet one bone before any of these others, turned to them: the places."""
    t = {}; turned = None
    for b in others:
        S = Solid.of(PAGE, b); t[b], k = S.cast(o, d)
        if b == part:
            T = S.v[S.f[np.maximum(k, 0)]]; turned = (unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])) * d).sum(1) < -0.25
    ok = (t[part] < reach) & (t[part] <= np.min(list(t.values()), axis=0)) & turned
    return o[ok] + d[ok] * t[part][ok, None]


# ---------------------------------------------------------------- clavicle
def clavicle_end(inner):
    def rule(V, have):
        body = have('body'); x = V.p[:, 0]; return ~body & ((x > np.median(x[body])) == inner), 0.001
    return rule


def costal_tuberosity(V, have):
    return V.even(V.grown(V.near(cloud('lig.costoclavicular'), TOUCH), 0.0045) & (V.n[:, 1] < -0.2), 0.002), 0.0015


def subclavian_groove(V, have):
    return V.even(V.tidy(V.near(cloud('muscle.subclavius'), TOUCH) & ~have('costal_tuberosity', 'conoid_tubercle'), hole=1e-4, largest=True), 0.002), 0.0015


def trapezoid_line(V, have):
    end = V.p[V.near(cloud('lig.trapezoid'), TOUCH)]; x = end[:, 0]; ring = lambda a: end[np.abs(x - a) < 0.001].mean(0)      # noqa: E731
    line = V.joined(V.p[have('conoid_tubercle')].mean(0)[None], *[V.onto(ring(a)[None]) for a in np.linspace(x.max() - 0.001, x.min() + 0.001, 8)])
    return V.strip(line, 0.0022), 0.001


# ---------------------------------------------------------------- scapula
class Blade:
    """The outer corner of the scapula: what its parts are measured from."""

    def __init__(self, V, have):
        self.V = V; cup = have('glenoid_cavity'); self.c = V.p[cup].mean(0); g = np.linalg.svd(V.p[cup] - self.c, full_matrices=False)[2][2]
        self.out = g * np.sign(g @ V.n[cup].mean(0)); self.deep = -(V.p - self.c) @ self.out            # (which way the cavity looks, how far behind its rim each point lies)

    def hook(self, have):
        """The coracoid process, off the neck between the scapular notch and the top of the glenoid cavity."""
        V = self.V; notch, top = V.p[have('suprascapular_notch')], V.p[have('supraglenoid_tubercle')].mean(0); a = notch[(notch @ self.out).argmax()]; b = top + 0.0015 * unit(top - self.c)
        beak = V.p[have('coracoid_process')]; tip = beak[beak[:, 2].argmax()]; root = V.course(tip, [0.35, 0.2, -1.0], 0.002)[-1]; way = root - (self.c - 0.015 * self.out); across = unit(b - a)
        return V.beyond(a, unit(way - way @ across * across), tip, (V.p - notch.mean(0)) @ unit(V.p[have('superior_angle')].mean(0) - a) < 0)

    def roof(self, have):
        """The acromion: off the spine across the plate from the acromial angle to the nearest place of its other edge."""
        V = self.V; angle, facet = V.p[have('acromial_angle')].mean(0), V.p[have('clavicular_facet')].mean(0); far = V.p - angle; d = np.linalg.norm(far, axis=1)
        edge = np.where((d > 0.018) & (d < 0.045) & ((far * V.n).sum(1) > 0.75 * d) & (V.p[:, 1] > V.p[have('spinoglenoid_notch'), 1].max()))[0]; inner = V.p[edge[d[edge].argmin()]]
        flat = V.near(((angle + inner) / 2)[None], 0.012) & (V.n[:, 1] > 0.5); way = unit(np.cross(inner - angle, V.n[flat].mean(0))); return V.beyond(angle, way * np.sign(way @ (facet - angle)), facet)


HEAD, NECK = 0.006, 0.018       # m behind the glenoid cavity: where its head ends, where its neck does


def head_of_scapula(V, have):
    S = Blade(V, have); return V.tidy((S.deep < HEAD) & ~S.hook(have) & V.near(S.c[None], 0.028), hole=5e-5, largest=True), 0.0015


def scapula_neck(V, have):
    S = Blade(V, have); bay = V.p[have('spinoglenoid_notch')]; bay = bay[(bay @ S.out).argmin()]; way = unit(bay - (S.c - 0.016 * S.out))              # (what lies behind the bay is the spine's root)
    return V.tidy((S.deep > HEAD) & (S.deep < NECK) & ~S.hook(have) & ((V.p - bay) @ way < 0.001) & V.near(S.c[None], 0.045), piece=3e-5, hole=3e-5), 0.0015


def supraspinous_fossa(V, have):
    muscle = cloud('muscle.supraspinatus', 0.001); d, i = cKDTree(muscle).query(V.p); looks = (((muscle[i] - V.p) * V.n).sum(1) > 0.3 * d) & (d < 0.010) | (d < 0.003)
    notch, neck = (V.p[have(n)].mean(0) for n in ('suprascapular_notch', 'spinoglenoid_notch')); inner = V.p[V.p[:, 0].argmax()]
    way = unit((notch + neck) / 2 - inner); inside = (V.p - np.where(((V.p - notch) ** 2).sum(1)[:, None] < ((V.p - neck) ** 2).sum(1)[:, None], notch, neck)) @ way < 0.002
    return V.even(V.tidy(looks & (V.n[:, 2] < 0.5) & inside & ~have('spine'), hole=2e-4, largest=True), 0.003), 0.002


def back_of_blade(V, have):
    """The back of the scapula off its neck, without the coracoid process and the acromion: how far each point faces back, and
    which points belong to it."""
    S = Blade(V, have); way = -unit(V.n[have('costal_surface')].mean(0)); return V.n @ way, (S.deep > NECK) & ~scapula_neck(V, have)[0] & ~S.hook(have) & ~S.roof(have)


def infraspinous_fossa(V, have):
    muscle = cloud('muscle.infraspinatus', 0.001); d, i = cKDTree(muscle).query(V.p); looks = (((muscle[i] - V.p) * V.n).sum(1) > 0.3 * d) & (d < 0.012) | (d < 0.003)
    spine = have('spine'); edge = V.p[spine]; x = np.arange(edge[:, 0].min(), edge[:, 0].max(), 0.002); y = np.interp(V.p[:, 0], x, [np.median(edge[np.abs(edge[:, 0] - a) < 0.0015][:, 1]) for a in x])
    faces, on = back_of_blade(V, have); m = (looks | (faces > 0.25)) & (faces > -0.2) & on & (V.p[:, 1] < y) & ~have('lateral_border', 'medial_border', 'inferior_angle')
    return V.even(V.tidy(V.tidy(m | spine, hole=6e-4) & ~spine, largest=True), 0.003), 0.002


def posterior_surface(V, have):
    faces, on = back_of_blade(V, have); parts = infraspinous_fossa(V, have)[0] | supraspinous_fossa(V, have)[0] | have('spine')
    return V.even(V.tidy(parts | (faces > 0.25) & on, hole=4e-4, largest=True), 0.002), 0.0015


# ---------------------------------------------------------------- humerus
class Groove:
    """The groove between the tubercles: its two lips, the line along each from the anatomical neck down."""

    def __init__(self, V):
        self.V, self.top = V, V.v[:, 1].max() - 0.006; up, lips = np.array([0, 1.0, 0]), []
        for y in np.arange(self.top, self.top - 0.056, -0.001):             # (while it is a hollow: where a straight edge laid over it would touch)
            for _, _, shape, to in V.cuts(V.p[np.abs(V.p[:, 1] - y) < 0.001].mean(0) * [1, 0, 1] + y * up, up):
                c = np.asarray(shape.exterior.coords); c = (np.linalg.inv(to) @ np.column_stack([c, np.zeros(len(c)), np.ones(len(c))]).T).T[:, [0, 2]]; h = shapely.Polygon(c)
                for q in shapely.get_parts(h.convex_hull.difference(h)):
                    q = np.asarray(q.exterior.coords); far = np.linalg.norm(q[:, None] - q[None], axis=2); a, b = sorted(q[list(np.unravel_index(far.argmax(), far.shape))].tolist())
                    if h.centroid.y < min(a[1], b[1]) and 0.008 < b[0] - a[0] < 0.020 and (not lips or abs(a[0] - lips[-1][0][0]) < 0.004):
                        lips.append(([a[0], y, a[1]], [b[0], y, b[1]]))
        self.lips = []
        for k, muscle in enumerate(('pectoralis_major', 'teres_major')):    # (then the front is flat, and the lips are its two edges as far as the muscles fastened to them go)
            on = V.p[V.near(cloud(f'muscle.{muscle}'), TOUCH)]; low = on[on[:, 1] < on[:, 1].min() + 0.002]; line = calmed(np.array(lips)[:, k], 3)
            edge = V.ridge(V.onto(np.linspace(line[-1], low[low[:, 2].argmax()], 20)), side=0.007, reach=0.004); self.lips.append(V.onto(calmed(along(np.vstack([line, edge[3:]]), 0.001), 6)))

    def crest(self, k, bare):
        return self.V.even(self.V.strip(self.lips[k], LIP) & ~bare, 0.001), 0.001

    def floor(self, bare):
        V = self.V; y = V.p[:, 1]; out, inn = (np.interp(y, q[::-1, 1], q[::-1, 0]) for q in self.lips)
        on = (V.p[:, 0] > out) & (V.p[:, 0] < inn) & (V.n[:, 2] > 0.2) & (y < self.top) & (y > max(q[:, 1].min() for q in self.lips)) & ~bare
        return V.even(V.tidy(on & ~V.strip(self.lips[0], LIP) & ~V.strip(self.lips[1], LIP), largest=True), 0.0015), 0.001


@lru_cache(None)
def groove(V):
    return Groove(V)


def tubercle(outer):
    def rule(V, have):
        top = V.v[:, 1].max(); M = V.mesh; k = np.flatnonzero(~M.face_adjacency_convex & (M.face_adjacency_angles > np.radians(35))); e = M.vertices[M.face_adjacency_edges[k]]
        y = e.mean(1)[:, 1] - top; q = np.concatenate([np.linspace(a, b, 8) for a, b in e[(y < -0.024) & (y > -0.043)]])             # (the growth line: a sharp furrow round the bone)
        c = q.mean(0); n = np.linalg.svd(q - c, full_matrices=False)[2][2]; over = (V.p - c) @ (n * np.sign(n[1])); ring = V.p[have('surgical_neck')].mean(0)
        turn = lambda p: np.arctan2(p[:, 2] - ring[2], ring[0] - p[:, 0])       # noqa: E731    (round the shaft: 0 outside, a quarter turn in front)
        bed = groove(V).floor(have('head', 'anatomical_neck'))[0]; mid = np.median(turn(V.p[bed & (over > 0)])); w = turn(V.p); free = ~have('head', 'anatomical_neck') & ~bed
        if not outer:
            return V.even(V.tidy(free & (over > 0) & (w > mid) & (w < mid + np.radians(110)), hole=3e-5, largest=True), 0.0015), 0.001
        minor = V.near(cloud('muscle.teres_minor'), TOUCH) & (over > -0.005) & free; back = np.percentile(w[minor], 3)
        return V.even(V.tidy(free & ((over > 0) | minor) & (w < mid) & (w > back), hole=3e-5, largest=True), 0.0025), 0.0015
    return rule


def crest(k):
    return lambda V, have: groove(V).crest(k, have('head', 'anatomical_neck') | tubercle(k == 0)(V, have)[0])


def deltoid_tuberosity(V, have):
    top = V.v[:, 1].max(); y = V.p[:, 1]
    return V.even(V.tidy(V.near(cloud('muscle.deltoid'), TOUCH) & (y < top - 0.081), hole=1e-4, largest=True), 0.004), 0.003


def radial_groove(V, have):
    nerve = cloud('nerve.radial'); acromion = Solid.of(PAGE, 'scapula_r').p; acromion = acromion[acromion[:, 0].argmin()]; low = V.p[V.p[:, 1] < V.v[:, 1].min() + 0.045]
    long = np.linalg.norm(acromion - low[low[:, 0].argmin()]); y = acromion[1] - long * np.arange(0.42, 0.625, 0.005)
    line = V.p[V.tree_of_places.query(course(nerve, y))[1]]                 # (the nerve's way as it lies on the bone)
    return V.even(V.strip(line, 0.0045) & ~have('deltoid_tuberosity'), 0.002), 0.002


def medial_epicondyle(V, have):
    end = V.p[V.p[:, 1] < V.v[:, 1].min() + 0.05]; tip = end[end[:, 0].argmax()]; y = np.arange(tip[1], tip[1] + 0.025, 0.0005); x = np.array([V.p[np.abs(V.p[:, 1] - h) < 0.0006, 0].max() for h in y])
    k = (x - np.interp(y, y[[0, -1]], x[[0, -1]])).argmin(); lip = V.p[have('trochlea'), 0].max(); by = V.p[np.abs(V.p[:, 0] - lip - 0.0025) < 0.0005, 1].min()        # (above: where the border bends out, below: beside the trochlea)
    way = unit(np.array([y[k] - by, lip + 0.0025 - x[k], 0])); return V.beyond(np.array([x[k], y[k], 0]), way, tip), 0.0012


def ulnar_groove(V, have):
    knob = medial_epicondyle(V, have)[0]; y = V.p[knob, 1]; nerve = course(cloud('nerve.ulnar'), np.arange(y.min() + 0.001, y.max(), 0.001)); line = V.trough(V.onto(nerve), side=0.006, size=0.006)
    return V.even(V.tidy(V.strip(line, 0.003) & (V.n[:, 2] < 0.3), largest=True), 0.0015), 0.001


def fossa(view, wide, deep, over):
    """One of the three hollows above the joint surfaces: over which of them, how wide and deep it is at least."""
    def rule(V, have):
        d, face = np.array(VIEWS[view][0]), have(over); y, x = V.p[face & (V.n @ d > 0.3), 1].max(), V.p[face, 0]
        among = (V.p[:, 1] > y - 0.003) & (V.p[:, 1] < y + 0.025) & (V.p[:, 0] > x.min() - 0.003) & (V.p[:, 0] < x.max() + 0.003) & ~have('trochlea', 'capitulum')
        return V.even(V.tidy(V.pit(view, wide, deep, among), hole=1e-4, largest=True), 0.0015), 0.001
    return rule


# ---------------------------------------------------------------- radius
class Top:
    """The upper end of the radius: how thick it is along its own axis, and so where neck and tuberosity end; and which points
    are the head's: those above the place where the bone, cut across the axis the head turns about, is half way between the
    narrowest of the neck and the widest of the head."""

    def __init__(self, V):
        self.V = V; at, up = np.array(TURNS[0]), unit(np.array(TURNS[1])); foot = V.p[np.abs(V.p[:, 1] - V.v[:, 1].max() + 0.026) < 0.0008].mean(0)
        self.axis = unit(at - foot); d = V.p - foot; self.s = d @ self.axis; self.off = np.linalg.norm(d - self.s[:, None] * self.axis, axis=1)
        h = np.arange(-0.022, 0.016, 0.0005); r = np.array([self.off[np.abs(self.s - k) < 0.0008].mean() for k in h]); r[h < 0] = [self.thick(self.s, self.axis, k) for k in h[h < 0]]
        thin = r.argmin(); rise = r[:thin].argmax(); self.thin = r[thin]                    # (the narrowest place of the neck, the widest below it)
        self.high = h[thin - (r[thin::-1] > r[thin] + (r[rise] - r[thin]) / 4).argmax()]; self.low = 2 * h[rise] - self.high
        s = (V.p - at) @ up; h = np.arange(-0.012, 0.0005, 0.0005); r = np.array([self.thick(s, up, k) for k in h]); thin = r.argmin(); half = thin + (r[thin:] > (r[thin] + r[thin:].max()) / 2).argmax()
        self.head = s > np.interp((r[thin] + r[thin:].max()) / 2, r[half - 1:half + 1], h[half - 1:half + 1]); self.top = self.head & (V.n @ up > 0.5)

    def thick(self, s, axis, k):
        q = self.V.p[np.abs(s - k) < 0.0008]; q = q - q.mean(0); return np.linalg.norm(q - (q @ axis)[:, None] * axis, axis=1).mean()


def radius_head(V, have):
    return Top(V).head, 0.0008


def radius_cup(V, have):
    return V.even(V.tidy(Top(V).top, hole=5e-5, largest=True), 0.002), 0.0008


def radius_rim(V, have):
    return Top(V).head & ~radius_cup(V, have)[0], 0.0008


def radius_neck(V, have):
    T = Top(V); return ~T.head & (T.s > T.high), 0.0008


def radius_body(V, have):
    T = Top(V); body = have('body'); return body | (T.s < T.high) & (V.p[:, 1] > np.median(V.p[body, 1])), 0.0008


def radial_tuberosity(V, have):
    T = Top(V); ring = lambda k: V.p[np.abs(T.s - k) < 0.0008].mean(0); a, b = ring(T.high), ring(T.low - 0.004); t = (T.s - T.low + 0.004) / (T.high - T.low + 0.004)       # noqa: E731
    d = V.p - b - (a - b) * t[:, None]; out = np.linalg.norm(d - (d @ T.axis)[:, None] * T.axis, axis=1) - T.thin; tendon = V.near(cloud('muscle.biceps_brachii'), TOUCH)
    return V.even(V.tidy(((out > 0.0018) & (V.n[:, 0] > -0.2) | tendon) & (T.s > T.low) & (T.s < T.high), hole=5e-5, largest=True), 0.0025), 0.0015


def pronator_tuberosity(V, have):
    y = V.p[:, 1]; low, high = V.v[:, 1].min(), V.v[:, 1].max(); third = (high - low) / 3
    return V.even(V.tidy(V.near(cloud('muscle.pronator_teres'), TOUCH) & (y > low + third) & (y < high - third), hole=1e-4, largest=True), 0.003), 0.002


def radial_styloid(V, have):
    face = V.p[have('carpal_articular_surface')]; corner = face[face[:, 0] > np.percentile(face[:, 0], 97), 1].mean(); tip = V.p[V.p[:, 1].argmin()]
    way = unit(np.array([1.0, 1.0, 0])); return V.beyond(tip + way * 0.75 * (corner - tip[1]), -way, tip) & ~have('carpal_articular_surface'), 0.001


def extensor_grooves(V, have):
    tendons = np.concatenate([cloud(f'muscle.{n}') for n in ('extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'extensor_pollicis_longus', 'extensor_digitorum', 'extensor_indicis', 'abductor_pollicis_longus', 'extensor_pollicis_brevis')])
    knob = V.p[have('dorsal_tubercle'), 1]; m = V.looks_at(tendons, 0.005, 0.3, touch=0.0015) & (V.p[:, 1] < knob.max() + 0.004) & ~have('dorsal_tubercle', 'styloid_process', 'carpal_articular_surface', 'ulnar_notch')
    return V.even(V.tidy(m, piece=3e-5, hole=5e-5), 0.002), 0.001


# ---------------------------------------------------------------- ulna
class Hook:
    """The upper end of the ulna: the middle of the trochlear notch, the tuberosity."""

    def __init__(self, V, have):
        notch = V.p[have('trochlear_notch')]; beak, lip = notch[notch[:, 1].argmax()], notch[notch[:, 2].argmax()]; bow = unit(np.cross(lip - beak, [1.0, 0, 0])); bow *= np.sign((beak - notch.mean(0)) @ bow) or 1
        deep = notch @ bow; self.mid = notch[deep < np.percentile(deep, 3)].mean(0) if deep.mean() < (beak @ bow) else notch[deep > np.percentile(deep, 97)].mean(0)
        self.beak, self.lip = beak, lip; y = V.p[:, 1]; low = y[have('body')].max(); ring = lambda h: V.p[np.abs(y - h) < 0.0008].mean(0); self.up = unit(ring(low - 0.002) - ring(low - 0.04))       # noqa: E731


def olecranon(V, have):
    S = Hook(V, have); return V.beyond(S.mid, S.up, S.beak), 0.001


def coronoid_process(V, have):
    S = Hook(V, have); rough = V.p[have('tuberosity')]; low = rough[rough[:, 1] > rough[:, 1].max() - 0.002].mean(0); run = low - S.mid; way = np.cross(run, [1.0, 0, 0]); way = unit(way * np.sign(way[2]))
    return V.beyond(S.mid, way, S.lip) & ~olecranon(V, have)[0], 0.001


def supinator_crest(V, have):
    muscle = V.p[V.near(cloud('muscle.supinator'), TOUCH)]; notch = V.p[have('radial_notch')]; start = notch[(notch @ unit(np.array([0, -0.6, -1.0]))).argmax()]; end = muscle[muscle[:, 1] < muscle[:, 1].min() + 0.001].mean(0)
    line = V.ridge(V.onto(np.linspace(start, end, 20)), side=0.006, reach=0.004, start=start); return V.strip(line, 0.0018), 0.001


# ---------------------------------------------------------------- wrist
def hamate_hook(V, have):
    tip = V.p[V.p[:, 2].argmax()]; way = unit(tip - V.course(tip, [0, 0, -1.0], 0.0015)[5]); s = np.arange(0.002, 0.014, 0.0005); size = []
    for x in s:
        size.append(min(V.cuts(tip - way * x, way), key=lambda c: np.linalg.norm(c[1] - tip + way * x))[0])
    size = np.array(size); wide = s[np.flatnonzero(size > 1.8 * np.median(size[:8]))[0]]; return V.beyond(tip - way * wide, way, tip), 0.0008


def off_joints(V, have, part, m, soft=0.0015):
    """A wall of the tunnel or the snuffbox: without what the bone turns to its neighbours."""
    faces = have(*(f'joint.{j}@{part}' for j in ('radiocarpal', 'midcarpal', 'intercarpal', 'pisiform', 'carpometacarpal', 'carpometacarpal_thumb')))
    return V.even(V.tidy(m & ~faces, piece=4e-6), soft), 0.001


def carpal_tunnel(V, have, part):
    tendons = np.concatenate([cloud(f'muscle.flexor_{n}') for n in ('digitorum_superficialis', 'digitorum_profundus', 'pollicis_longus')])
    high, low = (Solid.of(PAGE, b).v[:, 1] for b in ('pisiform_r', 'hamate_r')); y = np.arange(low.min(), high.max() + 0.004, 0.0005)
    line = course(tendons[tendons[:, 0] > -0.280], y); along = unit(np.gradient(line, axis=0)); a = np.radians(np.arange(0, 360, 2.0)); hits = []
    for c, u in zip(line, along):
        r = unit(np.cross(u, [0, 0, 1.0])); w = np.cross(r, u); d = np.cos(a)[:, None] * r + np.sin(a)[:, None] * w
        hits.append(met(part, np.tile(c, (len(d), 1)), d, 0.020, CARPUS + PALM))
    return off_joints(V, have, part, V.tidy(V.near(np.concatenate(hits), 0.0008), piece=4e-6, hole=2e-5), {'pisiform_r': 0.0045, 'triquetrum_r': 0.0036}.get(part, 0.003))      # (the rays end in a row of steps)


def snuffbox(V, have, part):
    y = np.arange(0.836, 0.866, 0.0004); back, front = (course(cloud(f'muscle.{n}'), y) for n in ('extensor_pollicis_longus', 'extensor_pollicis_brevis'))
    way = unit(np.cross(front - back, np.gradient((front + back) / 2, axis=0))); inward = Solid.of(PAGE, 'capitate_r').p.mean(0) - (front + back) / 2
    way = way * np.sign((way * inward).sum(1))[:, None]; s = np.linspace(0, 1, 40)
    o = np.concatenate([back + (front - back) * x for x in s]); d = np.tile(way, (len(s), 1))
    return off_joints(V, have, part, V.tidy(V.near(met(part, o, d, 0.020, CARPUS + ('radius_r',) + PALM[:2]), 0.0008), piece=4e-6, hole=2e-5))


RULES = {'clavicle.sternal_end': clavicle_end(True), 'clavicle.acromial_end': clavicle_end(False), 'clavicle.costal_tuberosity': costal_tuberosity, 'clavicle.subclavian_groove': subclavian_groove,
         'clavicle.trapezoid_line': trapezoid_line, 'scapula.acromion': lambda V, have: (Blade(V, have).roof(have), 0.0012), 'scapula.coracoid_process': lambda V, have: (V.even(Blade(V, have).hook(have), 0.003), 0.0012),
         'scapula.lateral_angle': head_of_scapula, 'scapula.glenoid_process': head_of_scapula, 'scapula.neck': scapula_neck, 'scapula.supraspinous_fossa': supraspinous_fossa,
         'scapula.infraspinous_fossa': infraspinous_fossa, 'scapula.posterior_surface': posterior_surface,
         'humerus.crest_of_greater_tubercle': crest(0), 'humerus.crest_of_lesser_tubercle': crest(1), 'humerus.intertubercular_sulcus': lambda V, have: groove(V).floor(have('head', 'anatomical_neck')),
         'humerus.greater_tubercle': tubercle(True), 'humerus.lesser_tubercle': tubercle(False), 'humerus.deltoid_tuberosity': deltoid_tuberosity, 'humerus.radial_groove': radial_groove,
         'humerus.medial_epicondyle': medial_epicondyle, 'humerus.ulnar_nerve_groove': ulnar_groove, 'humerus.olecranon_fossa': fossa('behind', 0.024, 0.001, 'trochlea'), 'humerus.coronoid_fossa': fossa('front', 0.016, 0.0008, 'trochlea'),
         'humerus.radial_fossa': fossa('front', 0.024, 0.0004, 'capitulum'), 'radius.head': radius_head, 'radius.articular_facet_of_head': radius_cup, 'joint.elbow': radius_cup, 'radius.articular_circumference': radius_rim, 'joint.proximal_radioulnar': radius_rim, 'radius.neck': radius_neck, 'radius.body': radius_body, 'radius.radial_tuberosity': radial_tuberosity, 'radius.pronator_tuberosity': pronator_tuberosity,
         'radius.styloid_process': radial_styloid, 'radius.extensor_grooves': extensor_grooves, 'ulna.olecranon': olecranon, 'ulna.coronoid_process': coronoid_process, 'ulna.supinator_crest': supinator_crest,
         'hamate.hook': hamate_hook, 'space.carpal_tunnel': carpal_tunnel, 'space.anatomical_snuffbox': snuffbox}
