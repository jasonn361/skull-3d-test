"""Vessels drawn here, on the model's own bones, muscles and ligaments, because Z-Anatomy has no curve for a vessel the
textbook names, or has it on the wrong side of a bone. Each one follows the course two sources agree on (given beside
it); nothing here is a free-hand sketch: every line starts on the centre line of its parent vessel, is pressed onto the
surface the textbook says it lies on, and ends at the structure the textbook names.

leg (lower_limb):
  perforating_arteries, perforating_veins   Z-Anatomy runs its four across the FRONT of the femur. They pass backward
                                            round the bone: redrawn from Z-Anatomy's own origins on the deep femoral
                                            vessels.
  superficial_circumflex_iliac_artery, _vein
  middle_genicular_artery
  posterior_tibial_recurrent_artery
  circumflex_fibular_branch                 (a named branch kept inside the posterior tibial artery's part)
  anterior_medial_malleolar_artery, anterior_lateral_malleolar_artery
  medial_tarsal_arteries

Used by build_paths.py:  BUILT = built.lines(za, REGION, sized, spline)  ->  {id: [polyline [x, y, z, r], ...]}
(za = Z-Anatomy's lines after planes.py, so a line drawn here starts on its parent where the parent is finally drawn).
Run on its own it prints, for every line drawn, its length and how close its tube comes to a bone outside its parent
vessel, and fails when one cuts into a bone:
    LAYER=vessel REGION=lower_limb /tmp/bvenv/bin/python -I tools/vessels/built.py [CLEARED_ZA_LINES_JSON]
Axes (app): x to the body's left (the right leg's medial side is +x), y up, z forward; metres."""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from surf import ROOT, FILES, Model, Union, Tube, arc, step01, smooth, even, pressed, kept_out, with_r, nearest_i, at_y  # noqa: E402


# ------------------------------------------------------------------ the leg
THIN = 0.0003      # the thinnest tube drawn (build_paths.MIN_R)


class Leg:
    def __init__(self, za, spline):
        self.za, self.spline = za, spline
        f = FILES['lower_limb']
        self.m = Model(f['bones'] + f['soft'])
        self.lmk = {l['id']: np.array(l['p']) for l in json.load(open(os.path.join(ROOT, f['landmarks'])))['landmarks']}
        self.parents = {}     # built id -> the vessels its lines start or end on (their tubes may hold its ends)

    def z(self, name, k=0):
        return np.array(self.za[name]['lines'][k], float)

    # -- a bone's shaft as a cylinder of its own: centre and surface radius by height and angle
    def shaft(self, bone, y0, y1):
        ys = np.arange(min(y0, y1) - 0.01, max(y0, y1) + 0.0101, 0.005)
        cen = []
        for y in ys:
            v = self.m(bone).section(y)
            cen.append(v.mean(axis=0))
        cen = np.array(cen)
        surf = self.m(bone)

        def centre(y):
            return np.array([np.interp(y, ys, cen[:, 0]), y, np.interp(y, ys, cen[:, 2])])

        def radius(ang, y):
            c = centre(y)
            d = np.array([np.cos(np.radians(ang)), 0, np.sin(np.radians(ang))])
            ts = np.linspace(0.002, 0.05, 193)
            ins = surf.inside(c[None] + ts[:, None] * d[None])
            return ts[np.where(~ins)[0][0]]
        return centre, radius

    def face_z(self, bone, x, y, side):
        """Where the bone's surface is met at (x, y) coming from behind (side -1) or from the front (side +1)."""
        v = np.asarray(self.m.mesh(bone).vertices)
        zs = np.arange(v[:, 2].min() - 0.002, v[:, 2].max() + 0.002, 0.0004)[::-side]
        ins = self.m(bone).inside(np.column_stack([np.full(len(zs), x), np.full(len(zs), y), zs]))
        return float(zs[np.where(ins)[0][0]]) + side * 0.0002

    def round_bone(self, bone, start, a_end, y_end, clr, end_clr, a_hug=None, others=()):
        """From `start` round a bone's shaft to the angle a_end (degrees about the shaft's own axis: 0 = medial, 90 =
        front, 180 = lateral, -90 = back), sinking from the start's distance onto the bone (clr outside it) and ending
        end_clr outside it at height y_end."""
        centre, radius = self.shaft(bone, start[1], y_end)
        c0 = centre(start[1])
        a0 = np.degrees(np.arctan2(start[2] - c0[2], start[0] - c0[0]))
        if a_end > a0:                       # (always the way round through the back)
            a_end -= 360
        way = [np.asarray(start[:3], float)]
        steps = max(4, int(abs(a0 - a_end) / 15))
        r_start = np.linalg.norm((start[:3] - c0)[[0, 2]])
        for i in range(1, steps + 1):
            t = i / steps
            a, y = a0 + (a_end - a0) * t, start[1] + (y_end - start[1]) * t
            rb = radius(a, y)
            near = step01(min(1.0, abs(a - a0) / abs((a_hug if a_hug is not None else a0 - 60) - a0)))
            r = (1 - near) * max(r_start, rb + clr) + near * (rb + clr) if i < steps else rb + end_clr
            c = centre(y)
            way.append(c + r * np.array([np.cos(np.radians(a)), 0, np.sin(np.radians(a))]))
        line = self.spline(way, 0.002)
        s = arc(line)
        lead_in = float(s[min(len(s) - 1, nearest_i(line, way[min(2, len(way) - 1)]))])
        return pressed(self.m(bone), line, clr, lead=(max(lead_in, 0.004), 0.006), others=others)

    # ---------------------------------------------------------------------------------------------- thigh
    def perforating(self):
        """Các động mạch xuyên and the veins that run with them.
        Course: 'they perforate the tendon of the adductor magnus to reach the back of the thigh ... pass backward near
        the linea aspera' (Gray's 1918 through Wikipedia, Perforating arteries); 'chúng xuyên qua gân bám tận của các cơ
        khép, ở gần đường ráp' (Y Hà Nội); 'posteriorly, they lie deep to biceps femoris muscle and travel to enter the
        vastus lateralis muscle' (Elsevier Complete Anatomy, Perforating femoral arteries).
        Drawn: from Z-Anatomy's own origin on the deep femoral artery, backward on the medial side of the shaft,
        across the linea aspera against the bone (between it and the short head of biceps), ending behind and lateral
        to the shaft where vastus lateralis begins (under gluteus maximus at the top one). Z-Anatomy's thickness is
        kept (2 mm wide beyond its start), no wider than the deep femoral artery where it leaves it.
        The veins run with their arteries (a deep vein accompanies the artery of its name: VTT, Y Hà Nội): beside the
        artery on the bone, then forward to Z-Anatomy's own junction on the deep femoral vein, which lies in front of
        the artery in this model."""
        dfa, dfv = self.z('Deep femoral artery.r'), self.z('Deep femoral vein.r')
        femur = self.m('femur')
        art, vein = [], []
        for k in range(4):
            a = self.z('Perforating femoral arteries.r', k)
            a[0, :3] = dfa[nearest_i(dfa, a[0]), :3]      # (planes.py has moved the parent since)
            P = self.round_bone('femur', a[0], -135.0, a[-1, 1], 0.0020, 0.0030, a_hug=-45.0)
            parent = dfa[nearest_i(dfa, a[0]), 3]
            ra = np.maximum(np.minimum(np.interp(arc(P) / arc(P)[-1], arc(a) / arc(a)[-1], a[:, 3]), parent), THIN)
            art.append(np.column_stack([P, ra]))
            v = self.z('Perforating veins.r', k)          # (Z-Anatomy lists a vein from its far end to the deep femoral vein)
            join = dfv[nearest_i(dfv, v[-1]), :3]
            rv = float(np.median(v[:, 3]))
            gap = float(np.median(ra)) + rv + 0.0004
            off = gap if join[1] > a[0, 1] else -gap      # (on the side of the artery its junction is on, so they do not cross)
            on = np.where(femur.sdist(P) < 0.0020 + 0.0012)[0]
            side = pressed(femur, P[on[0]:] + np.array([0.0, off, 0.0]), 0.0020, lead=(0.0, 0.0), rounds=3)[::-1]
            ctrl = list(side[::4]) + ([side[-1]] if (len(side) - 1) % 4 else []) + [join]
            Q = kept_out(self.spline(ctrl, 0.002), [(Tube(art[-1]), rv + 0.0004), (Tube(dfa), rv + 0.0004), (femur, 0.0020)])
            parent = dfv[nearest_i(dfv, join), 3]
            rq = np.maximum(np.minimum(np.interp(arc(Q) / arc(Q)[-1], arc(v) / arc(v)[-1], v[:, 3]), parent), THIN)
            vein.append(np.column_stack([Q, rq]))
        self.parents['perforating_arteries'] = ['Deep femoral artery.r']
        self.parents['perforating_veins'] = ['Deep femoral vein.r']
        return art, vein

    # ---------------------------------------------------------------------------------------------- groin
    def front_z(self, x, y, names=('sartorius', 'tensor_fasciae_latae', 'iliacus', 'psoas_major', 'pectineus', 'rectus_femoris',
                                   'adductor_longus', 'hip_bone', 'femur')):
        """The front-most surface (z) of the thigh's muscles and bones at (x, y)."""
        if not hasattr(self, '_front'):
            v = np.concatenate([np.asarray(self.m.mesh(n).vertices) for n in names])
            self._front = (cKDTree(v[:, :2]), v)
        tree, v = self._front
        i = tree.query_ball_point([x, y], 0.006)
        return v[i, 2].max() if i else None

    def superficial_circumflex_iliac(self):
        """Động mạch mũ chậu nông and its vein.
        Artery: 'arises close to the superficial epigastric artery, and, piercing the fascia lata, runs lateralward,
        parallel with the inguinal ligament, as far as the crest of the ilium' (Gray's 1918 through Wikipedia); 'chạy lên
        trên về phía gai chậu trước trên' (Y Hà Nội).
        Vein: 'venae comitantes of the superficial circumflex iliac artery ... usually empties into the great saphenous
        vein just proximal to where it itself empties into the femoral vein ... runs superficially across the femoral
        artery' (Wikipedia); VTT: the great saphenous vein receives it.
        Drawn: from the femoral artery just below the origin of the superficial epigastric artery, under the skin (2.5
        mm in front of the muscles and the bone), below and along the inguinal ligament (the line from the pubic
        tubercle to the anterior superior iliac spine) to end 1 cm below and medial to that spine. As thin as Z-Anatomy
        draws its neighbour, the superficial external pudendal artery."""
        fa, sea, gsv = self.z('Femoral artery.r'), self.z('Superficial epigastric artery.r'), self.z('Great saphenous vein.r')
        asis, tub = self.lmk['hip_bone.anterior_superior_iliac_spine'], self.lmk['hip_bone.pubic_tubercle']
        start = at_y(fa, sea[0, 1] - 0.004)[:3]
        lig = (asis - tub) / np.linalg.norm(asis - tub)
        end_xy = (asis + (-0.010) * lig)[:2] + np.array([0.0, -0.008])        # (1 cm along the ligament from the spine, 8 mm below it)

        def under_skin(xy0, xy1, n, lift):
            pts = []
            for t in np.linspace(0, 1, n):
                x, y = xy0 + t * (xy1 - xy0)
                pts.append([x, y, self.front_z(x, y) + lift])
            return np.array(pts)
        skin = under_skin(start[:2] + 0.012 * (end_xy - start[:2]) / np.linalg.norm(end_xy - start[:2]), end_xy, 40, 0.0025)
        skin[:, 2] = smooth(skin[:, 2][:, None], 8, keep=1)[:, 0]
        artery = even(smooth(np.vstack([start, skin]), 3))
        # the vein: beside the artery (3 mm below it), then in front of the femoral artery to the great saphenous vein,
        # 1 cm before that vein ends in the femoral vein
        top = gsv if gsv[0, 1] > gsv[-1, 1] else gsv[::-1]
        s = arc(top)
        join = top[int(np.argmin(abs(s - 0.010)))]
        down = np.array([lig[1], -lig[0]]) * (1 if lig[0] < 0 else -1)          # (in the frontal plane, at right angles to the ligament, downward)
        down = down / np.linalg.norm(down) * (1 if down[1] < 0 else -1)
        side = skin[::-1].copy()
        side[:, :2] += 0.003 * down
        cross_x = fa[nearest_i(fa, [fa[0, 0], join[1], 0]), 0]
        keep = side[side[:, 0] < cross_x - 0.012]                              # (lateral to the femoral artery)
        over = np.array([cross_x, 0.5 * (keep[-1, 1] + join[1]), at_y(fa, 0.5 * (keep[-1, 1] + join[1]))[2] + at_y(fa, join[1])[3] + 0.0015])
        vein = even(smooth(np.vstack([keep, over, join[:3]]), 3))
        self.parents['superficial_circumflex_iliac_artery'] = ['Femoral artery.r']
        self.parents['superficial_circumflex_iliac_vein'] = ['Great saphenous vein.r']
        return [with_r(artery, 0.0007, THIN)], [with_r(vein, THIN, 0.0007)]

    # ---------------------------------------------------------------------------------------------- knee
    def middle_genicular(self):
        """Động mạch gối giữa.
        'arises from the anterolateral surface of the popliteal artery ... distal to the superior genicular arteries,
        and between ... the medial condyle of femur and the lateral condyle ... pierces the oblique popliteal ligament
        and the joint capsule ... supplies the anterior cruciate ligament and the posterior cruciate ligament'
        (Wikipedia, Middle genicular artery); 'động mạch gối giữa xuyên qua mặt sau bao khớp gối để cấp máu cho các cấu
        trúc trong bao khớp' (Y Hà Nội).
        Drawn: from the popliteal artery behind the intercondylar fossa (below the sural arteries, above the inferior
        genicular arteries), straight forward through the oblique popliteal ligament and the capsule into the fossa,
        then down between the two cruciate ligaments."""
        pa = self.z('Popliteal artery.r')
        fossa = self.lmk['femur.intercondylar_fossa']
        start = at_y(pa, fossa[1] + 0.004)[:3]
        acl, pcl = self.m.mesh('anterior_cruciate'), self.m.mesh('posterior_cruciate')
        between = 0.5 * (np.asarray(acl.centroid) + np.asarray(pcl.centroid))
        obl = self.m('oblique_popliteal')
        through, _ = obl.closest(0.5 * (start + np.array([fossa[0], start[1] - 0.004, fossa[2] - 0.006])))
        notch = np.array([fossa[0], fossa[1] - 0.008, fossa[2] - 0.006])     # (in the opening of the fossa, under its roof)
        line = self.spline([start, through[0], notch, between], 0.0015)
        P = even(line, 0.0015)
        self.parents['middle_genicular_artery'] = ['Popliteal artery.r']
        return [with_r(P, 0.0008, 0.0004)]

    def posterior_tibial_recurrent(self):
        """Động mạch quặt ngược chày sau.
        'given off from the anterior tibial before that vessel passes through the interosseous space. It ascends in
        front of the popliteus, which it supplies, and anastomoses with the inferior genicular branches of the
        popliteal artery, giving an offset to the tibiofibular joint' (Gray's 1918); 'tách ra lúc động mạch chày trước
        còn nằm ở ngăn mạc cẳng chân sau. Nó đi lên tiếp nối với nhánh gối dưới ngoài của động mạch khoeo' (Y Hà Nội).
        Drawn: from the anterior tibial artery 8 mm after its origin (it reaches the gap above the interosseous
        membrane 23 mm after it), up the back of the tibia against the bone, so in front of popliteus, to end on the
        back of the lateral condyle behind the tibiofibular joint."""
        ata = self.z('Anterior tibial artery.r')
        down = ata if ata[0, 1] > ata[-1, 1] else ata[::-1]                  # (from its origin on the popliteal artery)
        start = down[int(np.argmin(abs(arc(down) - 0.008))), :3]
        facet = self.lmk['fibula.head_articular_facet']
        end = facet + np.array([0.004, 0.012, -0.012])                      # (behind and above the joint, on the tibia)
        tib = self.m('tibia')
        back = []
        for t in np.linspace(0.3, 1.0, 6):                                  # (straight up the bone's back surface)
            x, y = (start + t * (end - start))[:2]
            back.append([x, y, self.face_z('tibia', x, y, -1) - 0.0012])
        P = pressed(tib, self.spline([start] + back, 0.002), 0.0012, lead=(0.006, 0.0), others=[(self.m('fibula'), 0.0012)])
        self.parents['posterior_tibial_recurrent_artery'] = ['Anterior tibial artery.r']
        return [with_r(P, 0.0006, THIN)]

    def circumflex_fibular(self):
        """Nhánh mũ mác (kept inside the posterior tibial artery's part as its named branch).
        'a branch of the posterior tibial artery ... winds around the neck of the fibula and joins patellar network'
        (Wikipedia, Circumflex fibular artery); 'nhánh mũ mác đi ra ngoài quanh cổ xương mác, nối với động mạch gối
        dưới ngoài' (Y Hà Nội).
        Drawn: from the start of the posterior tibial artery, laterally behind the neck of the fibula and round its
        lateral side, against the bone, to its front."""
        pta = np.vstack([self.z('Popliteal artery.r'), self.z('Posterior tibial artery.r')])
        neck = self.lmk['fibula.neck']
        below = pta[pta[:, 1] < self.z('Anterior tibial artery.r')[:, 1].max()]      # (below the origin of the anterior tibial artery)
        start = at_y(below, neck[1] + 0.002)[:3]
        P = self.round_bone('fibula', start, 130.0, neck[1] + 0.006, 0.0012, 0.0015, a_hug=-80.0, others=[(self.m('tibia'), 0.0012)])
        self.parents['circumflex_fibular_branch'] = ['Popliteal artery.r', 'Posterior tibial artery.r']
        return [with_r(P, 0.0006, THIN)]

    # ---------------------------------------------------------------------------------------------- ankle and foot
    def malleolar(self):
        """Động mạch mắt cá trước trong, động mạch mắt cá trước ngoài.
        Medial: 'arises about 5 cm above the ankle-joint, and passes behind the tendons of the extensor hallucis longus
        and tibialis anterior, to the medial side of the ankle, upon which it ramifies' (Gray's 1918 through
        Wikipedia); 'tách ra ở trên khớp cổ chân khoảng 5 cm; nó đi vào trong' (Y Hà Nội).
        Lateral: 'passes beneath the tendons of the extensor digitorum longus and peroneus tertius and supplies the
        lateral side of the ankle' (Gray's 1918); 'arises from the anterior tibial artery on the anterior surface of
        the distal tibia ... travels inferolaterally, deep to the tendons of the extensor digitorum longus and the
        fibularis tertius' (Elsevier Complete Anatomy); 'đi tới mặt ngoài cổ chân' (Y Hà Nội).
        Drawn against the bone, so behind the tendons: the medial one from the anterior tibial artery 5 cm above where
        it becomes the dorsalis pedis artery, across the front of the tibia to the front of the medial malleolus; the
        lateral one from lower on the artery, still on the front of the lower end of the tibia (3 cm above the joint;
        the sources give it no height), down and laterally over the tibia and the front of the tibiofibular joint to
        the front of the lateral malleolus."""
        ata = self.z('Anterior tibial artery.r')
        ankle = min(ata[0, 1], ata[-1, 1])                                   # (the artery ends at the ankle joint)
        up = ata if ata[0, 1] < ata[-1, 1] else ata[::-1]
        mm, lm = self.lmk['tibia.medial_malleolus'], self.lmk['fibula.lateral_malleolus']
        tib, fib = self.m('tibia'), self.m('fibula')
        s_med = at_y(up, ankle + 0.050)[:3]
        e_med = mm + np.array([-0.004, 0.006, 0.010])                        # (front edge of the medial malleolus)
        crest, _ = tib.closest(0.5 * (s_med + e_med) + np.array([0.004, 0.004, 0.02]))
        med = pressed(tib, self.spline([s_med, crest[0], e_med], 0.002), 0.0011, lead=(0.008, 0.0))
        s_lat = at_y(up, ankle + 0.030)[:3]
        e_lat = lm + np.array([0.004, 0.012, 0.012])                         # (front of the lateral malleolus)
        both = Union(tib, fib)
        way, _ = tib.closest(0.5 * (s_lat + e_lat) + np.array([0.0, 0.0, 0.01]))
        lat = pressed(both, self.spline([s_lat, way[0], e_lat], 0.002), 0.0011, lead=(0.006, 0.0), rounds=6)
        self.parents['anterior_medial_malleolar_artery'] = self.parents['anterior_lateral_malleolar_artery'] = ['Anterior tibial artery.r']
        return [with_r(med, 0.0006, THIN)], [with_r(lat, 0.0006, THIN)]

    def medial_tarsal(self):
        """Các động mạch cổ chân trong.
        'two or three small branches which ramify on the medial border of the foot and join the medial malleolar
        network' (Gray's 1918 through Wikipedia); 'động mạch cổ chân ngoài và động mạch cổ chân trong, cả hai tham gia
        vào các mạng mạch mắt cá' (Y Hà Nội).
        Drawn: two, from the dorsalis pedis artery where it crosses the navicular and the medial cuneiform, medially
        over those bones (against them) to the medial border of the foot."""
        dpa = self.z('Dorsalis pedis artery.r')
        tarsus = Union(*(self.m(b) for b in ('navicular', 'medial_cuneiform', 'intermediate_cuneiform', 'talus')))
        out = []
        for bone, back in (('navicular', 0.0), ('medial_cuneiform', 0.004)):
            s = self.m(bone)
            _, d = s.closest(dpa[:, :3])
            cand = np.where(d < d.min() + 0.0015)[0]
            start = dpa[cand[len(cand) // 2], :3]
            v = np.asarray(self.m.mesh(bone).vertices)
            medial = v[v[:, 0] > np.quantile(v[:, 0], 0.97)]                 # (the bone's medial face)
            end = medial[np.argmin(abs(medial[:, 2] - (start[2] - back)))]
            mid, _ = s.closest(0.5 * (start + end) + np.array([0.004, 0.006, 0]))
            P = pressed(tarsus, self.spline([start, mid[0], end], 0.0015), 0.0010, lead=(0.003, 0.0), rounds=6)
            out.append(with_r(P, 0.0005, THIN))
        self.parents['medial_tarsal_arteries'] = ['Dorsalis pedis artery.r']
        return out

    def all(self):
        pa, pv = self.perforating()
        sa, sv = self.superficial_circumflex_iliac()
        med, lat = self.malleolar()
        return {
            'perforating_arteries': pa, 'perforating_veins': pv,
            'superficial_circumflex_iliac_artery': sa, 'superficial_circumflex_iliac_vein': sv,
            'middle_genicular_artery': self.middle_genicular(),
            'posterior_tibial_recurrent_artery': self.posterior_tibial_recurrent(),
            'circumflex_fibular_branch': self.circumflex_fibular(),
            'anterior_medial_malleolar_artery': med, 'anterior_lateral_malleolar_artery': lat,
            'medial_tarsal_arteries': self.medial_tarsal(),
        }


def lines(za, region, sized=None, spline=None):
    if region != 'lower_limb':
        return {}
    return Leg(za, spline).all()


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if args:
        za = json.load(open(args[0]))
    else:
        import build_paths                 # (the lines as the build reads them: measured sizes, lifted off the bones)
        za = build_paths.za

    def spline(ctrl, step=0.002):          # (as build_paths.spline)
        P = np.asarray(ctrl, float)
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        out = []
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            n = max(2, int(np.linalg.norm(p2 - p1) / step))
            for t in np.linspace(0, 1, n, endpoint=False):
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(P[-2])
        return np.array(out)
    leg = Leg(za, spline)
    built = leg.all()
    bones = [b[:-2] for b in sorted(Model(FILES['lower_limb']['bones']).g)]
    bad = 0
    for name, ls in built.items():
        own = [Tube(l) for p in leg.parents[name] for l in za[p]['lines']]
        for k, l in enumerate(ls):
            l = np.asarray(l)
            free = ~np.any([t.holds(l[:, :3], 0.0002) for t in own], axis=0)       # (outside the vessel it starts or ends on)
            gaps = {b: float((leg.m(b).sdist(l[free, :3]) - l[free, 3]).min()) for b in bones
                    if np.all(l[free, :3].max(0) > np.asarray(leg.m.mesh(b).vertices).min(0) - 0.01) and np.all(l[free, :3].min(0) < np.asarray(leg.m.mesh(b).vertices).max(0) + 0.01)}
            b, g = min(gaps.items(), key=lambda kv: kv[1])
            flag = '' if g > -0.0002 else '   <-- cuts into the bone'
            bad += g <= -0.0002
            print(f'{name} {k}: {len(l)} points, {arc(l)[-1] * 1000:.0f} mm, {l[:, 3].max() * 2000:.1f} to {l[:, 3].min() * 2000:.1f} mm wide, '
                  f'nearest bone {b}: tube {g * 1000:+.1f} mm from it{flag}')
    sys.exit(1 if bad else 0)
