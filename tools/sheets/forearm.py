"""The muscles at the back border of the right ulna: extensor carpi ulnaris, flexor carpi ulnaris and the anconeus (build.py arm
does this first, landmarks.py paints their ends there anew).

In the source model the ulnar head of extensor carpi ulnaris runs down inside the ulna, half of its surface in the bone; the
ulnar head of flexor carpi ulnaris ends up to 6 mm deep in it, 4 to 7 mm in front of the back border; the anconeus and the
humeral head of extensor carpi ulnaris lap over the border by up to 5 mm.
What the books say:
    flexor carpi ulnaris      its ulnar head from the olecranon and the back border of the ulna (VTT p. 88)
    extensor carpi ulnaris    from the lateral epicondyle and the back border of the ulna, by an aponeurosis that it shares with
                              flexor carpi ulnaris and flexor digitorum profundus (Gray; Kenhub); its belly on the back of the ulna,
                              its tendon in the groove on the back of the ulnar head, to the base of metacarpal V (VTT p. 91)
    anconeus                  the outer side of the olecranon and the back surface of the ulna (VTT p. 91), above the oblique ridge that
                              runs down to the back border (Gray, Body of ulna)
    back border               right under the skin (VTT p. 78), and so between extensor and flexor carpi ulnaris; the inner part of the
                              back surface is covered by extensor carpi ulnaris (Gray, Body of ulna)

The correction, every height for itself: the ulnar head of extensor carpi ulnaris goes to the hollow that its humeral head
leaves for it behind the bone (SHIFT), and below the belly into that head's tendon, which is led on to metacarpal V (WAY; in the
source it ends short of it, on the triquetrum). What laps over the border on the outer side is pushed back to it, and grows
thicker by half of what it loses in width. The end of flexor carpi ulnaris slides round the bone back to the border.
A place is told by its height y, its angle round the axis of the bone, counted from the border to the outer side, and its
distance s from the bone."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import reshape
from thigh import SUNK, Shaft, smooth
from wrap import MM, inside, mesh, section

ECU, FCU, ANCONEUS = ('muscle.%s_r' % n for n in ('extensor_carpi_ulnaris', 'flexor_carpi_ulnaris', 'anconeus'))
ULNA = 'ulna_r'
# the axis of the bone, and the ridge of its back border (height, x, z; mm)
AXIS = np.array([[856, -244.0, 10.8], [868, -245.6, 12.6], [878, -244.4, 10.2], [888, -242.3, 7.2], [898, -240.4, 4.6], [908, -238.7, 2.0], [918, -237.2, -.6], [928, -236.0, -3.5], [938, -235.1, -6.6], [948, -234.5, -9.7], [958, -234.0, -12.6], [968, -233.7, -15.4], [978, -233.4, -18.1],
                 [988, -233.1, -20.9], [998, -232.6, -23.9], [1008, -231.9, -27.3], [1018, -230.9, -30.9], [1028, -229.5, -34.0], [1038, -227.8, -36.6], [1048, -225.8, -38.7], [1058, -223.5, -40.6], [1068, -221.0, -42.2], [1078, -218.5, -43.8], [1088, -216.4, -45.6], [1098, -214.8, -47.8], [1110, -213.6, -50.5]])
BACK = np.array([[862, -243.3, 6.3], [874, -240.8, 4.6], [886, -239.0, 2.4], [898, -237.4, -.8], [910, -235.8, -3.9], [922, -234.4, -7.6], [934, -233.5, -11.3], [946, -232.5, -15.0], [958, -231.8, -18.7], [970, -231.6, -22.5],
                 [982, -231.8, -26.3], [994, -231.6, -30.1], [1006, -230.4, -34.8], [1018, -229.0, -39.4], [1030, -227.7, -43.7], [1042, -225.4, -47.3], [1054, -222.7, -50.5], [1066, -220.9, -53.9], [1078, -218.0, -57.1], [1088, -215.1, -59.4]])
# how far the ulnar head of extensor carpi ulnaris goes (height; x, z), found height by height: clear of the bone and of its neighbours, in touch with the humeral head
SHIFT = np.array([[900, -2.9, -12.4], [914, -2.8, -11.4], [928, -4.3, -10.6], [942, -5.3, -11.0], [956, -5.1, -10.8], [970, -5.8, -11.1], [984, -6.0, -11.0], [998, -5.6, -11.5], [1012, -6.0, -12.6], [1020, -6.1, -12.8]])
# the middle of the common tendon from the head of the ulna to the base of metacarpal V (height, x, z)
WAY = np.array([[858, -242.2, 6.1], [852, -242.6, 10.6], [846, -241.1, 14.9], [840, -240.6, 18.1], [834, -241.0, 21.2], [829, -240.2, 23.7]])
LONGER = 875 * MM, 841.5 * MM, 829.5 * MM      # below the first height the tendon is drawn out, so that its end comes from the second to the third
JOINS = 920 * MM, 890 * MM                    # between these heights the ulnar head goes into the tendon
WITHIN = .55                                  # and is so thick there
SLIM = 922 * MM                               # below this both are tendon
EDGE, TIP = 1.5, -1.5                         # how near to the border (degrees) the muscles on its outer side end, and flexor carpi ulnaris
FOLDS, GROWS = 45, .5                         # what is pushed back lies between the border and this angle; the share of the lost width that it gains in thickness
ORIGIN = 905 * MM, 935 * MM                   # flexor carpi ulnaris arises from the border down to here (the upper two thirds)
INNER_BACK = dict(p=(-.2345, .900, -.004), q=(-.2335, .985, -.021), up=(1, 0, -1), sides=(-85, 85), wide=50 * MM)      # from here flexor carpi ulnaris is seen where a nerve of the skin runs over its end (build.THEN)
ALONG = {ECU: (930, 1034), FCU: (935, 1088)}  # between these heights (mm) the two arise from the border
HS = np.arange(894, 1104, 4) * MM
FINE = {'full': (.25 * MM, .15 * MM, 7 * MM, .5 * MM), 'medium': (.5 * MM, .3 * MM, 12 * MM, .8 * MM), 'low': (1.2 * MM, .8 * MM, 22 * MM, 1 * MM)}      # see reshape.reshaped
AT_ULNA = {ECU: 'origin', FCU: 'origin', ANCONEUS: 'insertion'}      # the ends of these muscles at the ulna: landmarks.py paints them anew


class Ulna(Shaft):
    """the ulna of one level: the angle is counted from the back border, + to the outer side"""

    def __init__(self, bone):
        super().__init__(bone, AXIS); self.back = PchipInterpolator(BACK[:, 0] * MM, BACK[:, 1:] * MM)

    def zero(self, y):
        d = self.back(np.clip(y, BACK[0, 0] * MM, BACK[-1, 0] * MM)) - self.axis(y); return np.degrees(np.arctan2(d[:, 0], d[:, 1]))

    def to(self, p):
        a, s = super().to(p); return (a - self.zero(p[:, 1]) + 180) % 360 - 180, s

    def at(self, a, s, y):
        return super().at(a + self.zero(y), s, y)


def border(low, high):
    """points of the back border, a mm apart (heights in mm)"""
    y = np.arange(low, high + 1) * MM; c = PchipInterpolator(BACK[:, 0] * MM, BACK[:, 1:] * MM)(y); return np.stack([c[:, 0], y, c[:, 1]], 1)


def fixed(part, on):
    """what the end of a muscle is painted round (landmarks.py): the ridge itself, where the muscle arises from it, and not the
    whole border, along which its tendon runs on; the anconeus wherever it lies on the ulna"""
    return [(ULNA, None)] if part == ANCONEUS else [(b, ALONG[part]) if part in ALONG and m == 'ulna.posterior_border' else (b, m) for b, m in on]


def pieces(d):
    """the closed pieces of a part, the one that reaches lowest first: their points"""
    v, f = d['POSITION'], d['indices']; n = len(v); lab = connected_components(coo_matrix((np.ones(2 * len(f)), (f[:, [0, 1]].ravel(), f[:, [1, 2]].ravel())), shape=(n, n)), directed=False)[1]; big = np.argsort(-np.bincount(lab))[:2]; low = [v[lab == k, 1].min() for k in big]
    return lab, [int(k) for k in big[np.argsort(low)]]


def squeezed(a, lo, hi):
    """angles from lo (in front of the border) to FOLDS brought to between EDGE and FOLDS, most of it near the border; and how
    much narrower the muscle gets there"""
    hi = np.minimum(hi, FOLDS); wide = (hi - np.minimum(lo, EDGE)) / (hi - EDGE); first = np.maximum(2 - wide, .35); t = np.clip((a - lo) / np.maximum(hi - lo, 1), 0, 1); b = EDGE + (hi - EDGE) * (first * t + (3 - 2 * first - wide) * t ** 2 + (first + wide - 2) * t ** 3)
    k = np.maximum((first + 2 * (3 - 2 * first - wide) * t + 3 * (first + wide - 2) * t ** 2) / wide, .2); there = (lo < EDGE) & (a < hi); return np.where(there, b, a), np.where(there, k, 1.)


class Forearm:
    """the correction, from the detailed model: (part, piece, points) -> points"""

    def __init__(self, P):
        self.ulna = Ulna(P[ULNA]); self.tab = {}; d = {n: dict(POSITION=P[n][0], indices=P[n][1]) for n in (ECU, FCU, ANCONEUS)}; lab, (short, head) = self.heads(ECU, d[ECU]); v, f = P[ECU]; one = lambda k: (v, f[lab[f[:, 0]] == k])   # noqa: E731
        self.tendon, self.lower = self.middle(one(short)), self.middle(one(head)); self.shift = PchipInterpolator(SHIFT[:, 0] * MM, SHIFT[:, 1:] * MM)
        # the way of the common tendon by height: its own down to the head of the ulna, then WAY
        h = np.arange(864, 921, 8) * MM; self.way = PchipInterpolator(np.r_[WAY[::-1, 0] * MM, h], np.concatenate([WAY[::-1, 1:] * MM, self.tendon(h)]))
        self.span('main', one(short)); q = one(head); self.span('head', (self.moved(q[0]), q[1])); self.span('anconeus', P[ANCONEUS]); lab, (_, own) = self.heads(FCU, d[FCU]); v, f = P[FCU]; self.span('flexor', (v, f[lab[f[:, 0]] == own]), 2.5 * MM)

    @staticmethod
    def heads(name, d):
        """which piece is the head from the humerus, which the one from the ulna"""
        lab, (low, high) = pieces(d); return lab, (low, high) if name == FCU else (high, low)

    @staticmethod
    def middle(vf):
        """the middle of a tendon by height"""
        y = np.arange(vf[0][vf[1], 1].min() + 6 * MM, .925, 3 * MM); c = np.array([section({0: vf}, [0], h).mean(0)[[0, 2]] for h in y]); f = PchipInterpolator(y, gaussian_filter1d(c, .8, axis=0, mode='nearest')); g = f.derivative(); return lambda h: f(np.clip(h, y[0], y[-1])) + np.where(np.asarray(h) < y[0], np.asarray(h) - y[0], 0)[..., None] * g(y[0])

    def span(self, name, vf, near=None):
        """between which angles it lies at every height (near: its edge towards the border, right at the bone)"""
        y, lo, hi = [], [], []; there = vf[0][vf[1], 1]
        for h in HS[(HS > there.min() + 1 * MM) & (HS < there.max() - 1 * MM)]:
            a, s = self.ulna.to(section({0: vf}, [0], h)); a = a if near is None else a[(s < near) & (a > -100) & (a < 60)]
            if len(a):
                y.append(h); lo.append(a.min()); hi.append(a.max())
        lo, hi = (gaussian_filter1d(x, 1.5, mode='nearest') for x in (lo, hi)); self.tab[name] = lambda h: (np.interp(h, y, lo), np.interp(h, y, hi))

    def moved(self, p):
        """the ulnar head of extensor carpi ulnaris to its place behind the bone"""
        return p + (lambda s: np.stack([s[:, 0], 0 * s[:, 0], s[:, 1]], 1))(self.shift(np.clip(p[:, 1], SHIFT[0, 0] * MM, SHIFT[-1, 0] * MM)))

    def back(self, p, name):
        """what laps over the border back to its outer side, and out of the bone"""
        a, s = self.ulna.to(p); y = p[:, 1]; b, k = squeezed(a, *self.tab[name](y)); r, q = self.ulna.radius(a + self.ulna.zero(y), y), self.ulna.radius(b + self.ulna.zero(y), y); u = ((r + np.maximum(s, 0)) ** 2 - r ** 2) * (1 + (1 / k - 1) * GROWS)
        t = np.where(s > 0, np.sqrt(q ** 2 + u) - q, np.maximum(.3 * s, -SUNK)); w = smooth((y - HS[0]) / (8 * MM)) * smooth((1.110 - y) / (6 * MM)); return p + (self.ulna.at(b, t, y) - p) * w[:, None]

    def __call__(self, pid, own, p):
        """own: of the head from the ulna"""
        p = np.asarray(p, float); y = p[:, 1]; flat = lambda c, h: np.stack([c[:, 0], h, c[:, 1]], 1)      # noqa: E731
        if pid == ANCONEUS:
            return self.back(p, 'anconeus')
        if pid == FCU:
            if not own:
                return p
            a, s = self.ulna.to(p); edge = self.tab['flexor'](y)[1]; w = (1 - smooth((s - 1 * MM) / (10 * MM))) * np.clip((a + 130) / 60, 0, 1) * smooth((y - ORIGIN[0]) / (ORIGIN[1] - ORIGIN[0])); return self.ulna.at(a + np.maximum(TIP - edge, 0) * w, np.where(s < 0, np.maximum(.3 * s, -SUNK), s), y)
        top, end, to = LONGER; h = y - (end - to) * smooth((top - y) / (top - end) / 2) * 2 * (y < top)
        if not own:
            q = self.back(p, 'main'); n = p - flat(self.tendon(y), y); return np.where((y < top)[:, None], flat(self.way(h), h) + n * (1 - .25 * smooth((.852 - h) / (14 * MM)))[:, None], q)
        w = smooth((JOINS[0] - y) / (JOINS[0] - JOINS[1]))[:, None]; h = np.maximum(y, to + .5 * MM); n = p - flat(self.lower(y), y); return self.back(self.moved(p), 'head') * (1 - w) + (flat(self.way(h), h) + n * WITHIN * [1, 0, 1]) * w


def done(P):
    """the correction is in the model already: the ulnar head of extensor carpi ulnaris is not in the bone"""
    v, f = P[ECU]; lab, _ = pieces(dict(POSITION=v, indices=f)); return not inside(mesh(P[ULNA]), v[f].mean(1)).mean() > .05


def correct(L, marks):
    """the three muscles of every level (build.Level) to their new shape; what is painted on them goes along"""
    P = L['full'].shapes()
    if done(P):
        return
    to = Forearm(P)
    for lv, X in L.items():
        F = X.files['muscles']; ulna = Ulna(X.shapes()[ULNA])

        def hold(p, was, far):
            i = far > 1e-6; q = p.copy(); a, s = ulna.to(p[i]); q[i] = np.where(((s < -1.3 * SUNK) & (p[i, 1] > ulna.ends[0]))[:, None], ulna.at(a, np.full(len(a), -1.3 * SUNK), p[i, 1]), p[i]); return q

        def how(pid):
            def f(d):
                lab, _ = pieces(d) if pid != ANCONEUS else (np.zeros(len(d['POSITION']), int), 0); own = to.heads(pid, d)[1][1] if pid != ANCONEUS else 0; out, was, n = [], [], 0
                for k in np.unique(lab):
                    i = np.nonzero(lab == k)[0]; at = np.full(len(lab), -1); at[i] = np.arange(len(i)); q = {x: at[y[lab[y[:, 0]] == k]] if x == 'indices' else y[i] for x, y in d.items()}
                    q, w = reshape.reshaped(q, lambda p: to(pid, k == own, p), FINE[lv], hold, lambda p: (lambda a, s: (np.abs(a) < 8) & (s < 2 * MM))(*ulna.to(p)), still=(lambda was: was[:, 1] < SLIM) if pid == ECU else None); q['indices'] = q['indices'] + n; n += len(w); out.append(q); was.append(w)
                return {x: np.concatenate([q[x] for q in out]) for x in d}, np.concatenate(was)
            return f
        for pid in AT_ULNA:
            reshape.change(F, marks, pid, lv, how(pid))
