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
from meshops import tube_mesh  # noqa: E402
from room import Fit  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_bp  # noqa: E402

RAW = os.environ.get('HEART_RAW') or '/tmp/thorax_organs_build/raw.npz'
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


# ------------------------------------------------------------------ lines: arrays [[x, y, z, width], ...]
def arc(a):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))]


def even(a, step=STEP):
    """the line with points `step` apart, its bends rounded a little"""
    a = np.asarray(a, dtype=np.float64); s = arc(a); keep = np.r_[True, np.diff(s) > 1e-7]; a, s = a[keep], s[keep]
    t = np.linspace(0, s[-1], max(int(round(s[-1] / step)) + 1, 4))
    b = np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1)
    c = gaussian_filter1d(b, 1.5, axis=0, mode='nearest'); c[0], c[-1] = b[0], b[-1]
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


def through(points, width, step=0.002):
    """a smooth line through the points; width: (at its start, at its end)"""
    P = np.asarray(points, dtype=np.float64) * MM if np.abs(points).max() > 5 else np.asarray(points, dtype=np.float64)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]; n = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    a = np.vstack(out + [P[-2][None]]); s = arc(a) / arc(a)[-1]
    return np.c_[a, (width[0] + (width[1] - width[0]) * s) * MM]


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
    def __init__(self):
        d = np.load(RAW); take = lambda k: (d[f'organ.{k}__v'].astype(np.float64), d[f'organ.{k}__f'].astype(np.int64))   # noqa: E731
        self.shape = {k: take(k) for k in CHAMBERS}
        allv = np.concatenate([v for v, _ in self.shape.values()]); lo, hi = allv.min(0) - 0.012, allv.max(0) + 0.012
        self.wall = {k: Field(*self.shape[k], lo, hi) for k in CHAMBERS}
        self.sac = sdf.distance(*take('pericardium'))

    def at(self, P):
        """(distance from the nearest wall, below 0 inside it; the direction away from it)"""
        r = [self.wall[k](P) for k in CHAMBERS]
        d = np.stack([x[0] for x in r]); k = d.argmin(0); i = np.arange(len(P))
        return d[k, i], np.stack([x[1] for x in r])[k, i]

    def out(self, P):
        """the direction out of the heart at the points: away from all walls near them, each the more the nearer it is"""
        n = np.zeros((len(P), 3))
        for k in CHAMBERS:
            d, g = self.wall[k](P)
            n += g * np.exp(-np.maximum(d, 0) / 0.003)[:, None]
        n = gaussian_filter1d(n, 4, axis=0, mode='nearest') if len(P) > 4 else n
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def lay(heart, a, up=UP, rounds=12, hold=()):
    """the line moved out of the heart's wall until its middle lies `up` of its radius over it; hold: ends that stay ('start', 'end')"""
    a = a.copy()
    for _ in range(rounds):
        d, _ = heart.at(a[:, :3])
        need = np.maximum(up * a[:, 3] / 2 - d, 0)
        if 'start' in hold:
            need *= np.clip(arc(a) / 0.004, 0, 1)
        if 'end' in hold:
            need *= np.clip((arc(a)[-1] - arc(a)) / 0.004, 0, 1)
        if need.max() < 0.00003:
            break
        wide = np.maximum(gaussian_filter1d(need, 2.0, mode='nearest'), 0.7 * need)             # (its neighbours come along)
        a[:, :3] += heart.out(a[:, :3]) * wide[:, None]
    return a


def beside(heart, a, others, gap=GAP, rounds=40):
    """the line moved off other vessels it would run into: aside where it runs along them, out over them where it crosses, never
    into the heart. Its two ends stay (they may join them)"""
    a = a.copy(); s = arc(a); free = np.clip(np.minimum(s, s[-1] - s) / 0.003, 0, 1)
    for _ in range(rounds):
        need, way = np.zeros(len(a)), np.zeros((len(a), 3)); up = heart.out(a[:, :3])
        for b in others:
            d, i = cKDTree(b[:, :3]).query(a[:, :3]); n = np.maximum((a[:, 3] + b[i, 3]) / 2 + gap - d, 0) * free
            w = a[:, :3] - b[i, :3]; into = np.minimum((w * up).sum(1), 0)[:, None]
            w = w - into * up + 0.35 * np.linalg.norm(w, axis=1)[:, None] * up + 1e-6 * up
            m = n > need; need[m] = n[m]; way[m] = (w / np.linalg.norm(w, axis=1)[:, None])[m]
        if need.max() < 0.00004:
            break
        move = gaussian_filter1d(way * need[:, None], 2.0, axis=0, mode='nearest')
        a[:, :3] += np.where(np.linalg.norm(move, axis=1)[:, None] > 0.7 * need[:, None], move, 0.7 * way * need[:, None])
        a = lay(heart, a, rounds=4, hold=('start', 'end'))
    return a


def tied(a, trunk, end='start', over_=0.006):
    """the line with one end drawn onto the middle line of the vessel it joins (which was moved), the shift fading out along it"""
    a = a if end == 'start' else a[::-1]
    d, i = cKDTree(trunk[:, :3]).query(a[0, :3])
    a = a.copy(); a[:, :3] += (trunk[i, :3] - a[0, :3]) * np.clip(1 - arc(a) / over_, 0, 1)[:, None]
    return a if end == 'start' else a[::-1]


def walk(heart, chamber, stops, width):
    """the shortest way over a chamber's outside through the stops (mm), as a smooth line resting on it; width: at its start, at its end"""
    v, f = heart.shape[chamber]
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    d = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); G = sparse.coo_matrix((d, (e[:, 0], e[:, 1])), shape=(len(v), len(v))).tocsr()
    at = [int(np.linalg.norm(v - np.asarray(p) * MM, axis=1).argmin()) for p in stops]; way = []
    for a, b in zip(at[:-1], at[1:]):
        _, back = csgraph.dijkstra(G, directed=False, indices=a, return_predecessors=True); k, leg = b, [b]
        while k != a:
            k = int(back[k]); leg.append(k)
        way += leg[::-1][1 if way else 0:]
    p = v[way]; s = arc(p); t = np.linspace(0, s[-1], int(s[-1] / STEP) + 1); p = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1)
    w = np.linspace(width[0], width[1], len(p)) * MM
    for _ in range(30):                                                          # (evened out, and back onto the wall, by turns)
        q = gaussian_filter1d(p, 4, axis=0, mode='nearest'); q[0], q[-1] = p[0], p[-1]
        d, n = heart.wall[chamber](q); p = q + n * (UP * w / 2 - d)[:, None]
    return np.c_[p, w]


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


# ------------------------------------------------------------------ the parts
def pieces(WORK, heart, log):
    fit = Fit(os.path.join(WORK, 'room.npz'))
    raw = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
    find = lambda k: next(n for n in raw if n == k or n.startswith(k + ' ('))                     # noqa: E731
    src = lambda k, i: even(fit.warp_line(raw[k if k in raw else find(k)]['lines'][i]))           # noqa: E731
    count = lambda k: len(raw[k]['lines'])                                                       # noqa: E731
    RCA, LCA, AIV, CX, SEP = ('Right coronary artery', 'Left coronary artery', 'Anterior interventricular artery', 'Circumflex artery of heart',
                              next(n for n in raw if n.startswith('Septal branches of anterior')))
    INF = next(n for n in raw if n.startswith('Right inferolateral branch')); POST = next(n for n in raw if n.startswith('Inferior vein of left ventricle ('))
    LMV, GCV, MCV, CS, UNNAMED = 'Inferior vein of left ventricle', 'Great cardiac vein', 'Middle cardiac vein', 'Coronary sinus', '????????'
    P = {}

    # ---- the right coronary artery
    rca = src(RCA, 0)
    a = {'trunk': rca, 'marginal': src(RCA, 1), 'marginal_2': src(RCA, 2), 'marginal_3': src(RCA, 3)}
    a.update({f'ventricular_{i}': src(RCA, i) for i in range(4, count(RCA))})
    a.update({f'left_ventricular_{i}': src(INF, i) for i in range(count(INF))})
    v, f = load_bp('FMA3840nsn')[:2]
    piv = middle_line(np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64), np.array([0.0, 1.2535, 0.0245]))
    piv = np.asarray(fit.warp_line(piv.tolist()), dtype=np.float64)
    s, off = nearest(rca, piv[0]); log('posterior interventricular branch', round(arc(piv)[-1] * 1000, 1), 'mm, leaves the artery', round(s * 1000, 1), 'mm from its start,', round(off * 1000, 1), 'mm away')
    root = part_of(rca, max(s - 0.001, 0), s)[-1]; root[3] = 0.0020
    piv[:, 3] = np.interp(arc(piv), [0, arc(piv)[-1]], [0.0020, 0.0009])                          # (BodyParts3D: about 2 mm at its start, 1 mm at its end)
    a['posterior_interventricular'] = even(joined(root[None], piv))
    P['artery.right_coronary'] = a

    # ---- the left coronary artery
    a = {'trunk': src(LCA, 0)}
    a.update({'anterior_interventricular' + (f'_{i}' if i else ''): src(AIV, i) for i in range(count(AIV))})
    a.update({f'septal_{i}': src(SEP, i) for i in range(count(SEP))})
    a.update({'circumflex' + (f'_{i}' if i else ''): src(CX, i) for i in range(count(CX))})
    P['artery.left_coronary'] = a

    # ---- the great cardiac vein and the coronary sinus
    cs = src(CS, 0)                                                                               # (from the right atrium outward)
    d = heart.wall['right_atrium'](cs[:, :3])[0]; inside = np.flatnonzero(d < -0.0005)
    mouth = arc(cs)[inside.max()] if len(inside) else 0.0
    log('coronary sinus: the line leaves the wall of the right atrium', round(mouth * 1000, 1), 'mm from its start')
    P['vein.coronary_sinus'] = {'trunk': part_of(cs, max(mouth - 0.002, 0), mouth + SINUS)}
    a = {'trunk': even(joined(part_of(cs, mouth + SINUS), src(GCV, 0)))}
    a.update({f'branch_{i}': src(GCV, i) for i in range(1, count(GCV))})
    a.update({'left_marginal' if i == 2 else f'left_marginal_{i}': src(LMV, i) for i in range(count(LMV))})
    P['vein.great_cardiac'] = a

    P['vein.middle_cardiac'] = {'trunk' if i == 0 else f'branch_{i}': src(MCV, i) for i in range(count(MCV))}
    P['vein.posterior_of_left_ventricle'] = {'trunk' if i == 0 else f'branch_{i}': src(POST, i) for i in range(count(POST))}

    # ---- the unnamed object: the small cardiac vein, and the veins in front of the right ventricle
    u0, u2 = src(UNNAMED, 0), src(UNNAMED, 2)
    s, _ = nearest(u0, u2[0])
    P['vein.small_cardiac'] = {'trunk': even(joined(u2[::-1], part_of(u0, 0, s)[::-1]))}           # (from the right border to the coronary sinus)
    out, i = {}, 0
    s = arc(u0); high = nearest(u0, [0.003, 1.3055, 0.066])[0]
    for name, line in (('upper', part_of(u0, high)), ('lower', src(UNNAMED, 3))):                  # (from the sulcus onto the ventricle)
        out[name] = into_atrium(heart, line, rca)
    out['upper_2'] = src(UNNAMED, 1); out['lower_2'] = src(UNNAMED, 4); out['lower_3'] = src(UNNAMED, 5)
    P['vein.anterior_cardiac'] = out

    # ---- built here
    P['artery.right_coronary']['sinuatrial_nodal'] = joined(part_of(rca, 0.0125, 0.0135)[:1] * [1, 1, 1, 0] + [0, 0, 0, 0.0013],
                                                            walk(heart, 'right_atrium', [(4, 1332, 44), (-4, 1336, 32), (-17, 1337, 31), (-28, 1333, 24)], (1.3, 0.8)))
    P['vein.oblique_of_left_atrium'] = {'trunk': joined(walk(heart, 'left_atrium', [(41, 1303, -6), (40, 1288, -16), (30, 1277, -18), (17, 1268, -4)], (0.9, 1.8)),
                                                        part_of(cs, mouth + SINUS - 0.002, mouth + SINUS - 0.001)[:1] * [1, 1, 1, 0] + [0, 0, 0, 0.0018])}
    return P


def into_atrium(heart, a, artery):
    """an anterior cardiac vein (from the sulcus onto the ventricle) led on over the right coronary artery and into the wall of the
    right atrium behind it"""
    t = cKDTree(artery[:, :3]); d, i = t.query(a[:, :3])
    clear = np.flatnonzero(d > (a[:, 3] + artery[i, 3]) / 2 + 0.0015)
    a = a[clear.min():] if clear.min() < len(a) - 5 else a                                         # (what runs beside the artery in the sulcus is left out)
    p = a[0, :3]; k = int(t.query(p)[1]); q = artery[k]
    r = (q[3] + a[0, 3]) / 2 + 0.0002
    top = q[:3] + heart.out(np.repeat(q[None, :3], 2, 0))[0] * r
    v, _ = heart.shape['right_atrium']
    ahead = (q[:3] - p) / np.linalg.norm(q[:3] - p); s = (v - q[:3]) @ ahead
    ok = np.flatnonzero((s > r) & (s < 0.010) & (np.linalg.norm(np.cross(v - q[:3], ahead), axis=1) < 0.006))
    end = v[ok[np.linalg.norm(v[ok] - top, axis=1).argmin()]] if len(ok) else top + ahead * 0.004
    n = heart.wall['right_atrium'](end[None])[1][0]
    lead = through(np.array([end - 0.0004 * n, (end + n * a[0, 3] / 2 + top) / 2, top, a[0, :3], a[min(6, len(a) - 1), :3]]), (a[0, 3] / MM, a[0, 3] / MM))
    return even(joined(lead, a[min(6, len(a) - 1) + 1:]))


def stem_of(name, a, lines):
    """which line of the same vessel a branch leaves: the one its start lies nearest to, among the longer ones"""
    best = min(((nearest(b, a[0])[1], k) for k, b in lines.items() if k != name and arc(b)[-1] > arc(a)[-1]), default=(1, None))
    return best[1] if best[0] < 0.004 else None


def place(P, heart, log):
    done = {}
    order = sorted(P, key=lambda p: (not p.startswith('artery'), p != 'vein.coronary_sinus', p != 'vein.great_cardiac'))
    for part in order:
        lines, out = P[part], {}
        others = [l for q, a in done.items() for l in a.values()]
        for name in sorted(lines, key=lambda n: -arc(lines[n])[-1]):                                # (the stems first)
            a = lines[name]; stem = stem_of(name, a, lines)
            if stem:
                a = tied(a, out[stem])
            if not name.startswith('septal'):
                a = lay(heart, a, hold=('start',) if stem else ())
                if part.startswith('vein'):
                    a = beside(heart, a, [b for b in others if cKDTree(b[:, :3]).query(a[:, :3])[0].min() < 0.006])
            a[:, 3] = np.maximum(a[:, 3], MIN_W); out[name] = a
            log(f'{part:34s} {name:28s} {arc(a)[-1] * 1000:6.1f} mm, {a[0, 3] * 1000:.1f} to {a[-1, 3] * 1000:.1f} wide, leaves {stem or "-"}')
        done[part] = out
    return {p: done[p] for p in P}


def look(P, heart, log):
    """what is wrong with it: vessels in the wall, in each other, out of the pericardium"""
    rep = {}
    for part, lines in P.items():
        for name, a in lines.items():
            d, _ = heart.at(a[:, :3]); r = {}
            if not name.startswith('septal') and (d < -0.1 * a[:, 3] / 2 - 0.0001).any():
                r['in_the_wall_mm'] = round(float(-d.min()) * 1000, 2); r['points'] = int((d < -0.0001).sum())
            s = heart.sac(a[:, :3]) - a[:, 3] / 2
            if s.min() < 0.0002:
                r['to_the_pericardium_mm'] = round(float(s.min()) * 1000, 2)
            for q, other in P.items():
                if q != part:
                    for n2, b in other.items():
                        dd, i = cKDTree(b[:, :3]).query(a[:, :3]); x = dd - (a[:, 3] + b[i, 3]) / 2
                        if x.min() < -0.0001:
                            r[f'meets {q} {n2}'] = [round(float(x.min()) * 1000, 2), 'over mm', round(float((x < -0.0001).sum() * STEP * 1000), 1), 'at', (a[int(x.argmin()), :3] * 1000).round(0).tolist()]
            if r:
                rep[f'{part} {name}'] = r; log(part, name, json.dumps(r))
    return rep


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    os.makedirs(OUT, exist_ok=True)
    heart = Heart()
    P = pieces(WORK, heart, print)
    P = place(P, heart, print)
    report = look(P, heart, print)
    np.savez('/tmp/chk/hv/draft.npz', **{f'{p}|{k}': l for p, a in P.items() for k, l in a.items()})
