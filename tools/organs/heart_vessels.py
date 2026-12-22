"""The heart's own vessels: the coronary arteries and the cardiac veins, as tubes on the fitted heart.

Parts, after the Võ Trường Toản lecture, 7.2.1.5 (book pages 163 to 166): the right and the left coronary artery, each
with its branches; the great cardiac vein, the coronary sinus, the anterior, the middle and the small cardiac vein, the
posterior vein of the left ventricle, the oblique vein of the left atrium. (The smallest cardiac veins run inside the
wall: they are only openings on its inner side.)

Courses: Z-Anatomy's curves, moved with the heart they lie on (room.py). What had to be decided, piece by piece:
- The coronary sinus is the vein's last SINUS before the right atrium (both books: it is the widened end of the great
  cardiac vein, about 2.5 cm long); Z-Anatomy draws 74 mm of the vein under that name. The rest belongs to the great
  cardiac vein, and so does the left marginal vein, which joins it (Y Hà Nội 20: the two make up the great cardiac vein;
  Z-Anatomy calls it another inferior vein of the left ventricle).
- An object Z-Anatomy leaves unnamed ('????????') holds the small cardiac vein (from the right border, with the right
  marginal artery, back and down in the coronary sulcus to the coronary sinus) and the veins in front of the right
  ventricle, tied together by a vein in the front of the sulcus. The books let the front ones open into the right
  atrium by themselves: each is led on over the right coronary artery to the atrium's wall, the tie is left out.
- The posterior interventricular branch is missing in Z-Anatomy; BodyParts3D has it (FMA3840, the same body). Its middle
  line is taken and tied to the right coronary artery at the crux.
- Built here, because no source has them: a branch to the right atrium (the sinuatrial nodal branch, from the first
  stretch of the right coronary artery up behind the auricle to the node at the root of the superior vena cava) and the
  oblique vein of the left atrium (down the back of the atrium, past the left pulmonary veins, to the coronary sinus).

Placing: the middle of every tube lies at least UP of its radius over the heart's wall (so more than half of it shows)
but for the septal branches, which run inside the septum. A branch starts on its stem. The veins keep clear of the
arteries and of each other: beside them where they run together, over them where they cross. All stay in the pericardium.

Run: /tmp/bvenv/bin/python -I tools/organs/heart_vessels.py [WORK]     (after build_raw.py)
Out: /tmp/heart_vessels_build/raw.npz (<part>__v, __f), lines.json (part -> {piece: [[x, y, z, r], ...]}), raw_report.json"""
import sys, os, json
import numpy as np
from scipy import ndimage, sparse
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import csgraph
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate  # noqa: E402
from room import Fit, Shift, away, tube_samples  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_bp  # noqa: E402

OUT = '/tmp/heart_vessels_build'
MM = 0.001
CHAMBERS = ('right_atrium', 'left_atrium', 'right_ventricle', 'left_ventricle')
SINUS = 0.035             # the coronary sinus: this much of the vein from its opening in the right atrium on
STEP = 0.0005             # points along a line
SIDES = 16
MIN_W = 0.0007            # the thinnest twig drawn (its width)
GAP = 0.00015             # two vessels keep this far apart
SUNK, SUNK_MOST = 0.65, 0.0010    # a tube lies in the heart's wall with this share of its radius, but no deeper than that
SAC_GAP = 0.00025         # ... and stays this far under the pericardium
# widths (mm) along the coronary sinus and the great cardiac vein, by the length (mm) from the opening. Measured: the sinus
# 8.1 at its end, 8.5 where the middle cardiac vein joins, 6.7 at its beginning (90 hearts, Int J Anat Radiol Surg 2023); the great
# cardiac vein 6.0 near its end (40 hearts, PMC4800504), 2.8 in front, where it leaves the coronary sulcus (52 hearts, PMC8948444)
VEIN_WIDTH = [(0, 8.4), (9, 8.4), (35, 6.4), (60, 5.2), (85, 4.0), (106, 2.9), (118, 2.6)]
RANK = {'artery.right_coronary': 0, 'artery.left_coronary': 0, 'vein.great_cardiac': 1, 'vein.middle_cardiac': 2, 'vein.small_cardiac': 2,
        'vein.posterior_of_left_ventricle': 3, 'vein.anterior_cardiac': 3, 'vein.oblique_of_left_atrium': 3}     # (the lower gives no way)
AURICLE = np.array([0.026, 1.302, 0.002])                                     # left of, above and in front of this lies the left auricle
# what is built here (mm): the branch to the sinuatrial node and the oblique vein, over the atria's outer faces; where the small
# cardiac vein joins the sinus (from the opening), and its way there from the sulcus
NODAL = [(4, 1332, 44), (-4, 1336, 32), (-17, 1337, 31), (-28, 1333, 24)]
OBLIQUE = [(19, 1267, -4), (30, 1277, -18), (40, 1288, -16), (41, 1303, -6)]
SMALL_JOINS, SMALL_LEAD = 0.0055, [(1.0, 1267, 14.0), (1.3, 1262, 15.5), (2.2, 1257.5, 19.5)]


# ------------------------------------------------------------------ lines: arrays [[x, y, z, width], ...]
def arc(a):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))]


def even(a, step=STEP, soft=1.5):
    """the line with points `step` apart, its bends rounded a little (over `soft` mm)"""
    a = np.asarray(a, dtype=np.float64); s = arc(a); keep = np.r_[True, np.diff(s) > 1e-7]; a, s = a[keep], s[keep]
    t = np.linspace(0, s[-1], max(int(round(s[-1] / step)) + 1, 4))
    b = np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1)
    c = gaussian_filter1d(b, soft * MM / step, axis=0, mode='nearest'); c[0], c[-1] = b[0], b[-1]
    return c


def part_of(a, start=0.0, end=None):
    """the stretch of a line between two lengths along it"""
    s = arc(a); end = s[-1] if end is None else end
    t = np.r_[start, s[(s > start) & (s < end)], end]
    return np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1)


def nearest(a, p):
    """(the length along the line at its point nearest to p, how far off it is)"""
    d = np.linalg.norm(a[:, :3] - np.asarray(p)[:3], axis=1); k = int(d.argmin())
    return float(arc(a)[k]), float(d[k])


def joined(*lines):
    return np.concatenate([np.asarray(l, dtype=np.float64) for l in lines])


def through(points, width, step=0.001):
    """a smooth line through the points (metres); width: (at its start, at its end)"""
    P = np.asarray(points, dtype=np.float64); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]; n = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    a = np.vstack(out + [P[-2][None]]); s = arc(a) / arc(a)[-1]
    return np.c_[a, width[0] + (width[1] - width[0]) * s]


# ------------------------------------------------------------------ the heart the vessels lie on
class Field:
    """a surface's distance on a grid (below 0 inside, right up to FAR on both sides), to be asked at any point: (distance, the
    direction away from the surface)"""
    FAR = 0.010

    def __init__(self, v, f, lo, hi, h=0.0008):
        self.grid = sdf.Grid(lo, hi, h)
        d, _ = sdf.solid_field(self.grid, v, f, far=self.FAR, r=int(self.FAR / h))
        self.d = ndimage.gaussian_filter(np.clip(d, -self.FAR, self.FAR), 0.5); self.g = np.stack(np.gradient(self.d, h))

    def __call__(self, P):
        c = ((np.asarray(P, dtype=np.float64) - self.grid.lo) / self.grid.h).T
        n = np.stack([ndimage.map_coordinates(g, c, order=1, mode='nearest') for g in self.g], 1)
        return ndimage.map_coordinates(self.d, c, order=1, mode='nearest').astype(np.float64), n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


class Heart:
    """the four chambers' walls (heart_fit.npz: the fitted heart, before it makes room for its vessels) and the pericardium"""

    def __init__(self, work):
        d = np.load(os.path.join(work, 'heart_fit.npz'))
        self.shape = {k: decimate(d[k + '__v'].astype(np.float64), d[k + '__f'].astype(np.int64), 40000) for k in CHAMBERS}
        allv = np.concatenate([v for v, _ in self.shape.values()]); lo, hi = allv.min(0) - 0.012, allv.max(0) + 0.012
        self.wall = {k: Field(*self.shape[k], lo, hi) for k in CHAMBERS}
        d = np.load(os.path.join(work, 'pericardium.npz'))
        self.sac = sdf.signed_closest(d['pericardium__v'].astype(np.float64), d['pericardium__f'].astype(np.int64))

    def under(self, P):
        """0 for what lies under the left auricle, which gives way to the vessels there (dent), 1 elsewhere, evenly in between"""
        return 1 - np.clip(((P - AURICLE) / 0.004).min(1), 0, 1)

    def at(self, line):
        """at a line's points: (the distance from the nearest wall, below 0 inside it; the direction out of the heart, away from all walls
        near, each the more the nearer it is)"""
        P = line.p; least, n = np.full(len(P), 1.0), np.zeros((len(P), 3))
        for k in CHAMBERS:
            d, g = self.wall[k](P)
            heed = self.under(P) if k == 'left_atrium' else line.opens if k == 'right_atrium' else np.ones(len(P))
            least = np.minimum(least, d + (1 - heed) * 0.010); n += g * (np.exp(-np.maximum(d, 0) / 0.002) * heed)[:, None]
        n = gaussian_filter1d(n, 0.003 / STEP, axis=0, mode='nearest')
        return least, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


# ------------------------------------------------------------------ the courses
class Line:
    """one vessel's middle line: its own course plus a smooth move. tie: (the line it begins on, the length along that one); held: its
    beginning stays where it is; opens: over this length from its beginning it passes the wall of the right atrium"""

    def __init__(self, a, tie=None, rank=0, inside=False, held=False, opens=0.0):
        self.a, self.r, self.s = a, a[:, 3] / 2, arc(a); self.opens = np.clip((self.s - opens) / 0.004, 0, 1) if opens else np.ones(len(a))
        self.u = np.zeros((len(a), 3)); self.tie, self.rank, self.inside, self.held = tie, rank, inside, held
        self.sunk = np.minimum(SUNK * self.r, SUNK_MOST); self.join = 0.0          # join: how much of it lies in what it leaves
        d = self.s[:, None] - self.s[None]                                          # (how far a move carries the line with it)
        self.wide = {w: np.exp(-(d / np.maximum(least, x * self.r)) ** 2 / 2) for w, least, x in (('wall', 0.0025, 1.6), ('other', 0.004, 2.5))}

    @property
    def p(self):
        return self.a[:, :3] + self.u

    def point(self, s):
        return np.array([np.interp(s, self.s, self.p[:, k]) for k in range(3)])

    def move(self, need, way, width):
        """moves the line by `need` along `way` where it lacks room, the neighbouring stretches (over `width`) with it"""
        if need.max() <= 0:
            return
        K = self.wide[width]; size = (K * need[None]).max(1); d = K @ (way * need[:, None])
        self.u += size[:, None] * d / np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]

    def fix(self, lines):
        """puts the line's beginning back where it belongs, the shift fading out along it"""
        if self.tie:
            shift = lines[self.tie[0]].point(self.tie[1]) - self.p[0]
        elif self.held:
            shift = self.a[0, :3] - self.p[0]
        else:
            return
        t = np.clip(self.s / max(0.006, 5 * np.linalg.norm(shift)), 0, 1)
        self.u += shift * (0.5 + 0.5 * np.cos(np.pi * t))[:, None]

    def free(self, other, lines):
        """how much each point heeds another line: not where the two join"""
        t = self.tie
        if t and lines[t[0]] is other:
            r = np.interp(t[1], other.s, other.r)
            return np.clip((self.s - r - self.r[0] - 0.0015) / 0.004, 0, 1)
        if t and other.tie and t[0] == other.tie[0] and abs(t[1] - other.tie[1]) < 0.006:
            return np.clip((self.s - 0.005) / 0.004, 0, 1)
        return np.ones(len(self.s))


def settle(lines, heart, log, rounds=140):
    """lays all lines on the heart at once. In every round each line is drawn back a little towards its own course, then moved off
    the vessels that go before it (aside where it runs along them, out over them where it crosses), then out of the wall, and its
    beginning put back on the vessel it leaves. The last rounds go without the drawing back"""
    before = {}
    for k, l in lines.items():
        t = cKDTree(l.a[:, :3])
        before[k] = [q for q, o in lines.items() if q != k and not o.inside and not l.inside and (o.rank, -o.r.max()) < (l.rank, -l.r.max())
                     and t.query(o.a[:, :3], distance_upper_bound=0.012)[0].min() < 0.012]
    order = sorted(lines, key=lambda k: (lines[k].rank, -lines[k].r.max()))
    for i in range(rounds):
        worst = {'wall': (0, ''), 'others': (0, '')}
        for k in order:
            l = lines[k]
            if i < 0.7 * rounds:
                l.u *= 0.95
            l.fix(lines)
            if l.inside:
                continue
            p = l.p; up = heart.at(l)[1]; t = np.gradient(p, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
            need, way = np.zeros(len(p)), np.zeros((len(p), 3))
            for q in before[k]:
                o = lines[q]; d, j = cKDTree(o.p).query(p)
                n = np.maximum((l.r + o.r[j]) + GAP - d, 0) * l.free(o, lines)
                if n.max() <= 0:
                    continue
                w = p - o.p[j]; w -= (w * t).sum(1)[:, None] * t; into = np.minimum((w * up).sum(1), 0)[:, None]
                w = w - into * up + (0.35 * np.linalg.norm(w, axis=1)[:, None] + 1e-6) * up
                m = n > need; need[m] = n[m]; way[m] = (w / np.linalg.norm(w, axis=1)[:, None])[m]
            if need.max() > worst['others'][0]:
                worst['others'] = (need.max(), k)
            l.move(0.7 * need, way, 'other')
            ramp = np.clip((l.s - l.join) / 0.004, 0, 1) if l.tie or l.held else 1
            need = np.maximum(l.r - l.sunk - heart.at(l)[0], 0) * ramp
            if need.max() > worst['wall'][0]:
                worst['wall'] = (need.max(), k)
            l.move(0.7 * need, up, 'wall')
        if i % 20 == 19:
            log('  round', i + 1, {w: (round(float(x) * 1000, 2), n) for w, (x, n) in worst.items()})
    for l in lines.values():
        l.u = gaussian_filter1d(l.u, 0.001 / STEP, axis=0, mode='nearest'); l.fix(lines)


def walk(heart, chamber, stops, width):
    """the shortest way over a chamber's outer face through the stops (mm), as a smooth line resting on it; width (mm): at its
    start, at its end"""
    v, f = heart.shape[chamber]
    outer = heart.sac(v)[0] > -0.011                                             # (the cavity's lining lies deeper, away from the pericardium)
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    outer &= (n * heart.sac(v)[1]).sum(1) > 0                                    # (and faces away from it)
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); e = e[outer[e].all(1)]
    d = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); G = sparse.coo_matrix((d, (e[:, 0], e[:, 1])), shape=(len(v), len(v))).tocsr()
    use = np.flatnonzero(csgraph.connected_components(G, directed=False)[1] == np.bincount(csgraph.connected_components(G, directed=False)[1][outer]).argmax())
    at = [int(use[np.linalg.norm(v[use] - np.asarray(p) * MM, axis=1).argmin()]) for p in stops]; way = []
    for a, b in zip(at[:-1], at[1:]):
        _, back = csgraph.dijkstra(G, directed=False, indices=a, return_predecessors=True); k, leg = b, [b]
        while k != a:
            k = int(back[k]); leg.append(k)
        way += leg[::-1][1 if way else 0:]
    p = v[way]; s = arc(p); t = np.linspace(0, s[-1], int(s[-1] / STEP) + 1); p = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1)
    w = np.linspace(width[0], width[1], len(p)) * MM
    for _ in range(30):                                                          # (evened out, and back onto the wall, by turns)
        q = gaussian_filter1d(p, 0.004 / STEP, axis=0, mode='nearest'); q[0], q[-1] = p[0], p[-1]
        d, m = heart.wall[chamber](q); p = q + m * ((1 - SUNK) * w / 2 - d)[:, None]
    return even(np.c_[p, w])


def middle_line(v, f, start, step=0.002):
    """the middle line of a branching tube's main stem, from the end nearest to `start`: at every step the cut across the stem that
    lies nearest to where it was heading"""
    import trimesh
    m = trimesh.Trimesh(v, f, process=False)
    p = v[np.linalg.norm(v - start, axis=1).argmin()].copy()
    far = v[np.linalg.norm(v - p, axis=1).argmax()]
    t = (far - p) / np.linalg.norm(far - p); out = []
    q = p + t * step
    for _ in range(400):
        sec = m.section(plane_origin=q, plane_normal=t)
        if sec is None:
            break
        rings = [(np.asarray(r)[:-1].mean(0), np.linalg.norm(np.diff(r, axis=0), axis=1).sum() / np.pi) for r in sec.discrete]
        c, w = min(rings, key=lambda r: np.linalg.norm(r[0] - q))
        if np.linalg.norm(c - q) > 0.003:
            break
        out.append([*c, min(w, 0.0035)])
        if len(out) > 2:
            back = np.asarray(out[-3])[:3]; t = c - back; t /= np.linalg.norm(t)
        q = c + t * step
    return np.asarray(out)


def courses(work, heart, log):
    """all lines, {(part, piece): Line}, and where the combined ones are cut: {(part, piece): [(part, piece, from, to), ...]}"""
    fit = Fit(os.path.join(work, 'room.npz'))
    raw = json.load(open(os.path.join(work, 'src', '_curves.json')))
    find = lambda k: next(n for n in raw if n == k or n.startswith(k + ' ('))                     # noqa: E731
    src = lambda k, i: even(fit.warp_line(raw[k if k in raw else find(k)]['lines'][i]))           # noqa: E731
    count = lambda k: len(raw[k]['lines'])                                                       # noqa: E731
    RCA, LCA, AIV, CX, SEP = ('Right coronary artery', 'Left coronary artery', 'Anterior interventricular artery', 'Circumflex artery of heart',
                              next(n for n in raw if n.startswith('Septal branches of anterior')))
    INF = next(n for n in raw if n.startswith('Right inferolateral branch')); POST = next(n for n in raw if n.startswith('Inferior vein of left ventricle ('))
    LMV, GCV, MCV, CS, UNNAMED = 'Inferior vein of left ventricle', 'Great cardiac vein', 'Middle cardiac vein', 'Coronary sinus', '????????'
    L, cut = {}, {}

    def add(part, piece, a, tie=None, **kw):
        a = a.copy(); a[:, 3] = np.maximum(a[:, 3], MIN_W)
        if tie:                                                                    # (a branch is never as wide as what it leaves)
            o = L[tie[0]]; most = 1.8 * float(np.interp(tie[1], o.s, o.r)); t = np.clip(arc(a) / 0.004, 0, 1)
            a[:, 3] = np.minimum(a[:, 3], most + (a[:, 3] - most) * t)
        L[(part, piece)] = Line(a, tie, RANK[part], **kw)
        if tie:
            L[(part, piece)].join = float(np.interp(tie[1], L[tie[0]].s, L[tie[0]].r))

    def branches(part, rows, stems, most=0.004, **kw):
        """the source's branches, the long ones first: each is tied to the line its beginning (or its end) lies nearest to"""
        for piece, a in sorted(rows, key=lambda r: -arc(r[1])[-1]):
            for turn, e in ((0, a[0]), (1, a[-1])):
                near = {k: nearest(L[k].a, e) for k in stems}
                best = min((d, turn, k) for k, (at, d) in near.items() if at > 0.001 or L[k].tie is None)     # (what begins at the same place is no stem)
                if best[0] < most:
                    break
            else:
                log('NOT JOINED', part, piece, 'nearest', best[2][1], round(best[0] * 1000, 1), 'mm'); continue
            if best[0] > 0.0015 or turn:
                log('joined', part, piece, 'to', best[2][1], 'over', round(best[0] * 1000, 1), 'mm', 'by its end' if turn else '')
            a = a[::-1] if best[1] else a
            add(part, piece, a, (best[2], nearest(L[best[2]].a, a[0])[0]), **kw); stems.append((part, piece))

    # ---- the right coronary artery
    part = 'artery.right_coronary'; rca = src(RCA, 0); add(part, 'trunk', rca, held=True); top = (part, 'trunk')
    v, f = load_bp('FMA3840nsn')[:2]
    piv = middle_line(np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64), np.array([0.0, 1.2535, 0.0245]))
    piv = np.asarray(fit.warp_line(piv.tolist()), dtype=np.float64); s, off = nearest(rca, piv[0])
    log('posterior interventricular branch', round(arc(piv)[-1] * 1000, 1), 'mm, leaves the artery', round(s * 1000, 1), 'mm from its start,', round(off * 1000, 1), 'mm away')
    root = part_of(rca, max(s - 0.001, 0), s)[-1]
    piv[:, 3] = np.interp(arc(piv), [0, arc(piv)[-1]], [0.0020, 0.0009]); root[3] = 0.0020        # (BodyParts3D: about 2 mm at its start, 1 mm at its end)
    add(part, 'posterior_interventricular', even(joined(root[None], piv)), (top, s))
    add(part, 'sinuatrial_nodal', walk(heart, 'right_atrium', NODAL, (1.3, 0.8)), (top, 0.0125))
    rows = [('marginal', src(RCA, 1)), ('marginal_2', src(RCA, 2)), ('marginal_3', src(RCA, 3))]
    rows += [(f'ventricular_{i}', src(RCA, i)) for i in range(4, count(RCA))] + [(f'left_ventricular_{i}', src(INF, i)) for i in range(count(INF))]
    branches(part, rows, [top])

    # ---- the left coronary artery: its trunk and the anterior interventricular branch as one line
    part = 'artery.left_coronary'; trunk = src(LCA, 0); fork = arc(trunk)[-1]; top = (part, 'trunk')
    add(part, 'trunk', even(joined(trunk, src(AIV, 0))), held=True); cut[top] = [(part, 'trunk', 0, fork), (part, 'anterior_interventricular', fork, None)]
    add(part, 'circumflex', src(CX, 0), (top, fork))
    branches(part, [(f'anterior_interventricular_{i}', src(AIV, i)) for i in range(1, count(AIV))], [top])
    branches(part, [(f'circumflex_{i}', src(CX, i)) for i in range(1, count(CX))], [(part, 'circumflex')])
    branches(part, [(f'septal_{i}', src(SEP, i)) for i in range(count(SEP))], [k for k in L if k[0] == part and 'circumflex' not in k[1]], inside=True)

    # ---- the coronary sinus and the great cardiac vein as one line, from the opening in the right atrium
    cs = src(CS, 0); d = heart.wall['right_atrium'](cs[:, :3])[0]
    opening = arc(cs)[np.flatnonzero(d < 0).min()]; way = part_of(cs, opening); stem = ('vein.great_cardiac', 'trunk')
    log('coronary sinus: the opening', round(opening * 1000, 1), 'mm from the start of its line; out of the wall', round((arc(cs)[np.flatnonzero(d < 0).max()] - opening) * 1000, 1), 'mm on')
    a = even(joined(way, src(GCV, 0))); s = arc(a) / MM
    k = s < VEIN_WIDTH[-1][0]; a[k, 3] = np.interp(s[k], *np.array(VEIN_WIDTH).T) * MM
    a[~k, 3] = np.minimum(a[~k, 3], VEIN_WIDTH[-1][1] * MM); add(*stem, a, opens=(arc(cs)[np.flatnonzero(d < 0).max()] - opening))
    cut[stem] = [('vein.coronary_sinus', 'trunk', 0, SINUS), (*stem, SINUS, None)]
    branches(stem[0], [(f'branch_{i}', src(GCV, i)) for i in range(1, count(GCV))] + [('left_marginal' if i == 2 else f'left_marginal_{i}', src(LMV, i)) for i in (0, 2, 3)], [stem])

    def joins(part, a, on=None):
        """a vein that opens into the coronary sinus (where its own line meets it, or `on` this far from the opening)"""
        add(part, 'trunk', a, (stem, nearest(L[stem].a, a[0])[0] if on is None else on))
        log(part, 'joins', round(L[(part, 'trunk')].tie[1] * 1000, 1), 'mm from the opening')
    joins('vein.middle_cardiac', src(MCV, 0))
    branches('vein.middle_cardiac', [(f'branch_{i}', src(MCV, i)) for i in range(1, count(MCV))], [('vein.middle_cardiac', 'trunk')])
    joins('vein.posterior_of_left_ventricle', src(POST, 0))
    branches('vein.posterior_of_left_ventricle', [(f'branch_{i}', src(POST, i)) for i in range(1, count(POST))] + [('branch_8', src(LMV, 1))], [('vein.posterior_of_left_ventricle', 'trunk')])

    # ---- the unnamed object: the small cardiac vein (led over the right coronary artery to the sinus, before the middle cardiac
    #      vein), and the veins in front of the right ventricle
    u0, u2 = src(UNNAMED, 0), src(UNNAMED, 2); mouth = L[stem].point(SMALL_JOINS)
    s, _ = nearest(u0, u2[0]); own = part_of(u0, 0.013, s)
    lead = through(np.vstack([mouth, np.array(SMALL_LEAD) * MM, own[0, :3], own[8, :3]]), (0.0026, own[0, 3]))
    joins('vein.small_cardiac', even(joined(lead, own[9:], u2)), SMALL_JOINS)
    part = 'vein.anterior_cardiac'; high = nearest(u0, [0.003, 1.3055, 0.066])[0]
    for name, line in (('upper', part_of(u0, high)), ('lower', src(UNNAMED, 3))):                  # (from the sulcus onto the ventricle)
        add(part, name, into_atrium(heart, line, rca), held=True)
    branches(part, [('upper_2', src(UNNAMED, 1)), ('lower_2', src(UNNAMED, 4)), ('lower_3', src(UNNAMED, 5))], [(part, 'upper'), (part, 'lower')])

    # ---- built here
    joins('vein.oblique_of_left_atrium', walk(heart, 'left_atrium', OBLIQUE, (1.8, 0.9)), SINUS - 0.001)
    return L, cut


def into_atrium(heart, a, artery):
    """an anterior cardiac vein (from the sulcus onto the ventricle) led on over the right coronary artery and into the wall of the
    right atrium behind it"""
    t = cKDTree(artery[:, :3]); d, i = t.query(a[:, :3])
    clear = np.flatnonzero(d > (a[:, 3] + artery[i, 3]) / 2 + 0.0015)
    a = a[clear.min():] if clear.min() < len(a) - 10 else a                                        # (what runs beside the artery in the sulcus is left out)
    p = a[0, :3]; k = int(t.query(p)[1]); q = artery[k]
    r = (q[3] + a[0, 3]) / 2 + 0.0002
    top = q[:3] + heart.at(Line(np.repeat(q[None], 2, 0)))[1][0] * r
    v, _ = heart.shape['right_atrium']
    ahead = (q[:3] - p) / np.linalg.norm(q[:3] - p); s = (v - q[:3]) @ ahead
    ok = np.flatnonzero((s > r) & (s < 0.010) & (np.linalg.norm(np.cross(v - q[:3], ahead), axis=1) < 0.006))
    end = v[ok[np.linalg.norm(v[ok] - top, axis=1).argmin()]] if len(ok) else top + ahead * 0.004
    n = heart.wall['right_atrium'](end[None])[1][0]; m = min(12, len(a) - 1)
    lead = through(np.array([end - 0.0004 * n, (end + n * a[0, 3] / 2 + top) / 2, top, a[0, :3], a[m, :3]]), (a[0, 3], a[0, 3]))
    return even(joined(lead, a[m + 1:]))


# ------------------------------------------------------------------ the heart makes room
class Room:
    """what the heart's pieces give way to its vessels (WORK/heart_room.npz): warp(points, piece)"""

    def __init__(self, path):
        d = np.load(path); self.d = d
        self.press = Shift(d['press_lo'], float(d['press_cell']), d['press'])

    def warp(self, p, piece):
        p = np.asarray(p, dtype=np.float64)
        if piece == 'left_atrium':
            p = p + dent(p, *(self.d['dent_' + k] for k in ('at', 'into', 'deep', 'wide')))
        return p + self.press.at(p)


def dents(lines, heart):
    """under the left auricle: for every point of a line there, how far the auricle's wall has to give way (deep), which way
    (into: straight into it), and over what width"""
    at, into, deep, wide = [], [], [], []
    for l in lines.values():
        if l.inside:
            continue
        d, n = heart.wall['left_atrium'](l.p); e = np.maximum(l.r + GAP - d, 0) * (1 - heart.under(l.p))         # (under: 0 there)
        n = gaussian_filter1d(n, 0.003 / STEP, axis=0, mode='nearest'); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        m = e > 0.00005
        at.append(np.c_[l.p, d][m]); into.append(-n[m]); deep.append(e[m]); wide.append(l.r[m])
    return [np.concatenate(x) for x in (at, into, deep, wide)]


def dent(p, at, into, deep, wide):
    """how far the points of the left atrium move: as deep as the deepest vessel beside them needs, less further into the wall
    (it is pressed together, not pushed out on its other side) and further to the side"""
    out = np.zeros_like(p)
    if not len(at):
        return out
    near = np.flatnonzero(cKDTree(at[:, :3]).query(p, distance_upper_bound=0.022)[0] < 0.022)
    for part in np.array_split(near, max(len(near) // 20000, 1)):
        w = p[part][:, None] - at[None, :, :3]; t = (w * into).sum(2); side = np.sqrt(np.maximum((w ** 2).sum(2) - t ** 2, 0))
        bell = np.clip(1 - (side / (2.4 * wide)) ** 2, 0, None) ** 2
        fade = np.clip(1 - np.clip(t - at[:, 3], 0, None) / np.maximum(2.6 * deep, 0.010), 0, None) ** 2
        k = deep * bell * fade; way = (k[:, :, None] * into).sum(1)
        out[part] = k.max(1)[:, None] * way / np.maximum(np.linalg.norm(way, axis=1), 1e-12)[:, None]
    return out


def press(lines, heart, log):
    """where a vessel would come too near the pericardium, the heart's wall gives way with the vessels on it: the move of both"""
    P = np.concatenate([tube_samples(np.c_[l.p, 2 * l.r], 0.0005) for l in lines.values() if not l.inside])

    def dist(Q):
        s, n = heart.sac(Q)
        return -s, -n
    shift, rep = away(P, dist, SAC_GAP, flat=0.003, reach=0.012, passes=20)
    log('pressed in under the pericardium', json.dumps(rep))
    return shift


def look(lines, heart, log):
    """what is wrong with it: vessels in the wall, in each other, out of the pericardium"""
    bad = 0
    for k, l in lines.items():
        if l.inside:
            continue
        r = {}; p = l.p; e = l.r - l.sunk - heart.at(l)[0]; on = l.s > (l.join + 0.004 if l.tie or l.held else 0)
        if (e * on).max() > 0.0002:
            r['too deep in the wall by mm'] = round(float((e * on).max()) * 1000, 2)
        s = -heart.sac(p)[0] - l.r
        if s.min() < 0.0001:
            r['to the pericardium mm'] = [round(float(s.min()) * 1000, 2), 'at', (p[s.argmin()] * 1000).round(0).tolist()]
        for q, o in lines.items():
            if q == k or o.inside or (o.rank, -o.r.max()) >= (l.rank, -l.r.max()):
                continue
            dd, i = cKDTree(o.p).query(p); x = (l.r + o.r[i] - dd) * l.free(o, lines)
            if x.max() > 0.00005:
                r['in ' + ' '.join(q)] = [round(float(x.max()) * 1000, 2), 'mm, over', round(float((x > 0.00005).sum() * STEP * 1000), 1), 'at', (p[int(x.argmax())] * 1000).round(0).tolist()]
        moved = np.linalg.norm(l.u, axis=1).max() * 1000
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        bend = np.degrees(np.arccos(np.clip((t[4:] * t[:-4]).sum(1), -1, 1))) * on[4:]; turn = bend.max()
        if turn > 50:
            r['bends sharply'] = [round(float(turn)), 'degrees over 2 mm at', (p[int(bend.argmax()) + 2] * 1000).round(0).tolist()]
        log(f'{k[0]:33s} {k[1]:28s} {l.s[-1] * 1000:6.1f} mm, {l.r[0] * 2000:.1f} to {l.r[-1] * 2000:.1f} wide, moved {moved:.1f}', '| on ' + l.tie[0][1] if l.tie else '|', json.dumps(r) if r else '')
        bad += bool(r)
    log('lines with something to mend:', bad)


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    os.makedirs(OUT, exist_ok=True)
    heart = Heart(WORK)
    lines, cuts = courses(WORK, heart, print)
    settle(lines, heart, print)
    look(lines, heart, print)
    shift = press(lines, heart, print)
    at, into, deep, wide = dents(lines, heart)
    print('under the left auricle:', len(at), 'points, at most', round(float(deep.max()) * 1000, 2), 'mm deep')
    np.savez(os.path.join(WORK, 'heart_room.npz'), press_lo=shift.lo, press_cell=shift.cell, press=shift.field.astype(np.float32),
             dent_at=at, dent_into=into, dent_deep=deep, dent_wide=wide)
    out = {}
    for k, l in lines.items():
        a = np.c_[l.p + shift.at(l.p), l.r]
        for part, piece, start, end in cuts.get(k, [(*k, 0, None)]):
            out.setdefault(part, {})[piece] = part_of(a, start, end).tolist()
    json.dump(out, open(os.path.join(OUT, 'lines.json'), 'w'))
    np.savez('/tmp/chk/hv/draft.npz', **{f'{p}|{k}': np.array(l) * [1, 1, 1, 2] for p, a in out.items() for k, l in a.items()})
