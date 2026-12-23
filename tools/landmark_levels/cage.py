"""Landmarks of the ribcage that were painted beside the thing they name, as a patch in its middle, or ragged (GA: Gray's
Anatomy, 1918; VTT: the app's textbook, the ribs and the thorax; RP: Radiopaedia, "First rib"; WP, KH: Wikipedia and Kenhub,
"Costal margin").

Rib                 a head, a neck and a body: the neck is the narrow part between the head and the tubercle, the body all the
                    rest, up to the end that carries the cartilage; the two meet at the tubercle (GA, VTT). The eleventh and
                    the twelfth rib have no neck and no tubercle.
Crest of the head   the ridge between the two facets of the head, where the ligament inside the joint is fixed (GA, VTT); a line
                    across the head, for on the model the ground between the facets is almost level.
First rib           two shallow grooves run across its upper surface, the one for the subclavian vein in front of the scalene
                    tubercle, the one for the artery behind it (GA, VTT, RP). On the app's model they show as dips in the inner
                    border, 11 and 10 mm wide, and as one hollow further out, where the two vessels come together.
Joints              cartilage and breastbone, one cartilage and the next (sixth to ninth), and the three parts of the
                    breastbone: the ground that looks at the other part and lies close to it; rib and cartilage: the end faces.
Costal margin       the lower border of the joined seventh to tenth cartilages (WP, KH): on each of them from its front end to
                    where the next one meets it, on the tenth to its rib. The infrasternal angle lies between the two margins
                    at the breastbone.
Jugular notch       the upper border of the manubrium between the two notches for the clavicles (GA, VTT).
Upper opening       the first vertebra's body, the inner border of the first rib, the upper border of the manubrium (GA, VTT).
Lower opening       the twelfth vertebra's body, the lower borders of the twelfth and the eleventh rib, the costal margin
                    (GA, VTT).
The left side is the right one's mirror image."""
import os, re, sys
from functools import cached_property, lru_cache
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spine  # noqa: E402
from solid import B, P, Solid, along, calmed, unit  # noqa: E402

PAGE = 'thorax'
MIRROR = np.array([-1.0, 1, 1])
LINE = 0.0025       # m: half the width of a painted border
MARGIN = 0.0035     # m: the same for the costal margin, on the thick cartilages
WIDTHS = {f'rib_{i}_{s}.crest_of_head': 1.1 for i in range(3, 10) for s in 'rl'}     # mm: half the width of a line
CLOSE = 0.003       # m: two parts that meet lie no further apart than this
BELOW = np.array([0, 1.05, 0.09])       # a place in the middle of the belly, under the costal margin


def bone(name):
    return Solid.of(PAGE if name in B.meshes(PAGE, 'full') else B.bone_home(name), name)


def cartilage(i):
    return bone(f'cartilage.costal_{i}_r')


@lru_cache(None)
def marks():
    return P.Page(PAGE).marks


class Rod:
    """A rib or a cartilage of the right side with the line through its middle (1 mm from place to place, the front end first):
    where along it each point lies (at, mm), and at each of its places the way out of the chest and the way down along the wall."""

    def __init__(self, name):
        V = self.V = bone(name); self.name = name; i = int(name.split('_')[1]); rib = name.startswith('rib')
        if rib and i > 10:                              # (a free end: the place farthest from the head)
            head = V.p[self.have('head')].mean(0); start = V.p[np.linalg.norm(V.p - head, axis=1).argmax()]; way = V.p[np.linalg.norm(V.p - start, axis=1) < 0.012].mean(0) - start
        else:
            end = V.near(cartilage(i).p if rib else bone(f'rib_{i}_r').p, 0.002); start, way = V.p[end].mean(0), -V.n[end].mean(0)
        self.line = along(calmed(V.course(start, way), 2), 0.001); self.line = self.line if rib else self.line[::-1]
        self.at = cKDTree(self.line).query(V.p)[1]; t = unit(np.gradient(self.line, axis=0)); self.out = unit(self.line * [1, 0, 1] - [0, 0, 0.02])
        down = np.cross(t, self.out); self.down = unit(down * np.sign((down * ([0, -1, 0] if rib else BELOW - self.line)).sum(1))[:, None])

    def have(self, name):
        k = f'{self.name}.{name}'; return self.V.painted(marks()[k if k in marks() else f'{name}@{self.name}']['full'])

    def border(self, way, a=0, b=None):
        """The places furthest along a way (one for each place of the line) from one place of the line to another."""
        out = []
        for j in range(a, len(self.line) if b is None else b, 2):
            q = self.V.p[np.abs(self.at - j) < 2]; out.append(q[((q - self.line[j]) @ way[j]).argmax()])
        return calmed(np.array(out), 2)


rod = lru_cache(None)(Rod)


def number(name):
    return int(name.split('_')[1])


# ---------------------------------------------------------------- ribs
def tubercle(name):
    """The rib's tubercle (nothing where it is no landmark), and where along the rib the neck and the body meet at it."""
    r = rod(name); none = np.zeros(len(r.V.p), bool)
    if number(name) > 10:
        return none, len(r.line)
    if f'{name}.tubercle' in marks():
        return r.have('tubercle'), np.median(r.at[r.have('tubercle')])
    return none, r.at[r.have('joint.costotransverse')].min() - 3


def body(name):
    knob, meet = tubercle(name); r = rod(name); return r.V.tidy((r.at < meet) & ~knob & ~r.have('head'), piece=1e-4, hole=1e-4), 0.0008


def neck(name):
    knob, meet = tubercle(name); r = rod(name); return r.V.tidy((r.at >= meet) & ~knob & ~r.have('head'), piece=2e-5, hole=1e-4), 0.0008


def crest_of_head(name):
    """The ridge between the two facets of the head, which is hardly raised on the model: the middle between them, from the
    front border of the head to the back one."""
    V = bone(name); at = V.pieces(V.tidy(V.painted(marks()[f'{name}.articular_facets_of_head']['full']), piece=8e-6)); size = np.bincount(at[at >= 0], V.a[at >= 0])
    one, two = (V.p[at == k] for k in np.argsort(size)[-2:]); (da, a), (db, b) = (cKDTree(q).query(V.p) for q in (one, two)); q = V.p[(np.abs(da - db) < 0.0008) & (((one[a] - V.p) * (two[b] - V.p)).sum(1) < -0.4 * da * db)]
    way = unit(np.cross(V.n[at >= 0].mean(0), one.mean(0) - two.mean(0))); s = q @ way; line = [q[np.abs(s - c) < 0.001].mean(0) for c in np.arange(s.min(), s.max(), 0.001) if (np.abs(s - c) < 0.001).any()]
    return V.onto(calmed(along(np.array(line), 0.0005), 4)), None


def groove(name, inner, outer, wide):
    """A band across the first rib's upper surface: how far behind the middle of the scalene tubercle it lies at the inner and at
    the outer border, its width (mm)."""
    r = rod(name); V, n = r.V, len(r.line); at = np.clip(r.at, 2, n - 3); u = np.cross(np.gradient(r.line, axis=0), r.out); up = unit((u * np.sign(u[:, 1:2])).mean(0)); across = ((V.p - r.line[r.at]) * r.out[r.at]).sum(1)
    lo, hi = (np.array([f(across[np.abs(r.at - j) < 2]) for j in range(n)]) for f in (np.min, np.max)); share = (across - lo[at]) / (hi[at] - lo[at])
    middle = np.median(r.at[r.have('scalene_tubercle')]) + inner + (outer - inner) * share; return V.tidy((V.n @ up > 0.3) & (np.abs(r.at - middle) < wide / 2), hole=2e-5, largest=True), 0.0015


# ---------------------------------------------------------------- joints
def meets(name, *others):
    """The ground of a part that looks at these others and lies close to them."""
    V = bone(name); return V.tidy(V.looks_at(np.vstack([bone(o).p for o in others]), CLOSE, 0.3, 0.0008), piece=4e-5, hole=1.5e-4), 0.001


def end_of(name):
    """The end of a rib that carries its cartilage, the end of a cartilage that its rib carries."""
    r = rod(name); V = r.V; first = name.startswith('rib'); j, k = (0, 5) if first else (len(r.line) - 1, -6); way = unit(r.line[j] - r.line[k])
    return V.tidy((np.abs(r.at - j) < 5) & (V.n @ way > 0.4), hole=3e-5, largest=True), 0.001


def next_ones(i):
    return [f'cartilage.costal_{k}_r' for k in (i - 1, i + 1) if 6 <= k <= 9]


# ---------------------------------------------------------------- borders
def costal_margin(name, most=None):
    """most: only so many mm from the front end on."""
    i = number(name); r = rod(name); end = len(r.line) if i == 10 else int(cKDTree(r.line).query(rod(f'cartilage.costal_{i + 1}_r').line[0])[1])
    return r.V.strip(r.border(r.down, 0, most or end), MARGIN), 0.001


def lower_border(name):
    r = rod(name); return r.V.strip(r.border(r.down), LINE), 0.001


def inner_border(name):
    r = rod(name); return r.V.strip(r.border(-r.out), LINE), 0.001


def end_face(name, side):
    V, T = bone(name), spine.Vertebra(name); return V.near(T.p[T.face(side)], 0.0008), 0.0015


def jugular_notch(name):
    """What faces up along the manubrium between the two notches for the clavicles."""
    V = bone(name); q = V.p[V.painted(marks()['manubrium.clavicular_notch']['full'])]; inner = np.abs(q[:, 0]).min(); up = unit(q.mean(0) * [0, 1, 1] - V.p[V.near(bone('sternum_body').p, CLOSE)].mean(0) * [0, 1, 1])
    top = np.where((np.abs(V.p[:, 0]) < inner) & (V.p @ up > (q @ up).min()))[0]; way = np.array([V.n[k].mean(0) @ up for k in V.tree_of_places.query_ball_point(V.p[top], 0.003)])
    on = np.zeros(len(V.p), bool); on[top[way > 0.45]] = True; return V.tidy(on, hole=2e-5, largest=True), 0.0015


RIB, OWN = r'rib_\d+_r', r'cartilage\.costal_\d+_r'
RULES = {rf'({RIB})\.body': body, rf'({RIB})\.neck': neck, rf'({RIB})\.crest_of_head': crest_of_head, r'(rib_1_r)\.groove_for_subclavian_vein': lambda n: groove(n, -23, -16, 11), r'(rib_1_r)\.groove_for_subclavian_artery': lambda n: groove(n, 9.5, -3, 10),
         rf'joint\.costochondral@({RIB}|{OWN})': end_of,
         rf'joint\.sternocostal@({OWN})': lambda n: meets(n, 'manubrium', 'sternum_body'), rf'joint\.interchondral@({OWN})': lambda n: meets(n, *next_ones(number(n))),
         r'joint\.manubriosternal@(manubrium)': lambda n: meets(n, 'sternum_body'), r'joint\.manubriosternal@(sternum_body)': lambda n: meets(n, 'manubrium'), r'joint\.xiphisternal@(sternum_body)': lambda n: meets(n, 'xiphoid_process'),
         r'(?:joint\.xiphisternal@|space\.inferior_thoracic_aperture@|thoracic_cage\.infrasternal_angle@|)(xiphoid_process)(?:\.xiphisternal_joint|)': lambda n: meets(n, 'sternum_body'),
         rf'(?:thoracic_cage\.costal_margin|space\.inferior_thoracic_aperture)@({OWN})': costal_margin, rf'thoracic_cage\.infrasternal_angle@({OWN})': lambda n: costal_margin(n, 30),
         rf'space\.inferior_thoracic_aperture@({RIB})': lower_border, r'space\.superior_thoracic_aperture@(rib_1_r)': inner_border,
         r'space\.superior_thoracic_aperture@(vertebra_t1)': lambda n: end_face(n, 'above'), r'space\.inferior_thoracic_aperture@(vertebra_t12)': lambda n: end_face(n, 'below'),
         r'(?:space\.superior_thoracic_aperture@|)(manubrium)(?:\.jugular_notch|)': jugular_notch}


def right(at):
    return re.sub(r'_l(?=\.|$)', '_r', at)


def rule_of(at):
    return next(((rule, m[1]) for form, rule in RULES.items() if (m := re.fullmatch(form, right(at)))), None)


def asked(rid, at):
    return rid == PAGE and rule_of(at) is not None


def shapes(part, ids, marks, rid):
    """(The bone, {id: (the points that make the landmark, how far its border is evened out)})."""
    V = bone(part); out = {}
    for at in ids:
        rule, name = rule_of(at); points, soft = rule(name); S = bone(name)
        out[at] = (points if S is V else V.onto(points * MIRROR) if soft is None else points[S.tree.query(V.tree.data * np.tile(MIRROR, 2))[1]], soft)
    return V, out
