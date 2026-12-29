"""Landmarks of the pelvis that were painted beside the thing they name, as a patch round one point, or came out in pieces:
painted by the edges and the neighbours they have on the app's own model (GA: Gray's Anatomy, 1918; RP: Radiopaedia, the
article on the bone; EL: Elsevier, Complete Anatomy; KH: Kenhub; VTT: the Vo Truong Toan lecture, pages 51, 99, 112, 113).

Pelvic brim         the linea terminalis: from the promontory along the front border of the wing of the sacrum, over the
                    sacroiliac joint, along the arcuate line, the pecten of the pubis and the pubic crest to the symphysis; the
                    pelvic inlet is the opening inside it (GA; Wikipedia, "Linea terminalis", "Pelvic brim"). It is the edge
                    between the surface that looks into the lesser pelvis and the one above it.
  arcuate line      its part on the ilium, back from where the iliopubic eminence lies beside it (GA, RP).
  pecten pubis      its part on the superior ramus of the pubis, the sharp upper border behind the pectineal surface, from the
                    eminence to the pubic tubercle (GA, RP).
Greater, lesser     what the hip bone and the sacrum turn to the pelvic cavity above and below the brim, down to the edge of the
pelvis              outlet; not the ground where the two bones meet (GA, RP).
Iliac fossa         the whole hollow inner surface of the wing of the ilium: from the arcuate line to the crest, back to the
                    edge of the rough ground that faces the sacrum (GA, RP).
Iliac tuberosity    that rough ground above and behind the auricular surface, up to the crest (GA, RP).
Iliac crest         the upper border of the wing from one upper spine to the other, as wide as the two lips lie apart, which are
                    its edges (GA, RP, VTT); its tubercle is the knob of the outer lip some 5 cm behind the front spine, where
                    the front half is widest (GA, RP).
Gluteal lines       fine lines on the outer face of the wing. The front one is where the grounds of the middle and the smallest
                    gluteal muscle meet (VTT), from the crest 4 cm behind its front end to the upper part of the greater sciatic
                    notch; the back one where the middle and the largest meet, from the crest 5 cm before its back end to the
                    notch; the lower one is the lower border of the smallest, from the notch between the two front spines in a
                    bow over the socket to the middle of the greater sciatic notch (GA, EL).
Obturator crest     the front lower border of the pectineal surface, from the pubic tubercle to the rim of the hip socket at
                    the acetabular notch; the pubofemoral ligament holds on to it (GA, EL).
Acetabular margin   the rim of the hip socket that carries the labrum, three quarters of a circle, open below at the notch
                    (GA, RP).
Acetabulum, fossa   the socket inside this rim; the fossa is the part of its floor that the lunate surface leaves (GA, RP).
Ilium, ischium,     the three bones that make the hip bone: with their share of the socket, where they meet in its floor, and
pubis               with their own joint surfaces (GA, RP).
Pubis               the body is the flat part between the symphysis, the pubic tubercle and the obturator foramen; the superior
                    ramus runs from it to the socket and has the pecten, the obturator crest and the obturator groove, the
                    inferior ramus runs down to the ramus of the ischium (RP; TA98).
Ramus of ischium    from the tuberosity to the inferior ramus of the pubis; the two make up the ischiopubic ramus (GA, RP).
Obturator foramen   its margin, all round (GA, RP).
Sciatic notches     the greater one is the whole edge from the posterior inferior iliac spine to the ischial spine, the lesser
                    one goes on from there to the ischial tuberosity, as wide as the tendon of the obturator internus that
                    winds over it (GA, RP). They are the border of the two sciatic foramina on the hip bone.
Pubic arch, outlet  the lower edge of the two ischiopubic rami, from the symphysis to the ischial tuberosities; the subpubic
                    angle lies where the two sides meet; the outlet goes on along the inner edge of the tuberosity, where the
                    sacrotuberous ligament ends (GA, RP).
Sacrum
  base, wings       the upper surface: in the middle the end face of the first vertebra's body, on each side a large
                    three-sided surface, the wing (GA, RP).
  transverse ridges four lines across the pelvic surface where the five vertebrae have grown together, each from one anterior
                    foramen to its fellow (GA, EL).
  apex              the lower end, with the oval face for the coccyx, whose base has the same face above: the joint of the two is
                    what lies on these end faces (GA, KH, VTT).
The two hip bones are mirror images: the left one takes what the right one has."""
import os, sys
from functools import cached_property, lru_cache
import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spine  # noqa: E402
from solid import P, Solid, along, calmed, soft, unit  # noqa: E402

PELVIS, LEG = 'pelvis', 'lower_limb'
MIRROR = np.array([-1.0, 1, 1])
LINE = 0.002        # m: half the width of a painted edge
EDGE, JOINT = 0.003, 0.0012        # m: the end of a bone is painted so far round its edge, a joint on it so far
WIDTHS = {f'hip_bone.{k}': 1.6 for k in ('iliac_crest_outer_lip', 'iliac_crest_inner_lip', 'anterior_gluteal_line', 'posterior_gluteal_line', 'inferior_gluteal_line')}      # mm: half the width of a fine line
INSIDE = np.array([0, 0.862, -0.005])       # a place in the middle of the lesser pelvis
BACK_EDGE = 10, 96  # degrees: where the middle of the obturator foramen's back edge and its upper end lie, seen from the middle of the foramen


def ligament(page, name):
    return soft(page, 'lig.' + name)


# ---------------------------------------------------------------- hip bone
class Hip:
    """The right hip bone with its edges, traced once."""

    def __init__(self, V, have):
        self.V, self.have = V, have; g = lambda *n: V.p[have(*n)]  # noqa: E731
        self.knob, self.symphysis, self.auricular = g('pubic_tubercle').mean(0), g('symphysial_surface'), g('auricular_surface')

    # ------------------------------------------------------------ the brim
    @cached_property
    def brim(self):
        """From the sacroiliac joint to the pubic tubercle, and which of its places lies beside the iliopubic eminence."""
        V = self.V; wing = brim_of_sacrum(Solid.of(PELVIS, 'sacrum'), self.have); start = V.p[V.tree_of_places.query(wing[wing[:, 0].argmin()])[1]]
        eminence = V.p[self.have('iliopubic_eminence')]; beside = eminence[(eminence @ [0.8, 0.3, -0.5]).argmax()]
        line = V.ridge(np.array([start, beside, (beside + self.knob) / 2 + [0.002, 0.003, -0.004], self.knob]), start=start)
        return line, np.linalg.norm(line - eminence.mean(0), axis=1).argmin()

    @cached_property
    def whole_brim(self):
        """On along the pubic crest to the symphysis."""
        crest = self.V.p[self.have('pubic_crest')]; x = np.arange(self.knob[0] + 0.004, crest[:, 0].max() - 0.0005, 0.002)
        return np.vstack([self.brim[0], [crest[np.abs(crest[:, 0] - a) < 0.0012].mean(0) for a in x]])

    @cached_property
    def back_edge(self):
        """The edge between the iliac fossa and the rough ground that faces the sacrum: from the brim up along the front border
        of the auricular surface, then on to the crest."""
        a, start = self.auricular, self.brim[0][0]; top = a[(a @ [0, 0.75, 0.65]).argmax()]; t = (a - start) @ unit(top - start) / np.linalg.norm(top - start); half = a[np.abs(t - 0.5) < 0.08]
        lip = self.lips[2]; end = lip[np.linalg.norm(lip - (top + unit(np.array([0, 0.62, -0.45])) * 0.05), axis=1).argmin()]
        return np.vstack([start, half[half[:, 2].argmax()], self.V.ridge(np.array([top, (top + end) / 2, end]), side=0.008, reach=0.006, start=top)])

    @cached_property
    def over(self):
        """What lies above the brim (all there is behind its upper end counts as above, nothing below the symphysis' upper end),
        and in front of the back edge."""
        V, line = self.V, self.whole_brim; end = line[0]; back = V.side(self.back_edge) > 0
        return (V.side(line) < 0) & (V.p[:, 1] > self.symphysis[:, 1].max() - 0.004) | (V.p[:, 1] > end[1]) | ~back & (V.p[:, 1] > self.auricular[:, 1].min() - 0.003) & (V.p[:, 2] < end[2]), back

    def fossa(self):
        V = self.V; above, front = self.over; inner = V.n @ unit(np.array([0.75, 0.25, 0.6])) > 0.2
        return V.tidy(inner & above & front & self.zones['ilium'] & ~self.crest()[0] & ~self.have('auricular_surface'), hole=2e-4, largest=True), 0.002

    def tuberosity(self):
        V = self.V; above, front = self.over; inner = V.n @ unit(np.array([0.9, 0.2, 0.1])) > 0
        return V.tidy(inner & above & ~front & ~self.crest()[0] & ~self.have('auricular_surface', 'posterior_superior_iliac_spine', 'posterior_inferior_iliac_spine'), hole=1e-4, largest=True), 0.0015

    def lesser(self):
        V = self.V; above, _ = self.over; bar = (self.reach < 0.045) & (V.n @ self.axis > 0.2) & (self.angle < -20) & (self.outward < 0)
        return V.tidy((V.seen(INSIDE) | bar) & ~above & ~self.have('auricular_surface', 'symphysial_surface'), hole=2e-4, largest=True), 0.002

    def quadrilateral(self):
        """What lies behind the socket on the inner side, between these edges as the pelvis' middle sees them: the brim from the
        iliopubic eminence back to above the greater sciatic notch, the notch down to the ischial spine, from there straight to
        the middle of the obturator foramen's back edge, this edge up and on to the eminence."""
        V = self.V; brim, i = self.brim; edge = self.notch; k = cKDTree(brim).query(edge)[0].argmin(); j = cKDTree(brim).query(edge[k])[1]
        rim = [V.p[q[self.reach[q] < self.reach[q].min() + 0.0006]].mean(0) for a in np.arange(*BACK_EDGE, 5.0) if len(q := np.where(np.abs(self.angle - a) < 2)[0])]
        line = np.vstack([brim[j:i + 1][::-1], edge[k:], rim]); floor = self.lesser()[0]; way = unit((V.n * V.a[:, None])[floor & V.near(line, 0.02)].sum(0)); x = unit(np.cross([0, 1.0, 0], way)); flat = lambda q: np.column_stack([q @ x, q @ np.cross(way, x)])        # noqa: E731
        return V.tidy(floor & shapely.contains_xy(shapely.Polygon(flat(line)).buffer(0), flat(V.p)), hole=1e-4, largest=True), 0.002

    def gluteal_surface(self):
        """The outer face of the wing, from the crest to the rim of the socket."""
        V = self.V; seen = np.any([V.seen(np.array(o)) for o in ((-0.4, 0.95, 0), (-0.3, 0.97, 0.3), (-0.25, 0.95, -0.35), (-0.35, 0.75, 0))], axis=0)
        return V.tidy(seen & self.zones['ilium'] & (V.n @ unit(np.array([0.75, 0.25, 0.6])) < 0.35) & ~self.crest()[0] & ~self.socket[0] & ~self.have('auricular_surface') & ~self.tuberosity()[0] & ~self.fossa()[0], hole=3e-4, largest=True), 0.002

    # ------------------------------------------------------------ the crest
    @cached_property
    def lips(self):
        """The crest as the outline of the wing seen from the side, from the front spine to the back one, and on every cut across
        it the places of the outer and the inner lip: what stands out furthest to each side there, the uppermost place of it."""
        V = self.V; a, b = (V.p[self.have(f'{k}_superior_iliac_spine')].mean(0) for k in ('anterior', 'posterior')); o = (a + b) / 2 - [0, 0.04, 0]; d = (V.p - o)[:, [2, 1]]; r, w = np.hypot(*d.T), np.arctan2(d[:, 1], d[:, 0])
        ends = [np.arctan2((q - o)[1], (q - o)[2]) for q in (a, b)]; line = []
        for k in np.linspace(*ends, 80):
            i = np.where(np.abs(w - k) < 0.02)[0]; line.append(V.p[i[r[i] > r[i].max() - 0.0006]].mean(0))
        top = along(calmed(np.array(line), 2), 0.003); u = unit(np.gradient(top, axis=0)); out, inn = [], []
        for at, way in zip(top, u):
            _, _, shape, to = min(V.cuts(at, way), key=lambda x: np.linalg.norm(np.asarray(x[2].exterior.coords) - (x[3] @ np.append(at, 1))[:2], axis=1).min())
            q = along(np.asarray(shape.exterior.coords) @ [[1, 0, 0], [0, 1, 0]], 0.0003); q[:, 2] = 0; q = (np.column_stack([q, np.ones(len(q))]) @ np.linalg.inv(to).T)[:, :3] - at; far = np.linalg.norm(q, axis=1)
            down = unit(q[(far > 0.022) & (far < 0.032)].mean(0) - q[(far > 0.010) & (far < 0.018)].mean(0)); side = np.cross(way, down); side *= -np.sign(side[0]); high = -(q @ down); i = np.where((high > high.max() - 0.016) & (far < 0.025))[0]
            for places, x in ((out, q[i] @ side), (inn, -(q[i] @ side))):
                k = i[x > x.max() - 0.0007]; places.append(at + q[k[high[k].argmax()]])
        return top, *(calmed(np.array(x), 2) for x in (out, inn))

    def crest(self):
        """What lies between the two lips, over the top."""
        V = self.V; top, out, inn = self.lips; u = unit(np.gradient(top, axis=0)); up = unit(np.cross(u, out - inn)); up *= np.sign((up * (top - (out + inn) / 2)).sum(1))[:, None]
        d, i = cKDTree(top).query(V.p); on = (d < 0.03) & (((V.p - out[i]) * up[i]).sum(1) > 0); last = len(top) - 1
        return V.tidy(on & ~((i == 0) & ((V.p - top[0]) @ u[0] < 0)) & ~((i == last) & ((V.p - top[last]) @ u[last] > 0)), hole=1e-4, largest=True), 0.001

    def tubercle(self):
        """The knob of the outer lip where the front half of the crest is widest."""
        top, out, inn = self.lips; i = np.linalg.norm(out - inn, axis=1)[:len(top) // 2].argmax(); return self.V.near(self.V.onto([0.75 * out[i] + 0.25 * inn[i]]), 0.0095), 0.001

    # ------------------------------------------------------------ the gluteal lines
    @cached_property
    def notch(self):
        """The edge of the greater sciatic notch, from the posterior inferior iliac spine to the ischial spine."""
        q = self.V.p[self.have('posterior_inferior_iliac_spine')]; return self.bay(q[(q @ (self.spine_tip - q.mean(0))).argmax()], self.spine_tip, 0.008, 0.006)

    def between(self, *muscles):
        """The line on the outer face of the wing where two muscles meet, from the front round to the back."""
        V = self.V; far = [cKDTree(soft(LEG, 'muscle.' + m)).query(V.p)[0] for m in muscles]; q = V.p[(np.abs(far[0] - far[1]) < 0.0008) & (np.maximum(*far) < 0.007) & (V.n[:, 0] < 0.3)]
        g = soft(LEG, 'muscle.gluteus_minimus'); o = V.p[V.near(g, 0.004)].mean(0); w = np.arctan2(q[:, 1] - o[1], q[:, 2] - o[2]) % (2 * np.pi); steps = np.arange(w.min(), w.max(), 0.04)
        return calmed(np.array([q[k].mean(0) for x in steps if (k := np.abs(w - x) < 0.03).any()]), 2)

    def drawn(self, *lines):
        """These lines led on into each other over the bone, without the corners."""
        V = self.V; return V.onto(calmed(along(V.joined(*map(np.atleast_2d, lines)), 0.001), 6)), None

    def on_lip(self, far, end):
        """The place of the outer lip so far along it from its front (0) or its back end (-1)."""
        out = self.lips[1]; k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; return out[np.abs(k - (far if end == 0 else k[-1] - far)).argmin()]

    def anterior_line(self):
        edge = self.between('gluteus_medius', 'gluteus_minimus'); top = edge[:, 1].argmax(); k = np.linalg.norm(edge - edge[top], axis=1); edge = edge[(np.arange(len(edge)) >= top) | (k < 0.025)]
        return self.drawn(self.on_lip(0.04, 0), edge, self.notch[np.linalg.norm(self.notch - edge[-1], axis=1).argmin()])

    def posterior_line(self):
        edge = self.between('gluteus_medius', 'gluteus_maximus'); return self.drawn(self.on_lip(0.05, -1), edge, self.notch[np.linalg.norm(self.notch - edge[-1], axis=1).argmin()])

    def inferior_line(self):
        V = self.V; a, b = (V.p[self.have(f'anterior_{k}_iliac_spine')].mean(0) for k in ('superior', 'inferior')); h = np.arange(b[1], a[1], 0.001); front = np.array([q[q[:, 2].argmax()] for y in h if len(q := V.p[np.abs(V.p[:, 1] - y) < 0.0006])])
        back = unit(np.cross(a - b, [1, 0, 0])); back *= -np.sign(back[2]); first = front[((front - b) @ back).argmax()]; e = self.notch; way = unit(np.cross(e[-1] - e[0], [1, 0, 0])); way *= np.sign(way[2]); last = e[((e - e[0]) @ way).argmax()]
        c = V.p[self.socket[0]].mean(0); ends = [(np.arctan2(*(q - c)[[1, 2]]), np.hypot(*(q - c)[[1, 2]])) for q in (first, last)]; k = np.linspace(0, 1, 40)[:, None]; w, r = (np.array(ends[0]) * (1 - k) + np.array(ends[1]) * k).T
        return self.drawn(first, V.traced('outside', 1000 * np.column_stack([c[2] + r * np.cos(w), c[1] + r * np.sin(w)])), last)

    # ------------------------------------------------------------ round the obturator foramen
    @cached_property
    def hole(self):
        """The middle of the obturator membrane, the way through it to the inside, and two ways across it (back, up)."""
        m = ligament(PELVIS, 'obturator_membrane'); o = m.mean(0); n = np.linalg.svd(m - o, full_matrices=False)[2][2]; n *= np.sign(n[0]); up = unit(np.array([0, 1.0, 0]) - n * n[1])
        return o, n, np.cross(up, n), up

    @property
    def axis(self):
        return self.hole[1]

    @cached_property
    def angle(self):
        """Where round the foramen each point lies (degrees: 0 the tuberosity, 90 the socket, 180 the symphysis, -90 the lower bar)."""
        o, _, back, up = self.hole; return np.degrees(np.arctan2((self.V.p - o) @ up, (self.V.p - o) @ back))

    @cached_property
    def reach(self):
        o, n, *_ = self.hole; d = self.V.p - o; return np.linalg.norm(d - (d @ n)[:, None] * n, axis=1)

    @cached_property
    def lower_edge(self):
        """The lower edge of the bar under the foramen, from the lower end of the symphysis to the inner edge of the tuberosity."""
        V = self.V; o, _, back, up = self.hole; low = self.symphysis[self.symphysis[:, 1].argmin()]; first = np.degrees(np.arctan2((low - o) @ up, (low - o) @ back)); line = [low]
        for a in np.arange((first + 180) % 360 - 180 + 8, -8, 4.0):
            k = np.where((np.abs(self.angle - a) < 1) & (self.reach < 0.07))[0]; tip = V.p[k[self.reach[k] > self.reach[k].max() - 0.0008]]; line.append(tip.mean(0))
        return V.ridge(np.array(line), side=0.006, reach=0.005, start=low)

    @cached_property
    def outward(self):
        """How far beyond this lower edge a point lies, on the side that looks out."""
        s = self.V.side(self.lower_edge); return s * np.sign(np.median(s[(self.V.n @ self.axis < -0.5) & (self.angle < -60) & (self.angle > -140) & (self.reach < 0.045)]))

    def foramen(self):
        V = self.V; a = np.arange(-180, 180, 3.0); least = np.array([np.sort(self.reach[np.abs((self.angle - x + 180) % 360 - 180) < 2])[:12].mean() for x in a])
        rim = np.interp(self.angle, a, least, period=360); return V.tidy(self.reach < rim + 0.003, largest=True), 0.0015

    # ------------------------------------------------------------ the sciatic notches
    def bay(self, a, b, side, reach):
        """The edge of a notch between two places on it: all round the middle of its opening what of the bone lies nearest."""
        V = self.V; o = (a + b) / 2; bone = V.p[self.have('lunate_surface')].mean(0); n = unit(np.cross(b - a, bone - a))
        for _ in range(3):                              # (seen square to the plane the edge lies in)
            x = unit((a - o) - (a - o) @ n * n); y = np.cross(n, x); y *= np.sign((bone - o) @ y); d = V.p - o; w, r = np.arctan2(d @ y, d @ x), np.hypot(d @ x, d @ y); line = [a]
            for k in np.linspace(0.02, np.arctan2((b - o) @ y, (b - o) @ x) % (2 * np.pi) - 0.02, 40):
                i = np.where((np.abs(w - k) < 0.05) & (r < 0.06))[0]; line += [V.p[i[r[i] < r[i].min() + 0.0006]].mean(0)] if len(i) else []
            line = np.vstack([*line, b]); n = np.linalg.svd(line - line.mean(0), full_matrices=False)[2][2]
        return V.ridge(line, side=side, reach=reach, start=a)

    @cached_property
    def spine_tip(self):
        q = self.V.p[self.have('ischial_spine')]; return q[(q @ np.array([1.0, 0, -1.0])).argmax()]

    def greater_notch(self):
        return self.V.strip(self.notch, 0.004), 0.0015

    def lesser_notch(self):
        V = self.V; q = V.p[self.have('ischial_tuberosity')]; q = q[q[:, 1] > q[:, 1].max() - 0.006]; line = self.bay(self.spine_tip, q[(q @ np.array([0.8, 0.3, -0.6])).argmax()], 0.006, 0.004)
        tendon = V.near(soft(LEG, 'muscle.obturator_internus'), 0.003) & V.near(line, 0.012) & (V.n[:, 2] < -0.3)
        return V.even(V.tidy((V.strip(line, 0.004) | tendon) & ~self.have('ischial_tuberosity'), hole=5e-5, largest=True), 0.0025), 0.0015

    def part(self, zone, a, b):
        """The piece of a bone round the foramen between two directions (degrees, a to b with the angle growing)."""
        return self.zones[zone] & ((self.angle - a) % 360 < (b - a) % 360) & (self.reach < 0.075)

    @cached_property
    def corner(self):
        """The directions of the outer end of the pubic tubercle and of the lower end of the symphysis."""
        o, _, back, up = self.hole; way = lambda q: float(np.degrees(np.arctan2((q - o) @ up, (q - o) @ back)))  # noqa: E731
        knob = self.V.p[self.have('pubic_tubercle')]; return way(knob[knob[:, 0].argmin()]), way(self.symphysis[self.symphysis[:, 1].argmin()])

    def pubic_body(self):
        knob, low = self.corner; return self.V.tidy(self.part('pubis', knob, low), piece=5e-5, hole=1e-4), 0.001

    def superior_ramus(self):
        return self.V.tidy(self.zones['pubis'] & ~self.pubic_body()[0] & ~self.inferior_ramus()[0] & ~self.socket[0], piece=5e-5, hole=1e-4), 0.001

    def inferior_ramus(self):
        return self.V.tidy(self.part('pubis', self.corner[1], -60), piece=5e-5, hole=1e-4), 0.001

    def ischial_ramus(self):
        tuber = np.percentile(self.angle[self.have('ischial_tuberosity')], 1); return self.V.tidy(self.part('ischium', -140, tuber), piece=5e-5, hole=1e-4), 0.001

    def ischiopubic(self):
        return self.V.tidy(self.inferior_ramus()[0] | self.ischial_ramus()[0], piece=5e-5, hole=1e-4), 0.001

    def arch(self):
        o, _, back, up = self.hole; e = self.lower_edge; a = np.degrees(np.arctan2((e - o) @ up, (e - o) @ back)); tuber = np.percentile(self.angle[self.have('ischial_tuberosity')], 1)
        return e[(a < tuber) | (a > 90)], None

    def subpubic_angle(self):
        return self.V.strip(self.lower_edge, 0.0045) & self.V.near(self.lower_edge[:1], 0.012) & ~self.have('symphysial_surface'), 0.001

    def outlet(self):
        return self.V.strip(self.lower_edge, LINE) & ~self.have('symphysial_surface'), 0.001

    # ------------------------------------------------------------ the hip socket
    @cached_property
    def rim(self):
        """The rim of the socket from one end at the notch round to the other."""
        V = self.V; q = V.p[V.near(ligament(LEG, 'acetabular_labrum'), 0.0012)]; c = q.mean(0); x, y, _ = np.linalg.svd(q - c, full_matrices=False)[2]
        w = np.degrees(np.arctan2((q - c) @ y, (q - c) @ x)); mid = [q[k].mean(0) if (k := np.abs((w - a + 180) % 360 - 180) < 4).any() else None for a in np.arange(-180, 180, 5.0)]
        empty = [i for i, m in enumerate(mid) if m is None]; first = empty[-1] + 1; mid = [m for m in mid[first:] + mid[:first] if m is not None]
        return V.ridge(np.array(mid), side=0.005, reach=0.004)

    @cached_property
    def socket(self):
        """The socket inside the rim (at the notch: up to a line from tip to tip of the lunate surface), and the share of each of the three bones in it: what
        they have of the rim, and from there to where they meet in the floor."""
        V, r, have = self.V, self.rim, self.have; q = V.p[have('lunate_surface')]; s = np.linalg.lstsq(np.column_stack([2 * q, np.ones(len(q))]), (q ** 2).sum(1), rcond=None)[0][:3]; c = r.mean(0)
        x, y, _ = np.linalg.svd(r - c, full_matrices=False)[2]; flat = lambda p: np.column_stack([(p - c) @ x, (p - c) @ y]); f = flat(V.p); far = np.linalg.norm(V.p - s, axis=1)  # noqa: E731
        within = shapely.contains_xy(shapely.MultiPoint(np.vstack([flat(r), flat(q)])).convex_hull, f); inside = V.tidy(V.seen(s) & (far < np.linalg.norm(r - s, axis=1).max() + 0.012) & within, hole=3e-5, largest=True)
        w = np.degrees(np.arctan2(f[:, 1], f[:, 0])); size = np.linalg.norm(f, axis=1); zones = ('ilium', 'ischium', 'pubis'); near = V.near(along(r, 0.001), 0.012) & ~inside & (size > 0.015)
        k = np.round((w + 180) / 2).astype(int) % 180; share = np.array([np.bincount(k[near & have(z)], minlength=180) for z in zones]); share = share + np.roll(share, 1, 1) + np.roll(share, -1, 1)
        one = share.argmax(0); none = share.sum(0) == 0; return inside, {z: inside & (one[k] == i) & ~none[k] for i, z in enumerate(zones)}

    def margin(self):
        return self.V.strip(self.rim, LINE), 0.001

    def acetabulum(self):
        return self.socket[0], 0.001

    def floor(self):
        return self.V.tidy(self.socket[0] & ~self.have('lunate_surface'), hole=3e-5, largest=True), 0.001

    @cached_property
    def zones(self):
        """The three bones."""
        faces = {'ilium': ['auricular_surface'], 'ischium': [], 'pubis': ['symphysial_surface']}
        return {name: self.V.tidy(self.have(name, *more) | self.socket[1][name], piece=1e-4, hole=3e-4) for name, more in faces.items()}

    @cached_property
    def crest_line(self):
        """The obturator crest, from the lower side of the pubic tubercle to the front end of the rim."""
        knob = self.V.p[self.have('pubic_tubercle')]; end = self.rim[[0, -1]]; a = knob[(knob @ [-0.5, -0.8, 0.3]).argmax()]
        return self.V.ridge(np.array([a, end[end[:, 2].argmax()]]), side=0.007, reach=0.006)

    def obturator_crest(self):
        V, have = self.V, self.have; return V.strip(self.crest_line, LINE) & ~have('pubic_tubercle') & ~self.socket[0], 0.001


HIP = {'hip_bone.iliac_crest': Hip.crest, 'hip_bone.iliac_crest_outer_lip': lambda H: (H.V.onto(H.lips[1]), None), 'hip_bone.iliac_crest_inner_lip': lambda H: (H.V.onto(H.lips[2]), None), 'hip_bone.iliac_tubercle': Hip.tubercle,
       'hip_bone.anterior_gluteal_line': Hip.anterior_line, 'hip_bone.posterior_gluteal_line': Hip.posterior_line, 'hip_bone.inferior_gluteal_line': Hip.inferior_line,
       'hip_bone.arcuate_line': lambda H: (H.V.strip(H.brim[0][:H.brim[1] + 1], LINE), 0.001), 'hip_bone.pecten_pubis': lambda H: (H.V.strip(H.brim[0][H.brim[1]:], LINE) & ~H.have('pubic_tubercle'), 0.001),
       'pelvis.linea_terminalis': lambda H: (H.whole_brim, None), 'pelvis.pelvic_inlet': lambda H: (H.V.strip(H.whole_brim, LINE), 0.001),
       'hip_bone.iliac_fossa': Hip.fossa, 'pelvis.greater_pelvis': Hip.fossa, 'hip_bone.iliac_tuberosity': Hip.tuberosity, 'pelvis.lesser_pelvis': Hip.lesser, 'pelvis.pelvic_cavity': Hip.lesser,
       'hip_bone.gluteal_surface': Hip.gluteal_surface, 'hip_bone.quadrilateral_surface': Hip.quadrilateral,
       'hip_bone.greater_sciatic_notch': Hip.greater_notch, 'space.greater_sciatic_foramen': Hip.greater_notch, 'hip_bone.lesser_sciatic_notch': Hip.lesser_notch, 'space.lesser_sciatic_foramen': Hip.lesser_notch,
       'hip_bone.obturator_foramen': Hip.foramen, 'hip_bone.body_of_pubis': Hip.pubic_body, 'hip_bone.superior_pubic_ramus': Hip.superior_ramus, 'hip_bone.inferior_pubic_ramus': Hip.inferior_ramus,
       'hip_bone.ramus_of_ischium': Hip.ischial_ramus, 'hip_bone.ischiopubic_ramus': Hip.ischiopubic, 'pelvis.pubic_arch': Hip.arch, 'pelvis.subpubic_angle': Hip.subpubic_angle, 'pelvis.pelvic_outlet': Hip.outlet,
       'hip_bone.acetabular_margin': Hip.margin, 'hip_bone.acetabulum': Hip.acetabulum, 'hip_bone.acetabular_fossa': Hip.floor, 'hip_bone.obturator_crest': Hip.obturator_crest,
       **{f'hip_bone.{k}': lambda H, k=k: (H.zones[k], 0.0008) for k in ('ilium', 'ischium', 'pubis')},
       'hip_bone.ala_of_ilium': lambda H: (H.V.tidy(H.have('ala_of_ilium', 'auricular_surface'), hole=3e-4, largest=True), 0.0008)}


# ---------------------------------------------------------------- sacrum
def brim_of_sacrum(S, have):
    """The front border of the base of the sacrum, from the front end of one sacroiliac joint to the other: near what lies
    foremost there."""
    joint = S.p[have('sacrum.auricular_surface', of=S)]; end = abs(joint[joint[:, 2].argmax()][0]); out = []
    for x in np.linspace(-end, end, 40):
        q = S.p[np.abs(S.p[:, 0] - x) < 0.001]; out.append(q[q[:, 2].argmax()])
    return S.ridge(calmed(np.array(out), 2), side=0.008, reach=0.006)


class Sacrum:
    """The sacrum with its edges, traced once. marks: the pelvis page's."""

    def __init__(self, V, have):
        self.V, self.have = V, have; self.brim = brim_of_sacrum(V, have)

    @cached_property
    def face(self):
        """The end face of the first vertebra's body."""
        T = spine.Vertebra('sacrum'); return self.V.near(T.p[T.face('above')], 0.0012)

    @cached_property
    def upper(self):
        """What is seen from above and in front beside that face, behind the brim."""
        V = self.V; s = V.side(self.brim); behind = s * np.sign(s[self.face].mean()) > 0; low = V.p[self.face][:, 1].min() - 0.016
        body = V.p[self.face]; beside = np.abs(V.p[:, 0]) > np.interp(V.p[:, 2], [body[:, 2].min(), body[:, 2].max()], [0.021, 0.018])
        front = V.seen(np.array([0.05, 1.12, 0.12])) | V.seen(np.array([-0.05, 1.12, 0.12]))
        return V.tidy(front & behind & beside & (V.p[:, 1] > low) & ~self.face & ~self.processes()[0] & ~self.have('auricular_surface', 'sacral_canal'), piece=5e-4, hole=1e-4)

    def processes(self):
        """The two superior joint processes: the bone that carries the facets for the last lumbar vertebra."""
        T = spine.Vertebra('sacrum'); facet = T.painted(P.Page('vertebral_column').marks['joint.facet@sacrum']['full']); on = np.zeros(len(T.p), bool)
        for sign in (1, -1):
            f = facet & (T.p[:, 0] * sign > 0); on |= T.carries(f) & (T.p[:, 0] * sign > 0) & (T.p[:, 1] > T.p[f, 1].min() - 0.002)
        return self.V.tidy((on | facet)[T.tree.query(self.V.tree.data)[1]], piece=2e-5, hole=2e-5), 0.0008

    def wings(self):
        return self.upper, 0.0015

    def base(self):
        return self.V.tidy(self.upper | self.face, piece=2e-4, hole=1e-4), 0.0015

    def edge(self):
        return self.V.strip(self.brim, LINE), 0.001

    @cached_property
    def relief(self):
        """The pelvic surface seen from the lesser pelvis: across, up, and how far each of its places lies towards the eye."""
        up, way = unit(np.array([0, 1, 0.35])), unit(np.array([0, -0.35, 1])); o = np.array([0, 0.905, -0.05]); x, y = np.arange(-0.04, 0.0401, 0.0005), np.arange(-0.045, 0.045, 0.0005)
        at = o + x[None, :, None] * [1, 0, 0] + y[:, None, None] * up; t = self.V.cast((at + way * 0.15).reshape(-1, 3), np.tile(-way, (at.size // 3, 1)))[0]
        return x, y, np.where(np.isfinite(t), 0.15 - t, -1).reshape(len(y), len(x)), at, way

    def ridges(self):
        """Four lines, each from the inner edge of a front foramen to the one on the other side, along the ground between them
        that stands out."""
        x, y, z, at, way = self.relief; hole = (ndimage.median_filter(z, 33) - z > 0.004) & (np.abs(x) > 0.006) & (np.abs(x) < 0.036); names, _ = ndimage.label(ndimage.binary_opening(hole)); on = np.zeros(len(self.V.p), bool)
        sides = {-1: [], 1: []}
        for i, (r, c) in enumerate(ndimage.find_objects(names), 1):
            if (names == i).sum() > 32 and y[r].mean() > y[0] + 0.012:
                sides[-1 if x[c].mean() < 0 else 1].append((y[r].mean(), y[r.start], y[r.stop - 1], c))
        calm = ndimage.gaussian_filter(z, 2); stands = calm - ndimage.gaussian_filter1d(calm, 14, axis=0); crest = stands == ndimage.maximum_filter1d(stands, 3, axis=0); zero = np.abs(x).argmin()
        for (h, lo, hi, left), (_, lo2, hi2, right) in zip(sorted(sides[-1]), sorted(sides[1])):
            first = [j for j in np.where(crest[:, zero])[0] if abs(y[j] - h) < 0.0065]; k = {zero: y[min(first, key=lambda j: abs(y[j] - h))] if first else h}
            for step, end, a, b in ((-1, left.stop - 1, lo, hi), (1, right.start, lo2, hi2)):
                now = k[zero]
                for c in range(zero + step, end, step):
                    near = [y[j] for j in np.where(crest[:, c])[0] if abs(y[j] - now) < 0.0008]; now = min(near, key=lambda v: abs(v - now)) if near else now
                    if near:
                        k[c] = now
                k = {c: v for c, v in k.items() if (c - end) * step < -8}; k[end] = float(np.clip(now, a, b))
            c = np.array(sorted(k)); w = np.arange(c[0], c[-1] + 1); height = ndimage.gaussian_filter1d(np.interp(w, c, [k[i] for i in c]), 3, mode='nearest')
            r = np.abs(y[:, None] - height).argmin(0); on |= self.V.strip(at[r, w] + way * z[r, w][:, None], 0.0015)
        return on, 0.0008

    @cached_property
    def crests(self):
        """How far out the lateral sacral crest lies at each height (from its upper end up as far out as there)."""
        c = self.V.p[self.have('lateral_sacral_crest')]; y = np.arange(c[:, 1].min(), c[:, 1].max(), 0.002); return np.interp(self.V.p[:, 1], y, [np.abs(c[np.abs(c[:, 1] - h) < 0.003, 0]).mean() for h in y])

    def tuberosity(self):
        V = self.V; low = V.p[self.have('auricular_surface')]; low = low[low[:, 2] < np.percentile(low[:, 2], 3)][:, 1].mean(); m = (np.abs(V.p[:, 0]) > self.crests + 0.003) & (V.p[:, 1] > low) & (V.n[:, 2] < 0.3)
        return V.tidy(m & ~self.have('auricular_surface') & ~self.upper, piece=2e-4, hole=1e-4), 0.0015

    @lru_cache(None)
    def holes(self, front):
        """The four pairs of foramina as one sees them from the pelvis, or from behind: for every point how far beside the nearest one's
        opening it lies and how deep below the ground round it (m); and the outer edges of these openings, from below upward."""
        V = self.V; way = unit(np.array([0, -0.35, 1] if front else [0, 0.15, -1])); up = unit(np.array([0, 1, 0]) - way[1] * way); o = np.array([0, 0.905, -0.05 if front else -0.09]); d = 0.0005; x, y = np.arange(-0.045, 0.0451, d), np.arange(-0.055, 0.0551, d)
        at = o + x[None, :, None] * [1, 0, 0] + y[:, None, None] * up; t = V.cast((at + way * 0.15).reshape(-1, 3), np.tile(-way, (at.size // 3, 1)))[0]; z = np.where(np.isfinite(t), 0.15 - t, -0.06).reshape(len(y), len(x))
        ground = ndimage.median_filter(z, 41); deep = ground - z; names, _ = ndimage.label(ndimage.binary_opening((deep > 0.003) & (np.abs(x) > 0.005) & (np.abs(x) < 0.036))); real = [i for i, k in enumerate(ndimage.find_objects(names), 1) if (names == i).sum() > 30 and deep[names == i].max() > 0.02]
        open_ = np.isin(names, real); beside = ndimage.distance_transform_edt(~open_) * d; q = V.p - o; i, j = (np.clip(np.round((q @ w - k[0]) / d).astype(int), 0, len(k) - 1) for w, k in ((up, y), (np.array([1.0, 0, 0]), x)))
        edges = np.array(sorted((float((o + y[r].mean() * up)[1]), float(np.abs(x[c]).max())) for r, c in (ndimage.find_objects(names)[k - 1] for k in real)))
        return beside[i, j], ground[i, j] - q @ way, edges[::2] / 2 + edges[1::2] / 2

    def foramina(self, front):
        """Their rims, with the walls just inside."""
        beside, deep, _ = self.holes(front); return self.V.tidy((beside < 0.0018) & (deep < 0.006) & (deep > -0.004), piece=5e-6, hole=5e-6), 0.0008

    def lateral_part(self):
        """What lies outward of the foramina, in front, behind and at the side, with the wing above: in front the line through their
        outer edges goes on to where the wing meets the body."""
        V = self.V; q = V.p[self.upper & V.near(V.p[self.face], 0.003)]; q = q[q[:, 2] > np.percentile(q[:, 2], 90)]; corner = [q[:, 1].mean(), np.abs(q[:, 0]).mean()]
        out = [np.abs(V.p[:, 0]) - np.interp(V.p[:, 1], *np.vstack([self.holes(f)[2], *([corner] if f else [])]).T) for f in (True, False)]; m = np.where(V.n[:, 2] > 0, *out) > 0
        return V.tidy((m | self.upper) & ~self.face & ~self.processes()[0], piece=2e-4, hole=2e-4), 0.002

    def dorsal(self):
        V = self.V; m = np.any([V.seen(np.array(o)) for o in ((0, 0.92, -0.35), (0.12, 0.92, -0.32), (-0.12, 0.92, -0.32), (0, 1.08, -0.28), (0, 0.8, -0.25))], axis=0) & (np.abs(V.p[:, 0]) < self.crests + 0.003)
        return V.tidy(m & (V.n[:, 2] < 0.3) & ~self.upper & ~self.face & ~self.have('auricular_surface'), piece=2e-4, hole=1e-4), 0.0015

    def pelvic(self):
        V = self.V; s = V.side(self.brim); over = (s * np.sign(s[self.face].mean()) > 0) & V.near(self.brim, 0.008)
        return V.tidy(np.any([V.seen(np.array(o)) for o in ((0, 0.862, -0.005), (0, 0.9, 0.1), (0, 0.84, 0.05))], axis=0) & ~over & ~self.upper & ~self.face & ~self.processes()[0] & ~self.have('auricular_surface'), piece=2e-4, hole=1.5e-4), 0.0015


# ---------------------------------------------------------------- where sacrum and coccyx meet
def end_face(V, other):
    """The flat end of a bone that is turned to the other one."""
    on = V.looks_at(other.p, 0.014, 0.6)
    for _ in range(4):
        way = unit((V.n[on] * V.a[on, None]).sum(0)); on = V.tidy(V.near(V.p[on], 0.012) & (V.n @ way > 0.86), piece=1e-5, hole=1e-4, largest=True)
    return on


def tail(rim):
    """That end of the sacrum (its apex) or of the coccyx (its base), with a rim so wide round it."""
    def rule(X):
        V = X.V; on = end_face(V, Solid.of(PELVIS, 'coccyx' if V is Solid.of(PELVIS, 'sacrum') else 'sacrum')); return V.near(V.p[on], rim), 0.0006
    return rule


class Coccyx:
    def __init__(self, V, have):
        self.V = V


COCCYX = {'coccyx.base': tail(EDGE), 'joint.sacrococcygeal': tail(JOINT)}
SACRUM = {'sacrum.lateral_part': Sacrum.lateral_part, 'sacrum.anterior_sacral_foramina': lambda S: S.foramina(True), 'sacrum.posterior_sacral_foramina': lambda S: S.foramina(False), 'sacrum.apex': tail(EDGE), 'joint.sacrococcygeal': tail(JOINT), 'sacrum.superior_articular_process': Sacrum.processes, 'sacrum.base': Sacrum.base, 'joint.intervertebral': lambda S: (S.face, 0.0015), 'sacrum.ala': Sacrum.wings, 'pelvis.linea_terminalis': lambda S: (S.brim, None), 'pelvis.pelvic_inlet': Sacrum.edge, 'sacrum.transverse_ridges': Sacrum.ridges,
          'sacrum.sacral_tuberosity': Sacrum.tuberosity, 'sacrum.dorsal_surface': Sacrum.dorsal, 'sacrum.pelvic_surface': Sacrum.pelvic, 'pelvis.lesser_pelvis': Sacrum.pelvic, 'pelvis.pelvic_cavity': Sacrum.pelvic}


def rule_of(rid, at):
    k, _, part = at.partition('@'); own = part.startswith('hip_bone') or not part and k.startswith('hip_bone.'); rules = HIP if own else COCCYX if 'coccyx' in (part, k.split('.')[0]) else SACRUM if part in ('', 'sacrum') else {}
    return rules.get(k) if rid == PELVIS or rid == LEG and own or rid == 'vertebral_column' and k.startswith(('sacrum.', 'coccyx.', 'joint.')) else None


def asked(rid, at):
    return rule_of(rid, at) is not None


def shapes(part, ids, marks, rid):
    """(The bone, {id: (the points that make the landmark, how far its border is evened out)}); one drawn as a line: its places
    and nothing."""
    V = Solid.of(rid, part); one = part if part in ('sacrum', 'coccyx') else 'hip_bone_r'; S = Solid.of(PELVIS, one)       # (the spine's page has the same sacrum and coccyx, the leg's the same hip bone)
    pelvis = marks if rid == PELVIS else P.Page(PELVIS).marks

    def have(*names, of=S):
        """Which points lie in these landmarks of the right side as they are."""
        return np.any([of.painted(pelvis[k]['full']) for k in [n if '.' in n else f"{one.removesuffix('_r')}.{n}" for n in names]], axis=0)
    it = {'sacrum': Sacrum, 'coccyx': Coccyx}.get(one, Hip)(S, have); turn = MIRROR if part.endswith('_l') else np.ones(3); same = None if V is S else S.tree.query(V.tree.data * np.tile(turn, 2))[1]; out = {}
    for at in ids:
        points, soft = rule_of(rid, at)(it); out[at] = (points * turn if soft is None else points if same is None else points[same], soft)
    return V, out
